from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from sqlmodel import Session, select

from app.db import get_session
from app.models.document import Document


# Dienst für das Speichern und Auflisten von Dokumenten.
class DocumentService:
    # Prüft die Datei gemäß den Anforderungen für Phase 1.
    def validate(self, file: UploadFile) -> None:
        filename = (file.filename or "").lower()
        content_type = file.content_type or ""

        if not filename.endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Nur PDF-Dateien sind erlaubt.")

        if content_type != "application/pdf":
            raise HTTPException(status_code=400, detail="Content-Type muss application/pdf sein.")

        file_size = 0
        try:
            file.file.seek(0, 2)
            file_size = file.file.tell()
            file.file.seek(0)
        except Exception as exc:  # pragma: no cover - nur defensive Absicherung.
            raise HTTPException(status_code=400, detail="Datei konnte nicht gelesen werden.") from exc

        max_size = 50 * 1024 * 1024
        if file_size > max_size:
            raise HTTPException(status_code=413, detail="Datei überschreitet die maximale Größe von 50 MB.")

    # Speichert die hochgeladene PDF-Datei und legt den DB-Eintrag an.
    async def save(self, file: UploadFile, project_id: str, user_id: str = "default") -> Document:
        self.validate(file)

        document_id = str(uuid4())
        target_folder = Path(__file__).resolve().parents[3] / "storage" / project_id
        target_folder.mkdir(parents=True, exist_ok=True)

        file_contents = await file.read()
        target_path = target_folder / f"{document_id}.pdf"
        target_path.write_bytes(file_contents)

        relative_path = f"{project_id}/{document_id}.pdf"
        document = Document(
            id=document_id,
            project_id=project_id,
            user_id=user_id,
            filename=file.filename or "upload.pdf",
            file_path=relative_path,
            file_size=len(file_contents),
            content_type=file.content_type or "application/pdf",
            status="uploaded",
        )

        with get_session() as session:
            session.add(document)
            session.commit()
            session.refresh(document)

        print(f"[UPLOAD] Dokument {document.id} hochgeladen mit project_id={project_id}")

        return document

    # Liest alle Dokumente für ein Projekt, sortiert nach neuestem Upload.
    def list(self, project_id: str) -> list[Document]:
        with get_session() as session:
            statement = (
                select(Document)
                .where(Document.project_id == project_id)
                .order_by(Document.uploaded_at.desc())
            )
            results = session.exec(statement)
            return list(results.all())
