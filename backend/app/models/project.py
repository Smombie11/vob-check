"""Speichert ein Bauprojekt."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlmodel import Field, SQLModel


class Project(SQLModel, table=True):
    """Speichert ein Bauprojekt."""

    __tablename__ = "projects"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    name: str = Field(index=True)
    description: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column_kwargs={"onupdate": lambda: datetime.now(UTC)},
    )
    user_id: str = Field(default="default", index=True)
