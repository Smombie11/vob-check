#!/usr/bin/env python3
"""Löscht alle Agent-Tasks mit Status 'error' und bereinigt leere Dokumente."""

from __future__ import annotations

import argparse

from sqlmodel import Session, select

from app.db import engine
from app.models.agent_task import AgentTask
from app.models.document import Document


def delete_error_tasks(session: Session) -> int:
    """Löscht alle Tasks mit Status 'error'."""
    tasks = session.exec(select(AgentTask).where(AgentTask.status == "error")).all()
    for task in tasks:
        session.delete(task)
    session.commit()
    return len(tasks)


def find_documents_without_tasks(session: Session) -> list[Document]:
    """Findet Dokumente, bei denen nach dem Löschen keine Tasks mehr übrig sind."""
    return session.exec(
        select(Document)
        .where(~Document.id.in_(select(AgentTask.document_id).where(AgentTask.document_id.is_not(None))))
    ).all()


def mark_or_delete_documents(session: Session, documents: list[Document], delete_documents: bool) -> int:
    """Markiert oder löscht Dokumente ohne verbliebene Tasks."""
    for document in documents:
        if delete_documents:
            session.delete(document)
        else:
            document.status = "error"
    session.commit()
    return len(documents)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fehler-Tasks und leere Dokumente bereinigen.")
    parser.add_argument("--delete-documents", action="store_true", help="Dokumente ohne Tasks löschen statt nur zu markieren.")
    parser.add_argument("--yes", action="store_true", help="Ohne Bestätigung ausführen.")
    args = parser.parse_args()

    if not args.yes:
        answer = input("Achtung: Nach einem Backup werden alle Tasks mit Status 'error' gelöscht. Fortfahren? [y/N]: ")
        if answer.strip().lower() not in {"y", "yes"}:
            print("Abbruch: Keine Änderungen wurden gespeichert.")
            return

    with Session(engine) as session:
        deleted_tasks = delete_error_tasks(session)
        print(f"{deleted_tasks} Tasks mit Status 'error' gelöscht.")

        empty_documents = find_documents_without_tasks(session)
        if not empty_documents:
            print("Keine Dokumente gefunden, bei denen alle Tasks gelöscht wurden.")
            return

        if args.delete_documents:
            removed_count = mark_or_delete_documents(session, empty_documents, delete_documents=True)
            print(f"{removed_count} Dokumente ohne verbliebene Tasks wurden gelöscht.")
        else:
            marked_count = mark_or_delete_documents(session, empty_documents, delete_documents=False)
            print(f"{marked_count} Dokumente ohne verbliebene Tasks wurden als 'error' markiert.")


if __name__ == "__main__":
    main()
