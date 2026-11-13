"""Service für das Projekt-Gedächtnis zwischen Dokumenten."""

from __future__ import annotations

from sqlmodel import select


class MemoryService:
    """Verwaltet Beziehungen zwischen Dokumenten im selben Projekt."""

    def link_documents(self, document_id: str, document_type: str, project_id: str = "default") -> None:
        """
        Verknüpft ein Dokument mit den passenden anderen Dokumenten im Projekt.

        - Wenn document_type == "rechnung": Suche ein LV im Projekt und speichere
          in project_memories: memory_type="rechnung_gehoert_zu_lv",
          document_id=rechnung_id, related_document_id=lv_id.
        - Wenn document_type == "aufmass": Suche ein LV und speichere
          memory_type="aufmass_gehoert_zu_lv".
        - Wenn document_type == "lv": Suche Rechnungen und Aufmaße und speichere
          memory_type="lv_hat_rechnung" / "lv_hat_aufmass".
        """
        from app.db import get_session
        from app.models.document import Document
        from app.models.document_type import DocumentType
        from app.models.project_memory import ProjectMemory

        with get_session() as session:
            if document_type == "rechnung":
                lv_types = session.exec(select(DocumentType).where(DocumentType.type == "lv")).all()
                lv_candidates: list[str] = []
                for lv_type in lv_types:
                    document = session.get(Document, lv_type.document_id)
                    if document is not None and document.project_id == project_id:
                        lv_candidates.append(lv_type.document_id)

                for lv_id in lv_candidates:
                    # Richtung 1: Rechnung → LV
                    self._upsert_memory(
                        session=session,
                        project_id=project_id,
                        document_id=document_id,
                        related_document_id=lv_id,
                        memory_type="rechnung_gehoert_zu_lv",
                    )
                    # Richtung 2: LV → Rechnung
                    self._upsert_memory(
                        session=session,
                        project_id=project_id,
                        document_id=lv_id,
                        related_document_id=document_id,
                        memory_type="lv_hat_rechnung",
                    )

            elif document_type == "aufmass":
                lv_types = session.exec(select(DocumentType).where(DocumentType.type == "lv")).all()
                lv_candidates: list[str] = []
                for lv_type in lv_types:
                    document = session.get(Document, lv_type.document_id)
                    if document is not None and document.project_id == project_id:
                        lv_candidates.append(lv_type.document_id)

                for lv_id in lv_candidates:
                    # Richtung 1: Aufmaß → LV
                    self._upsert_memory(
                        session=session,
                        project_id=project_id,
                        document_id=document_id,
                        related_document_id=lv_id,
                        memory_type="aufmass_gehoert_zu_lv",
                    )
                    # Richtung 2: LV → Aufmaß
                    self._upsert_memory(
                        session=session,
                        project_id=project_id,
                        document_id=lv_id,
                        related_document_id=document_id,
                        memory_type="lv_hat_aufmass",
                    )

            elif document_type == "lv":
                related_types = session.exec(
                    select(DocumentType).where(DocumentType.type.in_(["rechnung", "aufmass"]))
                ).all()
                for related_type in related_types:
                    document = session.get(Document, related_type.document_id)
                    if document is not None and document.project_id == project_id:
                        if related_type.type == "rechnung":
                            self._upsert_memory(
                                session=session,
                                project_id=project_id,
                                document_id=document_id,
                                related_document_id=related_type.document_id,
                                memory_type="lv_hat_rechnung",
                            )
                        elif related_type.type == "aufmass":
                            self._upsert_memory(
                                session=session,
                                project_id=project_id,
                                document_id=document_id,
                                related_document_id=related_type.document_id,
                                memory_type="lv_hat_aufmass",
                            )

            session.commit()

    def get_related_documents(self, document_id: str, project_id: str = "default") -> dict:
        """
        Liefert verwandte Dokumente für ein Dokument.
        Rückgabe: {"lv": [...], "rechnung": [...], "aufmass": [...]}
        """
        from app.db import get_session
        from app.models.project_memory import ProjectMemory

        result: dict[str, list[str]] = {"lv": [], "rechnung": [], "aufmass": []}

        with get_session() as session:
            memories = session.exec(
                select(ProjectMemory).where(
                    ProjectMemory.project_id == project_id,
                    (ProjectMemory.document_id == document_id)
                    | (ProjectMemory.related_document_id == document_id),
                )
            ).all()

            for memory in memories:
                if memory.memory_type == "rechnung_gehoert_zu_lv":
                    if memory.document_id == document_id:
                        result["lv"].append(memory.related_document_id or "")
                    if memory.related_document_id == document_id:
                        result["rechnung"].append(memory.document_id)
                elif memory.memory_type == "aufmass_gehoert_zu_lv":
                    if memory.document_id == document_id:
                        result["lv"].append(memory.related_document_id or "")
                    if memory.related_document_id == document_id:
                        result["aufmass"].append(memory.document_id)
                elif memory.memory_type == "lv_hat_rechnung":
                    if memory.document_id == document_id:
                        result["rechnung"].append(memory.related_document_id or "")
                    if memory.related_document_id == document_id:
                        result["lv"].append(memory.document_id)
                elif memory.memory_type == "lv_hat_aufmass":
                    if memory.document_id == document_id:
                        result["aufmass"].append(memory.related_document_id or "")
                    if memory.related_document_id == document_id:
                        result["lv"].append(memory.document_id)

        for key in result:
            result[key] = list(dict.fromkeys([value for value in result[key] if value]))

        return result

    def get_lv_for_rechnung(self, rechnung_document_id: str) -> str | None:
        """Liefert die LV-ID für eine Rechnung (oder None)."""
        from app.db import get_session
        from app.models.project_memory import ProjectMemory

        with get_session() as session:
            memory = session.exec(
                select(ProjectMemory).where(
                    ProjectMemory.memory_type == "rechnung_gehoert_zu_lv",
                    ProjectMemory.document_id == rechnung_document_id,
                )
            ).first()
            if memory is None:
                return None
            return memory.related_document_id

    def get_lv_for_aufmass(self, aufmass_document_id: str) -> str | None:
        """Liefert die LV-ID für ein Aufmaß (oder None)."""
        from app.db import get_session
        from app.models.project_memory import ProjectMemory

        with get_session() as session:
            memory = session.exec(
                select(ProjectMemory).where(
                    ProjectMemory.memory_type == "aufmass_gehoert_zu_lv",
                    ProjectMemory.document_id == aufmass_document_id,
                )
            ).first()
            if memory is None:
                return None
            return memory.related_document_id

    def _upsert_memory(
        self,
        session,
        project_id: str,
        document_id: str,
        related_document_id: str,
        memory_type: str,
    ) -> None:
        """Erstellt oder ersetzt eine bestehende Erinnerungsbeziehung."""
        from app.models.project_memory import ProjectMemory

        existing = session.exec(
            select(ProjectMemory).where(
                ProjectMemory.project_id == project_id,
                ProjectMemory.document_id == document_id,
                ProjectMemory.related_document_id == related_document_id,
                ProjectMemory.memory_type == memory_type,
            )
        ).first()

        if existing is None:
            content = (
                '{'
                f'"project_id": "{project_id}", '
                f'"document_id": "{document_id}", '
                f'"related_document_id": "{related_document_id}", '
                f'"memory_type": "{memory_type}"'
                '}'
            )
            session.add(
                ProjectMemory(
                    project_id=project_id,
                    document_id=document_id,
                    related_document_id=related_document_id,
                    memory_type=memory_type,
                    content=content,
                )
            )


# Singleton
memory_service = MemoryService()
