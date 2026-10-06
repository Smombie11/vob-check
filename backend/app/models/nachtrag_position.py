"""Speichert eine einzelne Nachtragsposition mit den extrahierten Werten."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlmodel import Field, SQLModel


class NachtragPosition(SQLModel, table=True):
    __tablename__ = "nachtrag_positions"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    document_id: str = Field(index=True)
    oz: str
    description: str
    unit: str
    quantity: float | None = Field(default=None)
    unit_price: float | None = Field(default=None)
    total_price: float | None = Field(default=None)
    page_number: int
    source_text: str
    extracted_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
