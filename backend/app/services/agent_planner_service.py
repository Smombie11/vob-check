"""Service zur Planung von Agenten-Aufgaben für Dokumente."""

from sqlmodel import select

from app.db import get_session
from app.models.agent_task import AgentTask
from app.models.document import Document


class AgentPlannerService:
    """Erstellt und verwaltet Agenten-Aufgaben für ein Dokument."""

    def create_tasks_for_document(
        self, document_id: str, project_id: str = "default"
    ) -> list[AgentTask]:
        """
        Plant die Agenten-Aufgaben für ein neu hochgeladenes Dokument.

        1. Prüfe, ob das Dokument in der DB existiert.
        2. Erstelle vier Tasks in dieser Reihenfolge mit absteigender Priorität:
           - "ocr" (Priorität 10)
           - "classify" (Priorität 8)
           - "extract" (Priorität 6)
           - "compare" (Priorität 4)
        3. Jeder Task bekommt Status "pending", die document_id und project_id.
        4. Speichere alle in der DB (session.add + commit).
        5. Logge die Erstellung mit print(f"[AGENT] Task erstellt: {task_type} für {document_id}").
        6. Gib die Liste der Tasks zurück.
        """
        with get_session() as session:
            statement = select(Document).where(Document.id == document_id)
            document = session.exec(statement).first()

            if document is None:
                raise ValueError(f"Dokument nicht gefunden: {document_id}")

            task_specs: list[tuple[str, int]] = [
                ("ocr", 10),
                ("classify", 8),
                ("extract", 6),
                ("compare", 4),
            ]

            tasks: list[AgentTask] = []
            for task_type, priority in task_specs:
                task = AgentTask(
                    project_id=project_id,
                    user_id=document.user_id if hasattr(document, "user_id") else "default",
                    document_id=document_id,
                    task_type=task_type,
                    status="pending",
                    priority=priority,
                )
                session.add(task)
                tasks.append(task)
                print(f"[AGENT] Task erstellt: {task_type} für {document_id}")

            session.commit()

            for task in tasks:
                session.refresh(task)

            return tasks


# Singleton
agent_planner_service = AgentPlannerService()
