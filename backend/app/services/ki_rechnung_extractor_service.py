"""KI-basierte Rechnungs-Extraktion.

Nutzt den KiService (Groq), um aus Fließtext-Rechnungen Positionen zu extrahieren.
Wird als Fallback verwendet, wenn der regelbasierte Parser scheitert.
"""

from fastapi import HTTPException
from sqlmodel import select

from app.db import get_session
from app.models.document import Document
from app.models.document_page import DocumentPage
from app.models.document_type import DocumentType
from app.models.rechnung_position import RechnungPosition
from app.services.ki_service import ki_service


class KiRechnungExtractorService:
    """Extrahiert Rechnungspositionen aus OCR-Text mit KI."""

    def extract(self, document_id: str) -> list[RechnungPosition]:
        """Extrahiert Rechnungspositionen aus dem Dokument mit KI."""
        if not ki_service.is_available:
            raise HTTPException(
                status_code=503,
                detail="KI nicht verfuegbar. GROQ_API_KEY nicht gesetzt.",
            )

        with get_session() as session:
            document = session.get(Document, document_id)
            if document is None or document.project_id != "default":
                raise HTTPException(status_code=404, detail="Dokument nicht gefunden.")

            document_type = session.exec(
                select(DocumentType).where(DocumentType.document_id == document_id)
            ).first()
            if document_type is None:
                raise HTTPException(
                    status_code=400,
                    detail="Dokument wurde noch nicht klassifiziert. Erst classify ausfuehren.",
                )
            if document_type.type != "rechnung":
                raise HTTPException(
                    status_code=400,
                    detail=f"Dokument ist keine Rechnung (Typ: {document_type.type}).",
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

            positions: list[RechnungPosition] = []
            failed_pages: list[int] = []
            for page in pages:
                print(f"[KI] Verarbeite Rechnung Seite {page.page_number}...")
                try:
                    parsed = ki_service.parse_rechnung_positions(page.text)
                except Exception as exc:
                    print(f"[KI]   FEHLER auf Seite {page.page_number}: {exc}")
                    failed_pages.append(page.page_number)
                    continue

                print(f"[KI]   {len(parsed)} Rechnungspositionen erkannt")

                for item in parsed:
                    positions.append(RechnungPosition(
                        document_id=document_id,
                        oz=item["oz"],
                        description=item["description"],
                        unit=item["unit"],
                        quantity=item["quantity"],
                        unit_price=item["unit_price"],
                        total_price=item["total_price"],
                        page_number=page.page_number,
                        source_text=f"KI Seite {page.page_number}",
                    ))

            existing = session.exec(
                select(RechnungPosition).where(RechnungPosition.document_id == document_id)
            ).all()
            for old in existing:
                session.delete(old)

            for position in positions:
                session.add(position)

            session.commit()
            for position in positions:
                session.refresh(position)

            print(f"[KI] Gesamt: {len(positions)} Rechnungspositionen gespeichert")
            if failed_pages:
                print(
                    f"[KI] WARNUNG: {len(failed_pages)} Seiten fehlgeschlagen: "
                    f"{failed_pages}"
                )
            return positions


# Singleton
ki_rechnung_extractor_service = KiRechnungExtractorService()
