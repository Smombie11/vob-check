from datetime import datetime, UTC
from uuid import uuid4

from sqlmodel import Field, SQLModel


class DocumentPage(SQLModel, table=True):
    """Modell für die extrahierten Textinhalte einer PDF-Seite."""

    __tablename__ = "document_pages"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    document_id: str = Field(index=True)
    page_number: int
    text: str
    method: str
    confidence: float
    extracted_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
