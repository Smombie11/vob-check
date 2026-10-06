from datetime import UTC, datetime
from uuid import uuid4

from sqlmodel import Field, SQLModel


class RuleViolation(SQLModel, table=True):
    """Speichert einen Regelverstoß, der bei der Prüfung gefunden wurde."""

    __tablename__ = "rule_violations"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    project_id: str = Field(default="default", index=True)
    lv_document_id: str = Field(index=True)
    rule_id: str = Field(index=True)
    rule_name: str
    paragraph: str
    severity: str
    lv_position_id: str | None = Field(default=None)
    comparison_result_id: str | None = Field(default=None)
    reason: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
