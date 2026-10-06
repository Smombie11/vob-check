from datetime import UTC, datetime
from pathlib import Path
import os
from uuid import uuid4

import fitz
import pytesseract
from pdf2image import convert_from_path
from fastapi import HTTPException
from sqlmodel import Session, select

from app.db import get_session
from app.models.document import Document
from app.models.document_page import DocumentPage

MIN_TEXT_LENGTH = 100
TESSERACT_LANG = "deu+eng"
OCR_DPI = 200


class OcrService:
    """Extrahiert Text aus PDF-Dokumenten und speichert die Seiten als DocumentPage."""

    def extract(self, document_id: str) -> list[DocumentPage]:
        """Liest einen PDF, extrahiert den Text je Seite und speichert die Ergebnisse."""
        with get_session() as session:
            statement = (
                select(Document)
                .where(Document.id == document_id)
                .where(Document.project_id == "default")
            )
            document = session.exec(statement).first()

            if document is None:
                raise HTTPException(status_code=404, detail="Document not found.")

            pdf_path = (
                Path(__file__).resolve().parents[3]
                / "storage"
                / document.project_id
                / f"{document_id}.pdf"
            )
            if not pdf_path.exists():
                raise HTTPException(status_code=404, detail="PDF file not found.")

            existing_pages = session.exec(
                select(DocumentPage).where(DocumentPage.document_id == document_id)
            ).all()
            if existing_pages:
                for page in existing_pages:
                    session.delete(page)
                session.commit()

            extracted_pages: list[DocumentPage] = []

            with fitz.open(str(pdf_path)) as pdf_document:
                for page_number in range(pdf_document.page_count):
                    page = pdf_document[page_number]
                    text = (page.get_text("text") or "").strip()
                    method = "text"
                    confidence = 1.0

                    if len(text) < MIN_TEXT_LENGTH:
                        poppler_path = os.environ.get("POPPLER_PATH")
                        images = convert_from_path(
                            str(pdf_path),
                            dpi=OCR_DPI,
                            poppler_path=poppler_path,
                            first_page=page_number + 1,
                            last_page=page_number + 1,
                        )

                        if images:
                            image = images[0]
                            text = pytesseract.image_to_string(image, lang=TESSERACT_LANG).strip()
                            method = "ocr"

                            data = pytesseract.image_to_data(
                                image,
                                lang=TESSERACT_LANG,
                                output_type=pytesseract.Output.DICT,
                            )
                            confidences = [
                                float(value)
                                for value in data.get("conf", [])
                                if value not in ("", "-1", None)
                            ]
                            confidence = max(confidences) / 100.0 if confidences else 0.0

                    page_record = DocumentPage(
                        id=str(uuid4()),
                        document_id=document_id,
                        page_number=page_number + 1,
                        text=text,
                        method=method,
                        confidence=confidence,
                        extracted_at=datetime.now(UTC),
                    )
                    session.add(page_record)
                    extracted_pages.append(page_record)

            session.commit()
            for page in extracted_pages:
                session.refresh(page)

            return extracted_pages

    def list_pages(self, document_id: str) -> list[DocumentPage]:
        """Liest alle gespeicherten Seiten eines Dokuments und sortiert sie nach Seitenzahl."""
        with get_session() as session:
            statement = (
                select(DocumentPage)
                .where(DocumentPage.document_id == document_id)
                .order_by(DocumentPage.page_number.asc())
            )
            results = session.exec(statement)
            return list(results.all())
