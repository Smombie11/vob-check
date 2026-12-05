"""Benutzerkonten für Anmeldung und Benutzer-Isolation."""

from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: str = Field(primary_key=True)
    email: str = Field(index=True, unique=True)
    password_hash: str
    role: str = Field(default="customer", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
