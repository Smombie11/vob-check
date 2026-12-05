"""KI-basierte Aufmass-Extraktion.

Nutzt den KiService (Groq), um aus Fließtext-Aufmassen Positionen zu extrahieren.
Wird als Fallback verwendet, wenn der regelbasierte Parser scheitert.
"""

from fastapi import HTTPException
from sqlmodel import select

from app.db import get_session
from app.models.aufmass_position import AufmassPosition
from app.models.document import Document
from app.models.document_page import DocumentPage
from app.models.document_type import DocumentType
from app.services.ki_service import ki_service


class KiAufmassExtractorService:
    """Extrahiert Aufmasspositionen aus OCR-Text mit KI."""

    @staticmethod
    def _quantity_present_in_text(quantity: float, page_text: str) -> bool:
        candidates = {
            str(quantity),
            f"{quantity:.2f}",
            str(quantity).replace(".", ","),
            f"{quantity:.2f}".replace(".", ","),
        }
        return any(candidate in page_text for candidate in candidates if candidate)

    def extract(self, document_id: str) -> list[AufmassPosition]:
        """Extrahiert Aufmasspositionen aus dem Dokument mit KI."""
        if not ki_service.is_available:
            raise HTTPException(
                status_code=503,
                detail="KI nicht verfuegbar. GROQ_API_KEY nicht gesetzt.",
            )

        with get_session() as session:
            document = session.get(Document, document_id)
            if document is None:
                raise HTTPException(status_code=404, detail="Dokument nicht gefunden.")

            document_type = session.exec(
                select(DocumentType).where(DocumentType.document_id == document_id)
            ).first()
            if document_type is None:
                raise HTTPException(
                    status_code=400,
                    detail="Dokument wurde noch nicht klassifiziert. Erst classify ausfuehren.",
                )
            if document_type.type != "aufmass":
                raise HTTPException(
                    status_code=400,
                    detail=f"Dokument ist kein Aufmass (Typ: {document_type.type}).",
                )

            pages = session.exec(
                select(DocumentPage)
                .where(DocumentPage.document_id == document_id)
                .order_by(DocumentPage.page_number.asc())
            ).all()

            if not pages:
                raise HTTPException(
                    status_code=400,
                    detail="Keine OCR-Seiten vorhanden. Erst OCR ausfuehren.",
                )

            positions: list[AufmassPosition] = []
            failed_pages: list[int] = []
            for page in pages:
                print(f"[KI] Verarbeite Aufmass Seite {page.page_number}...")
                try:
                    parsed = ki_service.parse_aufmass_positions(page.text)
                except Exception as exc:
                    print(f"[KI]   FEHLER auf Seite {page.page_number}: {exc}")
                    failed_pages.append(page.page_number)
                    continue

                print(f"[KI]   {len(parsed)} Aufmasspositionen erkannt")

                for item in parsed:
                    oz = str(item.get("oz", "")).strip()
                    if not oz:
                        continue

                    oz_in_page = oz.rstrip(".") in page.text
                    if not oz_in_page:
                        continue

                    quantity = item.get("quantity")
                    if quantity is None:
                        print(f"[AUFMASS] Keine Menge für OZ {oz} gefunden, setze 0.0")
                        quantity = 0.0
                    elif not isinstance(quantity, (int, float)):
                        print(f"[AUFMASS] Keine Menge für OZ {oz} gefunden, setze 0.0")
                        quantity = 0.0
                    elif not self._quantity_present_in_text(float(quantity), page.text):
                        print(f"[AUFMASS] Keine Menge für OZ {oz} gefunden, setze 0.0")
                        quantity = 0.0

                    print(f"[AUFMASS] OZ {oz}: Menge {quantity}")
                    positions.append(AufmassPosition(
                        document_id=document_id,
                        oz=oz,
                        description=item["description"],
                        unit=item["unit"],
                        quantity=quantity,
                        unit_price=item["unit_price"],
                        total_price=item["total_price"],
                        page_number=page.page_number,
                        source_text=f"KI Seite {page.page_number}",
                    ))

            existing = session.exec(
                select(AufmassPosition).where(AufmassPosition.document_id == document_id)
            ).all()
            for old in existing:
                session.delete(old)

            for position in positions:
                session.add(position)

            session.commit()
            for position in positions:
                session.refresh(position)

            print(f"[KI] Gesamt: {len(positions)} Aufmasspositionen gespeichert")
            if failed_pages:
                print(
                    f"[KI] WARNUNG: {len(failed_pages)} Seiten fehlgeschlagen: "
                    f"{failed_pages}"
                )
            return positions


# Singleton
ki_aufmass_extractor_service = KiAufmassExtractorService()
