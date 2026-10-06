from datetime import UTC, datetime

from fastapi import HTTPException
from sqlmodel import select

from app.db import get_session
from app.models.document import Document
from app.models.document_page import DocumentPage
from app.models.document_type import DocumentType


class ClassifierService:
    """Klassifiziert Dokumente per regelbasierter Schlüsselwortzählung."""

    # Schlüsselwörter je Dokumenttyp. Die Treffer werden case-insensitive gezählt.
    KEYWORDS = {
        "lv": ["leistungsverzeichnis", "oz", "pos.", "menge", "einheitspreis", "ep", "gp"],
        "rechnung": ["rechnung", "rechnungsnummer", "netto", "brutto", "mwst", "zahlbar"],
        "aufmass": ["aufmaß", "aufmass", "länge", "breite", "höhe", "fläche"],
        "nachtrag": ["nachtrag", "nachtragsvereinbarung", "zusatzauftrag"],
        "vertrag": ["vertrag", "vereinbarung", "vob", "bgb", "parteien"],
        "buergschaft": [
            "bürgschaft",
            "bürgschein",
            "selbstschuldnerisch",
            "einrede der vorausklage",
            "bürgschaftssumme",
            "bürgschaftserklärung",
            "bürgschaftsforderung",
        ],
        "sonstiges": [],
    }

    # Klassifiziert ein Dokument anhand der aggregierten Seiteninhalte.
    def classify(self, document_id: str) -> DocumentType:
        with get_session() as session:
            document = session.get(Document, document_id)
            if document is None or document.project_id != "default":
                raise HTTPException(status_code=404, detail="Dokument nicht gefunden.")

            pages = session.exec(select(DocumentPage).where(DocumentPage.document_id == document_id)).all()
            combined_text = "\n".join(page.text.lower() for page in pages)

            hit_counts: dict[str, int] = {document_type: 0 for document_type in self.KEYWORDS}
            reason_parts: dict[str, list[str]] = {document_type: [] for document_type in self.KEYWORDS}

            for document_type, keywords in self.KEYWORDS.items():
                for keyword in keywords:
                    count = combined_text.count(keyword.lower())
                    if count > 0:
                        hit_counts[document_type] += count
                        reason_parts[document_type].append(f"{keyword}: {count}")

            total_hits = sum(hit_counts.values())
            if total_hits == 0:
                result_type = "sonstiges"
                confidence = 0.0
                reason = "Keine relevanten Schlüsselwörter gefunden."
            else:
                result_type = max(hit_counts, key=lambda key: hit_counts[key])
                confidence = hit_counts[result_type] / total_hits if total_hits > 0 else 0.0
                reason = "; ".join(reason_parts[result_type]) if reason_parts[result_type] else "Keine Treffer für den gewählten Typ."

            existing = session.exec(select(DocumentType).where(DocumentType.document_id == document_id)).first()
            if existing is not None:
                existing.type = result_type
                existing.confidence = max(0.0, min(1.0, float(confidence)))
                existing.reason = reason
                existing.classified_at = datetime.now(UTC)
                result = existing
            else:
                result = DocumentType(
                    document_id=document_id,
                    type=result_type,
                    confidence=max(0.0, min(1.0, float(confidence))),
                    reason=reason,
                )
                session.add(result)

            session.commit()
            session.refresh(result)
            return result

    # Liest den gespeicherten Klassifikationseintrag für ein Dokument.
    def get_type(self, document_id: str) -> DocumentType | None:
        with get_session() as session:
            return session.exec(select(DocumentType).where(DocumentType.document_id == document_id)).first()
