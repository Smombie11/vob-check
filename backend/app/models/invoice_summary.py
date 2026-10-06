from datetime import UTC, datetime
from uuid import uuid4

from sqlmodel import Field, SQLModel


class InvoiceSummary(SQLModel, table=True):
    """Speichert die Summen einer Rechnung für die Prüfung."""

    __tablename__ = "invoice_summaries"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    document_id: str = Field(index=True, unique=True)
    netto_summe: float | None = Field(default=None)
    nachlass_prozent: float | None = Field(default=None)
    nachlass_betrag: float | None = Field(default=None)
    sicherheit_prozent: float | None = Field(default=None)
    sicherheit_betrag: float | None = Field(default=None)
    netto_nach_abzug: float | None = Field(default=None)
    mwst_prozent: float | None = Field(default=None)
    mwst_betrag: float | None = Field(default=None)
    brutto_summe: float | None = Field(default=None)
    extracted_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
