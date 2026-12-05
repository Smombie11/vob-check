"""Agenten-Aufgaben und zugehörige Protokoll-/Speicher-Modelle."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlmodel import Field, SQLModel


class AgentTask(SQLModel, table=True):
    """Repräsentiert eine einzelne Agenten-Aufgabe im Projekt."""

    __tablename__ = "agent_tasks"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    """Eindeutige ID der Aufgabe als UUID-String."""

    project_id: str = Field(default="default", index=True)
    """Projektkennung, zu der die Aufgabe gehört."""

    document_id: str | None = Field(default=None, foreign_key="documents.id", index=True)
    """Optionale Referenz auf das zu bearbeitende Dokument."""

    task_type: str
    """Art der Aufgabe, z. B. OCR, Klassifikation oder Extraktion."""

    status: str = Field(default="pending", index=True)
    """Aktueller Status der Aufgabe."""

    priority: int = Field(default=1)
    """Priorität der Aufgabe; höhere Werte sind wichtiger."""

    payload: str | None = Field(default=None)
    """Zusätzliche Parameter als JSON-String."""

    result: str | None = Field(default=None)
    """Ergebnis der Aufgabe als JSON-String."""

    error_message: str | None = Field(default=None)
    """Fehlermeldung, wenn die Aufgabe fehlgeschlagen ist."""

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    """Zeitpunkt der Erstellung der Aufgabe in UTC."""

    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column_kwargs={"onupdate": lambda: datetime.now(UTC)},
    )
    """Zeitpunkt der letzten Aktualisierung der Aufgabe in UTC."""

    user_id: str = Field(default="default", index=True)
    """Benutzerkennung, die angibt, welchem Benutzer die Aufgabe zugewiesen ist."""


class AgentLog(SQLModel, table=True):
    """Protokolliert Aktionen, die im Rahmen einer Agenten-Aufgabe ausgeführt wurden."""

    __tablename__ = "agent_logs"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    """Eindeutige ID des Log-Eintrags als UUID-String."""

    agent_task_id: str = Field(foreign_key="agent_tasks.id", index=True)
    """Referenz auf die zugehörige Agenten-Aufgabe."""

    action: str
    """Durchgeführte Aktion oder Ereignis."""

    details: str | None = Field(default=None)
    """Detaillierte Informationen zur Aktion als Text oder JSON-String."""

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    """Zeitpunkt der Erstellung des Log-Eintrags in UTC."""


class ProjectMemory(SQLModel, table=True):
    """Speichert projekt- und dokumentbezogene Erinnerungen der Agenten."""

    __tablename__ = "project_memories"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    """Eindeutige ID der Erinnerung als UUID-String."""

    project_id: str = Field(index=True)
    """Projektkennung, zu der die Erinnerung gehört."""

    document_id: str = Field(index=True)
    """Referenz auf das primäre Dokument der Erinnerung."""

    related_document_id: str | None = Field(default=None, index=True)
    """Optionale Referenz auf ein zugehöriges zweites Dokument."""

    memory_type: str
    """Art der Erinnerung, z. B. Rechnung gehört zu LV."""

    content: str
    """Inhalt der Erinnerung als JSON-String mit den Details."""

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    """Zeitpunkt der Erstellung der Erinnerung in UTC."""
