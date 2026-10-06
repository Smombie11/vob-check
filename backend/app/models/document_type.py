from datetime import UTC, datetime
from uuid import uuid4

from sqlmodel import Field, SQLModel


class DocumentType(SQLModel, table=True):
    """Speichert den regelbasiert klassifizierten Dokumenttyp."""

    __tablename__ = "document_types"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    document_id: str = Field(index=True, unique=True)
    type: str = Field(description="Ein Dokumenttyp: lv, rechnung, aufmass, nachtrag, vertrag oder sonstiges")
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str
    classified_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
