from datetime import datetime, UTC
from uuid import uuid4

from sqlmodel import Field, SQLModel


# Dokumentmodell für hochgeladene Dateien.
class Document(SQLModel, table=True):
    __tablename__ = "documents"

    # Eindeutige Dokument-ID als UUID-String.
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)

    # Projektkennung; in Phase 1 fest auf "default" gesetzt.
    project_id: str = Field(default="default", index=True)

    # Benutzerkennung; in Phase 1 fest auf "default" gesetzt.
    user_id: str = Field(default="default", index=True)

    # Ursprünglicher Dateiname des Uploads.
    filename: str

    # Relativer Pfad innerhalb von storage/.
    file_path: str

    # Dateigröße in Bytes.
    file_size: int

    # MIME-Type der Datei, z. B. application/pdf.
    content_type: str

    # Zeitstempel des Uploads.
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    # Status der Datei im System.
    status: str = Field(default="uploaded")
