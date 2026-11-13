"""Orchestriert die Ausführung von Agenten-Aufgaben und deren Ergebnisprotokollierung."""


class AgentOrchestratorService:
    """Verarbeitet pendende Agenten-Aufgaben in der Reihenfolge ihrer Priorität."""

    def process_next_task(self) -> dict:
        """Nimmt die nächste ausstehende Aufgabe und führt sie aus."""
        from sqlmodel import select

        from app.db import get_session
        from app.models.agent_task import AgentLog, AgentTask

        with get_session() as session:
            task = session.exec(
                select(AgentTask)
                .where(AgentTask.status == "pending")
                .order_by(AgentTask.priority.desc(), AgentTask.created_at.asc())
            ).first()

            if not task:
                return {"status": "idle"}

            task_id = task.id
            task_type = task.task_type
            document_id = task.document_id
            task.status = "running"
            session.add(task)
            session.commit()
            session.refresh(task)

        print(f"[AGENT-ORCH] Führe Task aus: {task_type}")

        from app.services.agent_tool_service import agent_tool_service

        result = {"status": "error", "message": "Unbekannter Task-Typ"}

        if task_type == "ocr":
            result = agent_tool_service.run_ocr(document_id)
        elif task_type == "classify":
            result = agent_tool_service.run_classify(document_id)
        elif task_type == "extract":
            result = agent_tool_service.run_extract(document_id)
        elif task_type == "compare":
            result = agent_tool_service.run_compare(document_id)

        task_status = "done" if result.get("status") == "ok" else "error"

        with get_session() as session:
            task_db = session.get(AgentTask, task_id)
            if task_db is not None:
                task_db.status = task_status
                if task_status == "done":
                    task_db.result = str(result)
                else:
                    task_db.error_message = result.get("message", "Unbekannter Fehler")
                session.add(task_db)

                log = AgentLog(agent_task_id=task_id, action=task_type, details=str(result))
                session.add(log)
                session.commit()

        print(f"[AGENT-ORCH] Task {task_id} beendet mit Status: {task_status}")
        return result

    def run_agent_loop(self, max_iterations: int = 50) -> list[dict]:
        """Führt alle pending Tasks aus, bis keine mehr da sind."""
        results: list[dict] = []
        idle_count = 0

        for _ in range(max_iterations):
            res = self.process_next_task()
            results.append(res)

            if res.get("status") == "idle":
                idle_count += 1
                if idle_count >= 3:
                    # 3x hintereinander idle → wirklich fertig
                    break
            else:
                idle_count = 0

        return results


# Singleton
agent_orchestrator_service = AgentOrchestratorService()
