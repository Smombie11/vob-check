"""Überwacht Dokument-Uploads und startet die Agenten-Task-Verarbeitung."""

import threading


class AgentWatcherService:
    """Reagiert auf neue Dokumente und startet die Aufgabenplanung und -ausführung."""

    def __init__(self) -> None:
        """Initialisiert den Watcher mit einem Lock."""
        self._lock = threading.Lock()

    def on_document_uploaded(self, document_id: str, project_id: str = "default") -> None:
        """Wird aufgerufen, wenn ein neues Dokument hochgeladen wurde."""
        import time

        from app.db import get_session
        from app.models.document import Document
        from app.services.agent_orchestrator_service import agent_orchestrator_service
        from app.services.agent_planner_service import agent_planner_service

        print(f"[AGENT-WATCHER] Neues Dokument hochgeladen: {document_id} (project_id={project_id})")

        for attempt in range(5):
            with get_session() as session:
                document = session.get(Document, document_id)
            if document is not None:
                break
            if attempt < 4:
                time.sleep(0.5)
        else:
            print(f"[AGENT-WATCHER] Dokument {document_id} nicht in DB gefunden")
            return

        tasks = agent_planner_service.create_tasks_for_document(document_id, project_id=project_id)
        print(f"[AGENT-WATCHER] {len(tasks)} Tasks geplant")

        def run_in_background() -> None:
            # Nur ein Thread gleichzeitig
            self._lock.acquire(blocking=True)
            try:
                agent_orchestrator_service.run_agent_loop(max_iterations=50)
            finally:
                self._lock.release()

        thread = threading.Thread(target=run_in_background, daemon=True)
        thread.start()


# Singleton
agent_watcher_service = AgentWatcherService()
