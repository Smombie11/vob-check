"""Überwacht einen Ordner auf neue PDFs und triggert den Agenten."""

import shutil
from pathlib import Path
from uuid import uuid4

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from app.db import get_session
from app.models.document import Document
from app.services.agent_watcher_service import agent_watcher_service


class PdfHandler(FileSystemEventHandler):
    """Handler für neue PDF-Dateien im überwachten Ordner."""

    def __init__(self, project_id: str = "default") -> None:
        self.project_id = project_id

    def on_created(self, event) -> None:
        """Wird aufgerufen, wenn eine neue Datei erstellt wird."""
        if event.is_directory:
            return
        if not event.src_path.lower().endswith(".pdf"):
            return
        print(f"[FOLDER-WATCHER] Neue PDF: {event.src_path}")
        try:
            self._process_pdf(event.src_path)
        except Exception as e:
            print(f"[FOLDER-WATCHER] Fehler: {e}")

    def _process_pdf(self, src_path: str) -> None:
        """Kopiert die PDF in den storage-Ordner und triggert den Agenten."""
        storage_dir = Path(__file__).resolve().parents[3] / "storage" / self.project_id
        storage_dir.mkdir(parents=True, exist_ok=True)
        doc_id = str(uuid4())
        dest = storage_dir / f"{doc_id}.pdf"
        shutil.copy2(src_path, dest)
        with get_session() as session:
            document = Document(
                id=doc_id,
                filename=Path(src_path).name,
                file_path=f"{self.project_id}/{doc_id}.pdf",
                content_type="application/pdf",
                file_size=dest.stat().st_size,
                project_id=self.project_id,
                status="uploaded",
            )
            session.add(document)
            session.commit()
        agent_watcher_service.on_document_uploaded(doc_id, project_id=self.project_id)


class FolderWatcherService:
    """Überwacht einen Ordner auf neue PDFs."""

    def __init__(self) -> None:
        self._observer = None
        self._watch_path = None

    def start(self, path: str, project_id: str = "default") -> None:
        """Startet die Überwachung eines Ordners."""
        if self._observer is not None:
            print("[FOLDER-WATCHER] Läuft bereits.")
            return
        watch_dir = Path(path)
        watch_dir.mkdir(parents=True, exist_ok=True)
        handler = PdfHandler(project_id=project_id)
        self._observer = Observer()
        self._observer.schedule(handler, str(watch_dir), recursive=False)
        self._observer.start()
        self._watch_path = str(watch_dir)
        print(f"[FOLDER-WATCHER] Überwache: {watch_dir}")

    def stop(self) -> None:
        """Stoppt die Überwachung."""
        if self._observer is not None:
            self._observer.stop()
            self._observer.join(timeout=5)
            self._observer = None
            self._watch_path = None
            print("[FOLDER-WATCHER] Gestoppt.")


# Singleton
folder_watcher_service = FolderWatcherService()
