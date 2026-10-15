"""Speichert eine einzelne Chat-Nachricht (User oder Assistant)."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlmodel import Field, SQLModel


class ChatMessage(SQLModel, table=True):
    """Repräsentiert eine einzelne Chat-Nachricht im System."""

    __tablename__ = "chat_messages"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    """Eindeutige ID der Nachricht."""

    document_id: str | None = Field(default=None, index=True)
    """Optionale Referenz auf ein Dokument (für kontextbezogene Chats)."""

    role: str
    """'user' oder 'assistant'."""

    content: str
    """Der Text der Nachricht."""

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    """Zeitpunkt der Erstellung der Nachricht."""
