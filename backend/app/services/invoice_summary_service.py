import re

from fastapi import HTTPException
from sqlmodel import select

from app.db import get_session
from app.models.document import Document
from app.models.document_page import DocumentPage
from app.models.invoice_summary import InvoiceSummary


class InvoiceSummaryService:
    """Extrahiert Summen (Nachlass, Sicherheit, MwSt) aus Rechnungen."""

    def _load_text(self, document_id: str) -> str:
        with get_session() as session:
            document = session.get(Document, document_id)
            if document is None or document.project_id != "default":
                return ""

            pages = session.exec(
                select(DocumentPage)
                .where(DocumentPage.document_id == document_id)
                .order_by(DocumentPage.page_number.asc())
            ).all()
            return "\n".join(page.text for page in pages)

    def _find_amount(self, text: str, label: str) -> float | None:
        """
        Findet den Betrag NACH einem Label.
        Sucht nach dem Label und nimmt die erste Zahl (deutsches Format) danach.
        """
        if not text:
            return None

        label_pos = text.lower().find(label.lower())
        if label_pos == -1:
            return None

        snippet = text[label_pos + len(label) : label_pos + len(label) + 200]
        match = re.search(r"-?\d{1,3}(?:\.\d{3})*,\d{2}", snippet)
        if match is None:
            return None

        return self._parse_german_float(match.group(0))

    def _parse_german_float(self, text: str) -> float | None:
        cleaned = text.strip().replace("€", "").replace(" ", "")
        if not cleaned:
            return None

        normalized = cleaned.replace(".", "").replace(",", ".")
        try:
            return float(normalized)
        except ValueError:
            return None

    def extract(self, document_id: str) -> InvoiceSummary:
        """
        Extrahiert die Summen einer Rechnung aus dem OCR-Text.

        Sucht nach den Feldern in dieser Reihenfolge:
        - netto_summe (nach "Gesamtpreis")
        - nachlass_prozent und nachlass_betrag (nach "Nachlass")
        - sicherheit_prozent und sicherheit_betrag (erst nach dem Nachlass-Match)
        - netto_nach_abzug, mwst_betrag und brutto_summe (aus dem Block nach dem Sicherheits-Match)
        - mwst_prozent (nach "Umsatzsteuer")

        Idempotent: überschreibt vorhandenen Eintrag.
        """
        text = self._load_text(document_id)
        if not text:
            raise HTTPException(status_code=404, detail="Dokument nicht gefunden oder keine Seiten.")

        netto_summe = self._find_amount(text, "Gesamtpreis")

        nachlass_prozent = None
        nachlass_betrag = None
        nachlass_match = re.search(
            r"Nachlass[^\n]*\n[\s\S]*?(-?\d+)\s*%\s*\((-?\d{1,3}(?:\.\d{3})*,\d{2})",
            text,
            re.IGNORECASE,
        )
        if nachlass_match:
            nachlass_prozent = abs(float(nachlass_match.group(1)))
            nachlass_betrag = self._parse_german_float(nachlass_match.group(2))

        sicherheit_prozent = None
        sicherheit_betrag = None
        sicherheit_end_absolute = None

        if nachlass_match is not None:
            after_nachlass = text[nachlass_match.end() :]
            sicherheit_local = re.search(
                r"(-?\d+)\s*%\s*\((-?\d{1,3}(?:\.\d{3})*,\d{2})",
                after_nachlass,
                re.IGNORECASE,
            )
            if sicherheit_local is not None:
                sicherheit_prozent = abs(float(sicherheit_local.group(1)))
                sicherheit_betrag = self._parse_german_float(sicherheit_local.group(2))
                sicherheit_end_absolute = nachlass_match.end() + sicherheit_local.end()

        mwst_prozent = None
        mwst_match = re.search(r"Umsatzsteuer\s*(\d+)\s*%", text, re.IGNORECASE)
        if mwst_match:
            mwst_prozent = float(mwst_match.group(1))

        netto_nach_abzug = None
        mwst_betrag = None
        brutto_summe = None

        if sicherheit_end_absolute is not None:
            after_sicherheit = text[sicherheit_end_absolute:]
            summen_nachher = re.findall(r"(\d{1,3}(?:\.\d{3})*,\d{2})\s*EUR", after_sicherheit)
            if len(summen_nachher) >= 3:
                netto_nach_abzug = self._parse_german_float(summen_nachher[0])
                mwst_betrag = self._parse_german_float(summen_nachher[1])
                brutto_summe = self._parse_german_float(summen_nachher[2])

        with get_session() as session:
            existing = session.exec(
                select(InvoiceSummary).where(InvoiceSummary.document_id == document_id)
            ).first()

            if existing is not None:
                existing.netto_summe = netto_summe
                existing.nachlass_prozent = nachlass_prozent
                existing.nachlass_betrag = nachlass_betrag
                existing.sicherheit_prozent = sicherheit_prozent
                existing.sicherheit_betrag = sicherheit_betrag
                existing.netto_nach_abzug = netto_nach_abzug
                existing.mwst_prozent = mwst_prozent
                existing.mwst_betrag = mwst_betrag
                existing.brutto_summe = brutto_summe
                result = existing
            else:
                result = InvoiceSummary(
                    document_id=document_id,
                    netto_summe=netto_summe,
                    nachlass_prozent=nachlass_prozent,
                    nachlass_betrag=nachlass_betrag,
                    sicherheit_prozent=sicherheit_prozent,
                    sicherheit_betrag=sicherheit_betrag,
                    netto_nach_abzug=netto_nach_abzug,
                    mwst_prozent=mwst_prozent,
                    mwst_betrag=mwst_betrag,
                    brutto_summe=brutto_summe,
                )
                session.add(result)

            session.commit()
            session.refresh(result)
            return result

    def get_summary(self, document_id: str) -> InvoiceSummary | None:
        """Liest die gespeicherten Summen für ein Dokument."""
        with get_session() as session:
            return session.exec(
                select(InvoiceSummary).where(InvoiceSummary.document_id == document_id)
            ).first()
