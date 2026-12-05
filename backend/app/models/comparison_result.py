"""Speichert ein Vergleichsergebnis zwischen LV-Position und Rechnungs-/Aufmaß-Position."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlmodel import Field, SQLModel


class ComparisonResult(SQLModel, table=True):
    __tablename__ = "comparison_results"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    project_id: str = Field(default="default", index=True)
    user_id: str = Field(default="default", index=True)
    lv_document_id: str = Field(index=True)
    lv_position_id: str
    rechnung_position_id: str | None = Field(default=None)
    aufmass_position_id: str | None = Field(default=None)
    status: str  # "gruen", "gelb", "rot"
    deviation_type: str  # "menge", "preis", "fehlt", "unklar"
    deviation_value: float | None = Field(default=None)
    reason: str
    vob_reference: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
