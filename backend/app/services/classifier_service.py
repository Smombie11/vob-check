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
    # Gewichtete Schluesselwoerter je Dokumenttyp.
    # Format: {typ: [(keyword, weight), ...]}
    # Hohe Gewichte (10+) = eindeutige Identifikatoren
    # Niedrige Gewichte (1-3) = generische Begriffe
    KEYWORDS = {
        "lv": [
            ("leistungsverzeichnis", 15),
            ("lv ", 8),
            ("lv-", 8),
            ("pos.", 2),
            ("einheitspreis", 5),
            ("oz", 1),           # zu generisch
            ("menge", 1),        # zu generisch
            ("ep", 1),           # zu generisch
            ("gp", 1),           # zu generisch
        ],
        "rechnung": [
            ("rechnung", 15),
            ("rechnungsnummer", 15),
            ("abschlagsrechnung", 15),
            ("netto", 5),
            ("brutto", 5),
            ("mwst", 5),
            ("umsatzsteuer", 5),
            ("zahlbar", 5),
            ("zahlungsbedingungen", 8),
            ("forderungsbetrag", 8),
        ],
        "aufmass": [
            ("aufmaß", 15),
            ("aufmass", 15),
            ("aufmaßblatt", 15),
            ("aufmaß zur", 10),
            ("länge", 3),
            ("breite", 3),
            ("höhe", 3),
            ("fläche", 3),
        ],
        "nachtrag": [
            ("nachtrag", 15),
            ("nachtragsvereinbarung", 15),
            ("nachtragsauftrag", 15),
            ("zusatzauftrag", 15),
        ],
        "vertrag": [
            ("vertrag", 12),
            ("vereinbarung", 8),
            ("vob", 5),
            ("bgb", 5),
            ("parteien", 5),
            ("auftraggeber", 3),
            ("auftragnehmer", 3),
        ],
        "buergschaft": [
            ("bürgschaft", 15),
            ("bürgschein", 15),
            ("selbstschuldnerisch", 15),
            ("einrede der vorausklage", 15),
            ("bürgschaftssumme", 15),
            ("bürgschaftserklärung", 15),
            ("bürgschaftsforderung", 15),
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
                for keyword, weight in keywords:
                    count = combined_text.count(keyword.lower())
                    if count > 0:
                        hit_counts[document_type] += count * weight
                        reason_parts[document_type].append(f"{keyword}({weight}): {count}")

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
