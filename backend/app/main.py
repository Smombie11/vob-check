from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import case, func
from sqlmodel import select

from app.core.auth import encode_user_token, get_current_user_id
from app.core.config import settings
from app.core.license import get_license_status, is_trial_expired
from app.db import get_session, init_db
from app.models.agent_task import AgentTask
from app.models.aufmass_position import AufmassPosition
from app.models.chat_message import ChatMessage
from app.models.comparison_result import ComparisonResult
from app.models.document import Document
from app.models.document_page import DocumentPage
from app.models.document_type import DocumentType
from app.models.invoice_summary import InvoiceSummary
from app.models.lv_position import LVPosition
from app.models.nachtrag_position import NachtragPosition
from app.models.project import Project
from app.models.rechnung_position import RechnungPosition
from app.models.rule_violation import RuleViolation
from app.models.user import User
from app.services.agent_orchestrator_service import agent_orchestrator_service
from app.services.agent_watcher_service import agent_watcher_service
from app.services.aufmass_extractor_service import AufmassExtractorService
from app.services.chat_service import chat_service
from app.services.classifier_service import ClassifierService
from app.services.comparison_service import ComparisonService
from app.services.document_service import DocumentService
from app.services.excel_import_service import ExcelImportService
from app.services.folder_watcher_service import folder_watcher_service
from app.services.invoice_summary_service import InvoiceSummaryService
from app.services.lv_extractor_service import LvExtractorService
from app.services.ki_lv_extractor_service import ki_lv_extractor_service
from app.services.ki_rechnung_extractor_service import ki_rechnung_extractor_service
from app.services.ki_aufmass_extractor_service import ki_aufmass_extractor_service
from app.services.ki_service import ki_service
from app.services.nachtrag_extractor_service import NachtragExtractorService
from app.services.ocr_service import OcrService
from app.services.pdf_report_service import PdfReportService
from app.services.rechnung_extractor_service import RechnungExtractorService
from app.services.rule_service import RuleService
from app.services.settings_service import settings_service
import bcrypt
import os

class GroqKeyInput(BaseModel):
    """Eingabe für einen Groq-API-Key."""

    api_key: str


class ChatAskInput(BaseModel):
    """Eingabe für eine Chat-Frage."""

    question: str
    document_id: str | None = None


class WatchFolderInput(BaseModel):
    path: str


class ProjectCreateInput(BaseModel):
    name: str
    description: str | None = None


class ProjectUpdateInput(BaseModel):
    name: str | None = None
    description: str | None = None


class AuthTokenInput(BaseModel):
    email: str
    password: str


app = FastAPI(title=settings.app_name, version="0.1.0")

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend" / "standalone"
NEXT_STATIC_DIR = FRONTEND_DIR / ".next" / "static"
if NEXT_STATIC_DIR.exists():
    app.mount("/_next/static", StaticFiles(directory=str(NEXT_STATIC_DIR)), name="next-static")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:3000",
        "http://localhost:3000",
        "http://127.0.0.1:3001",
        "http://localhost:3001",
        *[origin.strip() for origin in os.getenv("CORS_ORIGINS", "").split(",") if origin.strip()],
    ],
    allow_origin_regex=r"https://.*\.railway\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_initialize_database() -> None:
    """Initialisiert die Datenbank und legt den initialen Admin-Benutzer an."""
    init_db()

    admin_email = "admin@vob-check.de"
    with get_session() as session:
        admin = session.exec(select(User).where(User.email == admin_email)).first()
        if admin is None:
            password_hash = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode("utf-8")
            admin = User(
                id=admin_email,
                email=admin_email,
                password_hash=password_hash,
                role="admin",
            )
            session.add(admin)
            session.commit()
            print("[INIT] Admin-User angelegt: admin@vob-check.de")

        default_project = session.get(Project, "default")
        if default_project is None:
            default_project = Project(
                id="default",
                name="Standardprojekt",
                description="Standardprojekt für alle Dokumente",
                user_id="default",
            )
            session.add(default_project)
            session.commit()
            print("[INIT] Standardprojekt angelegt: default")


# =====================================================================
# Trial-Lizenz-Middleware
# =====================================================================
@app.middleware("http")
async def check_license_middleware(request: Request, call_next):
    """Blockiert alle API-Calls, wenn die Trial-Version abgelaufen ist."""
    if not request.url.path.startswith("/api/v1"):
        return await call_next(request)

    if request.url.path in ("/api/v1/license", "/health", "/docs", "/openapi.json"):
        return await call_next(request)

    if is_trial_expired():
        return JSONResponse(
            status_code=403,
            content={
                "detail": "Die Testversion ist abgelaufen. Bitte kontaktieren Sie den Entwickler fuer die Vollversion.",
                "license": get_license_status(),
            },
        )

    return await call_next(request)


@app.get("/api/v1/license")
def license_info() -> dict:
    """Liefert den aktuellen Lizenzstatus."""
    return get_license_status()

document_service = DocumentService()
excel_import_service = ExcelImportService()
ocr_service = OcrService()
classifier_service = ClassifierService()
lv_extractor_service = LvExtractorService()
rechnung_extractor_service = RechnungExtractorService()
aufmass_extractor_service = AufmassExtractorService()
nachtrag_extractor_service = NachtragExtractorService()
comparison_service = ComparisonService()
rule_service = RuleService()
invoice_summary_service = InvoiceSummaryService()
pdf_report_service = PdfReportService()


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


# Upload eines PDF-Dokuments für das Standardprojekt.
@app.post("/api/v1/documents/upload", response_model=Document)
async def upload_document(
    file: UploadFile = File(...),
    project_id: str = Form("default"),
    user_id: str = Depends(get_current_user_id),
) -> Document:
    document = await document_service.save(file, project_id=project_id, user_id=user_id)
    print(f"[UPLOAD] Rufe Agent für {document.id} auf (project_id={project_id})")
    agent_watcher_service.on_document_uploaded(document.id, project_id=project_id)
    return document


def _normalize_datetime(value):
    """Normalisiert Datetime-Werte auf UTC, damit gespeicherte naive und aware Werte vergleichbar sind."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _get_latest_task_by_document(session, user_id: str = "default"):
    """Gibt für jedes Dokument den neuesten Task-Status zurück."""
    all_tasks = session.exec(
        select(AgentTask).where(
            AgentTask.document_id.is_not(None),
            AgentTask.user_id == user_id,
        )
    ).all()

    latest_by_document: dict[str, AgentTask] = {}
    for task in all_tasks:
        current = latest_by_document.get(task.document_id)
        if current is None:
            latest_by_document[task.document_id] = task
            continue

        task_updated = _normalize_datetime(task.updated_at)
        current_updated = _normalize_datetime(current.updated_at)

        if task_updated > current_updated:
            latest_by_document[task.document_id] = task
            continue

        if (
            task_updated == current_updated
            and _normalize_datetime(task.created_at) > _normalize_datetime(current.created_at)
        ):
            latest_by_document[task.document_id] = task

    return latest_by_document


def purge_stale_error_tasks(session, max_age_days: int = 7, user_id: str = "default") -> int:
    """Entfernt veraltete Fehler-Tasks, auch wenn ein späterer Task für dasselbe Dokument bereits erfolgreich war."""
    cutoff = datetime.now(UTC) - timedelta(days=max_age_days)
    tasks = session.exec(
        select(AgentTask).where(
            AgentTask.document_id.is_not(None),
            AgentTask.user_id == user_id,
        )
    ).all()

    latest_by_document = _get_latest_task_by_document(session, user_id)
    stale_ids: set[str] = set()

    for task in tasks:
        task_updated = _normalize_datetime(task.updated_at)
        if task.status == "error" and task_updated < cutoff:
            stale_ids.add(task.id)

        if (
            task.status == "error"
            and task.document_id is not None
            and latest_by_document.get(task.document_id) is not None
            and latest_by_document[task.document_id].status != "error"
            and latest_by_document[task.document_id].id != task.id
        ):
            stale_ids.add(task.id)

    for task_id in stale_ids:
        task = session.get(AgentTask, task_id)
        if task is not None:
            session.delete(task)

    if stale_ids:
        session.commit()

    return len(stale_ids)


def get_agent_status_counts(session, user_id: str = "default"):
    """Ermittelt den aktuellen Status je Dokument anhand des neuesten Tasks."""
    latest_by_document = _get_latest_task_by_document(session, user_id)

    counts = {"pending": 0, "running": 0, "done": 0, "error": 0}
    for task in latest_by_document.values():
        if task.status in counts:
            counts[task.status] += 1

    return counts


@app.get("/api/v1/agent/status")
def agent_status(user_id: str = Depends(get_current_user_id)) -> dict:
    """Liefert den aktuellen Agenten-Status pro Dokument."""
    with get_session() as session:
        purge_stale_error_tasks(session, max_age_days=7, user_id=user_id)
        return get_agent_status_counts(session, user_id=user_id)


@app.post("/api/v1/agent/run")
def agent_run() -> dict:
    """Startet den Agenten-Loop manuell."""
    results = agent_orchestrator_service.run_agent_loop(max_iterations=10)
    return {"results": results}


@app.get("/api/v1/agent/tasks")
def agent_tasks(project_id: str | None = None, user_id: str = Depends(get_current_user_id)) -> list[dict]:
    """Liefert alle Agenten-Tasks."""
    with get_session() as session:
        query = select(AgentTask).where(AgentTask.user_id == user_id)
        if project_id is not None:
            query = query.where(AgentTask.project_id == project_id)
        tasks = session.exec(query.order_by(AgentTask.created_at.desc()).limit(50)).all()
    return [
        {"id": t.id, "document_id": t.document_id, "task_type": t.task_type,
         "status": t.status, "created_at": t.created_at.isoformat()}
        for t in tasks
    ]


@app.post("/api/v1/agent/watch-folder")
def start_watch_folder(payload: WatchFolderInput) -> dict:
    """Startet die Überwachung eines Ordners auf neue PDFs."""
    try:
        folder_watcher_service.start(payload.path)
        return {"ok": True, "message": f"Überwache: {payload.path}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Watcher-Start fehlgeschlagen: {e}")


@app.post("/api/v1/agent/unwatch-folder")
def stop_watch_folder() -> dict:
    """Stoppt die Ordner-Überwachung."""
    try:
        folder_watcher_service.stop()
        return {"ok": True, "message": "Watcher gestoppt."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Watcher-Stopp fehlgeschlagen: {e}")


@app.get("/api/v1/projects", response_model=list[Project])
def list_projects(user_id: str = Depends(get_current_user_id)) -> list[Project]:
    """Liefert alle Projekte."""
    with get_session() as session:
        projects = session.exec(select(Project).where(Project.user_id == user_id).order_by(Project.created_at)).all()
        return list(projects)


@app.post("/api/v1/projects", response_model=Project)
def create_project(payload: ProjectCreateInput, user_id: str = Depends(get_current_user_id)) -> Project:
    """Erstellt ein neues Projekt."""
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Projektname darf nicht leer sein.")
    project = Project(name=name, description=payload.description, user_id=user_id)
    with get_session() as session:
        session.add(project)
        session.commit()
        session.refresh(project)
        return project


@app.put("/api/v1/projects/{project_id}", response_model=Project)
def update_project(project_id: str, payload: ProjectUpdateInput, user_id: str = Depends(get_current_user_id)) -> Project:
    """Aktualisiert ein Projekt."""
    with get_session() as session:
        project = session.get(Project, project_id)
        if project is None or project.user_id != user_id:
            raise HTTPException(status_code=404, detail="Projekt nicht gefunden.")
        if payload.name is not None:
            project.name = payload.name.strip()
        if payload.description is not None:
            project.description = payload.description
        session.add(project)
        session.commit()
        session.refresh(project)
        return project


@app.delete("/api/v1/projects/{project_id}", status_code=204)
def delete_project(project_id: str, user_id: str = Depends(get_current_user_id)) -> Response:
    """Löscht ein Projekt (nur wenn keine Dokumente)."""
    if project_id == "default":
        raise HTTPException(status_code=400, detail="Default-Projekt kann nicht gelöscht werden.")
    with get_session() as session:
        project = session.get(Project, project_id)
        if project is None or project.user_id != user_id:
            raise HTTPException(status_code=404, detail="Projekt nicht gefunden.")
        documents = session.exec(select(Document).where(
            Document.project_id == project_id,
            Document.user_id == user_id,
        )).all()
        if documents:
            raise HTTPException(
                status_code=400,
                detail=f"Projekt hat noch {len(documents)} Dokumente. Erst löschen.",
            )
        session.delete(project)
        session.commit()
    return Response(status_code=204)


@app.post("/api/v1/documents/upload-excel", response_model=Document)
async def upload_excel_document(file: UploadFile = File(...), user_id: str = Depends(get_current_user_id)) -> Document:
    """Lädt eine Excel-Datei hoch und legt LV-Positionen direkt an."""
    document, count = await excel_import_service.import_lv(file, project_id="default", user_id=user_id)
    return document


# Liste aller Dokumente.
@app.get("/api/v1/documents", response_model=list[Document])
def list_documents(project_id: str | None = None, user_id: str = Depends(get_current_user_id)) -> list[Document]:
    with get_session() as session:
        query = select(Document).where(Document.user_id == user_id)
        if project_id is not None:
            query = query.where(Document.project_id == project_id)
        documents = session.exec(query.order_by(Document.uploaded_at.desc())).all()
        return list(documents)


@app.get("/api/v1/documents/grouped-by-type")
def list_documents_grouped_by_type(user_id: str = Depends(get_current_user_id)) -> dict:
    """Liefert alle Dokumente gruppiert nach Typ (lv, rechnung, aufmass, nachtrag).

    Fuer jede Gruppe: Liste von {id, filename, status, uploaded_at}.
    Dokumente ohne Klassifikation werden unter 'unknown' gelistet.
    """
    with get_session() as session:
        documents = session.exec(select(Document).where(Document.user_id == user_id)).all()
        types = session.exec(select(DocumentType)).all()

    type_by_doc = {t.document_id: t.type for t in types}

    result: dict[str, list[dict]] = {
        "lv": [],
        "rechnung": [],
        "aufmass": [],
        "nachtrag": [],
        "unknown": [],
    }

    for doc in documents:
        doc_type = type_by_doc.get(doc.id, "unknown")
        if doc_type not in result:
            doc_type = "unknown"
        result[doc_type].append({
            "id": doc.id,
            "filename": doc.filename,
            "status": doc.status,
            "uploaded_at": doc.uploaded_at.isoformat() if doc.uploaded_at else None,
        })

    for key in result:
        result[key].sort(key=lambda d: d["uploaded_at"] or "", reverse=True)

    return result


@app.delete("/api/v1/documents/{document_id}", status_code=204)
def delete_document(document_id: str, user_id: str = Depends(get_current_user_id)) -> Response:
    with get_session() as session:
        document = session.get(Document, document_id)
        if document is None:
            raise HTTPException(status_code=404, detail="Dokument nicht gefunden.")

        related_models = [
            (DocumentPage, "document_id"),
            (DocumentType, "document_id"),
            (LVPosition, "document_id"),
            (RechnungPosition, "document_id"),
            (AufmassPosition, "document_id"),
            (NachtragPosition, "document_id"),
            (ComparisonResult, "lv_document_id"),
            (InvoiceSummary, "document_id"),
            (RuleViolation, "lv_document_id"),
        ]

        for model, field_name in related_models:
            rows = session.exec(select(model).where(getattr(model, field_name) == document_id)).all()
            for row in rows:
                session.delete(row)

        session.delete(document)
        session.commit()

    storage_file = Path(__file__).resolve().parents[2] / "storage" / document.file_path
    if storage_file.exists():
        storage_file.unlink(missing_ok=True)

    return Response(status_code=204)


@app.put("/api/v1/documents/{document_id}/project")
def move_document_to_project(document_id: str, project_id: str = Form(...), user_id: str = Depends(get_current_user_id)) -> Document:
    """Verschiebt ein Dokument in ein anderes Projekt."""
    with get_session() as session:
        document = session.get(Document, document_id)
        if document is None:
            raise HTTPException(status_code=404, detail="Dokument nicht gefunden.")

        project = session.get(Project, project_id)
        if project is None or project.user_id != user_id:
            raise HTTPException(status_code=404, detail="Projekt nicht gefunden.")

        # Prüfen, ob der Benutzer der Eigentümer des Projekts und des Dokuments ist
        if document.user_id != user_id or project.user_id != user_id:
            raise HTTPException(status_code=403, detail="Keine Berechtigung zum Verschieben dieses Dokuments.")

        document.project_id = project_id
        session.add(document)
        session.commit()
        session.refresh(document)
        return document


@app.post("/api/v1/documents/{document_id}/ocr", response_model=list[DocumentPage])
def extract_document_pages(document_id: str) -> list[DocumentPage]:
    return ocr_service.extract(document_id)


@app.get("/api/v1/documents/{document_id}/pages", response_model=list[DocumentPage])
def list_document_pages(document_id: str) -> list[DocumentPage]:
    return ocr_service.list_pages(document_id)


@app.get("/api/v1/documents/{lv_document_id}/report")
def get_pdf_report(lv_document_id: str) -> Response:
    """Generiert einen PDF-Prüfbericht für ein LV-Dokument."""
    try:
        pdf_bytes = pdf_report_service.generate_report(lv_document_id)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=pruefbericht_{lv_document_id[:8]}.pdf"
            },
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF-Generierung fehlgeschlagen: {e}")


@app.post("/api/v1/documents/{document_id}/classify", response_model=DocumentType)
def classify_document(document_id: str) -> DocumentType:
    """Klassifiziert ein Dokument. Fuer Excel-Dateien wird der bereits
    gesetzte Typ (aus dem Dateinamen) beibehalten."""
    # Pruefen, ob ein DocumentType schon existiert
    existing = classifier_service.get_type(document_id)
    if existing is not None and "Excel-Import" in (existing.reason or ""):
        # Excel-Import hat den Typ schon gesetzt -> beibehalten
        return existing
    return classifier_service.classify(document_id)


def _mark_document_processed(document_id: str) -> None:
    """Setzt den Status eines Dokuments auf 'processed'."""
    with get_session() as session:
        document = session.get(Document, document_id)
        if document is not None:
            document.status = "processed"
            session.add(document)
            session.commit()


@app.post("/api/v1/documents/{document_id}/extract", response_model=list[LVPosition])
def extract_document_positions(document_id: str) -> list[LVPosition]:
    result = lv_extractor_service.extract(document_id)
    _mark_document_processed(document_id)
    return result


@app.post("/api/v1/documents/{document_id}/extract-ki", response_model=list[LVPosition])
def extract_document_positions_ki(document_id: str) -> list[LVPosition]:
    """Extrahiert LV-Positionen mit KI (Groq).

    Nur verfuegbar, wenn GROQ_API_KEY gesetzt ist.
    """
    result = ki_lv_extractor_service.extract(document_id)
    _mark_document_processed(document_id)
    return result


@app.get("/api/v1/ki/status")
def ki_status() -> dict:
    """Liefert den Status der KI-Integration."""
    from app.core.config import settings
    from app.services.ki_service import ki_service

    return {
        "available": ki_service.is_available,
        "model": settings.groq_model,
        "base_url": settings.groq_base_url,
    }


@app.get("/api/v1/settings/groq")
def get_groq_settings() -> dict:
    """Liefert den aktuellen Groq-Status (ohne den Key selbst!)."""
    from app.core.config import settings as app_settings

    key = settings_service.get_groq_api_key()
    return {
        "configured": bool(key) or bool(app_settings.groq_api_key),
        "source": "user" if key else ("fallback" if app_settings.groq_api_key else "none"),
        "model": app_settings.groq_model,
    }


@app.post("/api/v1/settings/groq")
def set_groq_key(payload: GroqKeyInput) -> dict:
    """Speichert den Groq-API-Key in der Datenbank."""
    key = payload.api_key.strip()
    if not key:
        raise HTTPException(status_code=400, detail="API-Key darf nicht leer sein.")
    if not key.startswith("gsk_"):
        raise HTTPException(
            status_code=400,
            detail="Ungueltiger API-Key. Groq-Keys beginnen mit 'gsk_'.",
        )
    settings_service.set_groq_api_key(key)
    ki_service.reset_client()
    return {"ok": True, "message": "API-Key gespeichert."}


@app.delete("/api/v1/settings/groq")
def delete_groq_key() -> dict:
    """Loescht den gespeicherten Groq-API-Key."""
    settings_service.delete_groq_api_key()
    ki_service.reset_client()
    return {"ok": True, "message": "API-Key geloescht."}


@app.post("/api/v1/chat/ask", response_model=ChatMessage)
def chat_ask(payload: ChatAskInput) -> ChatMessage:
    """Sendet eine Frage an den KI-Chatbot.

    Optional mit document_id für dokumentbezogene Fragen.
    """
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Frage darf nicht leer sein.")
    if len(question) > 2000:
        raise HTTPException(status_code=400, detail="Frage zu lang (max. 2000 Zeichen).")
    if not ki_service.is_available:
        raise HTTPException(
            status_code=503,
            detail="KI nicht verfuegbar. GROQ_API_KEY nicht gesetzt.",
        )
    return chat_service.ask(question=question, document_id=payload.document_id)


@app.get("/api/v1/chat/history", response_model=list[ChatMessage])
def chat_history(document_id: str | None = None, limit: int = 50) -> list[ChatMessage]:
    """Liefert den Chat-Verlauf (chronologisch)."""
    return chat_service.get_history(document_id=document_id, limit=limit)


@app.delete("/api/v1/chat/history", status_code=204)
def chat_clear(document_id: str | None = None) -> Response:
    """Löscht den Chat-Verlauf (optional für ein Dokument)."""
    chat_service.clear_history(document_id=document_id)
    return Response(status_code=204)


@app.post("/api/v1/settings/groq/test")
def test_groq_key() -> dict:
    """Testet die Verbindung zu Groq mit einem Mini-Aufruf."""
    if not ki_service.is_available:
        raise HTTPException(
            status_code=400,
            detail="Kein API-Key konfiguriert.",
        )
    try:
        ki_service._chat(
            system="Du bist ein Test-Assistent.",
            user="Antworte nur mit dem Wort OK.",
            max_tokens=10,
        )
        return {"ok": True, "message": "Verbindung erfolgreich."}
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Verbindung fehlgeschlagen: {exc}",
        )


@app.get("/api/v1/documents/{document_id}/positions", response_model=list[LVPosition])
def list_document_positions(document_id: str) -> list[LVPosition]:
    return lv_extractor_service.list_positions(document_id)


class LVPositionUpdate(BaseModel):
    oz: str | None = None
    description: str | None = None
    unit: str | None = None
    quantity: float | None = None
    unit_price: float | None = None
    total_price: float | None = None


@app.patch("/api/v1/positions/{position_id}", response_model=LVPosition)
def update_position(position_id: str, update: LVPositionUpdate) -> LVPosition:
    """Aktualisiert eine LV-Position (für Korrektur-UI)."""
    with get_session() as session:
        position = session.get(LVPosition, position_id)
        if position is None:
            raise HTTPException(status_code=404, detail="Position nicht gefunden.")

        data = update.model_dump(exclude_unset=True)
        for key, value in data.items():
            setattr(position, key, value)

        session.add(position)
        session.commit()
        session.refresh(position)
        return position


@app.post("/api/v1/documents/{document_id}/extract-rechnung", response_model=list[RechnungPosition])
def extract_rechnung_positions(document_id: str) -> list[RechnungPosition]:
    result = rechnung_extractor_service.extract(document_id)
    _mark_document_processed(document_id)
    return result


@app.post("/api/v1/documents/{document_id}/extract-rechnung-ki", response_model=list[RechnungPosition])
def extract_rechnung_positions_ki(document_id: str) -> list[RechnungPosition]:
    """Extrahiert Rechnungspositionen mit KI (Groq)."""
    result = ki_rechnung_extractor_service.extract(document_id)
    _mark_document_processed(document_id)
    return result


@app.get("/api/v1/documents/{document_id}/rechnung-positions", response_model=list[RechnungPosition])
def list_rechnung_positions(document_id: str) -> list[RechnungPosition]:
    return rechnung_extractor_service.list_positions(document_id)


@app.post("/api/v1/documents/{document_id}/extract-aufmass", response_model=list[AufmassPosition])
def extract_aufmass_positions(document_id: str) -> list[AufmassPosition]:
    result = aufmass_extractor_service.extract(document_id)
    _mark_document_processed(document_id)
    return result


@app.post("/api/v1/documents/{document_id}/extract-aufmass-ki", response_model=list[AufmassPosition])
def extract_aufmass_positions_ki(document_id: str) -> list[AufmassPosition]:
    """Extrahiert Aufmasspositionen mit KI (Groq)."""
    result = ki_aufmass_extractor_service.extract(document_id)
    _mark_document_processed(document_id)
    return result


@app.get("/api/v1/documents/{document_id}/aufmass-positions", response_model=list[AufmassPosition])
def list_aufmass_positions(document_id: str) -> list[AufmassPosition]:
    return aufmass_extractor_service.list_positions(document_id)


@app.post("/api/v1/documents/{document_id}/extract-nachtrag", response_model=list[NachtragPosition])
def extract_nachtrag_positions(document_id: str) -> list[NachtragPosition]:
    result = nachtrag_extractor_service.extract(document_id)
    _mark_document_processed(document_id)
    return result


@app.get("/api/v1/documents/{document_id}/nachtrag-positions", response_model=list[NachtragPosition])
def list_nachtrag_positions(document_id: str) -> list[NachtragPosition]:
    return nachtrag_extractor_service.list_positions(document_id)


@app.post("/api/v1/documents/{lv_document_id}/compare", response_model=list[ComparisonResult])
def compare_document(
    lv_document_id: str,
    rechnung_document_id: str | None = None,
    aufmass_document_id: str | None = None,
) -> list[ComparisonResult]:
    return comparison_service.compare(
        lv_document_id=lv_document_id,
        rechnung_document_id=rechnung_document_id,
        aufmass_document_id=aufmass_document_id,
    )


@app.get("/api/v1/documents/{lv_document_id}/comparisons", response_model=list[ComparisonResult])
def list_document_comparisons(
    lv_document_id: str,
    project_id: str | None = None,
    user_id: str = Depends(get_current_user_id),
) -> list[ComparisonResult]:
    with get_session() as session:
        query = select(ComparisonResult).where(
            ComparisonResult.lv_document_id == lv_document_id,
            ComparisonResult.user_id == user_id,
        )
        if project_id is not None:
            query = query.where(ComparisonResult.project_id == project_id)
        return list(session.exec(query).all())


@app.post("/api/v1/documents/{lv_document_id}/check-rules", response_model=list[RuleViolation])
def check_document_rules(
    lv_document_id: str,
    project_id: str | None = None,
) -> list[RuleViolation]:
    with get_session() as session:
        lv_document = session.get(Document, lv_document_id)
        if lv_document is not None:
            project_id = lv_document.project_id
        elif project_id is None:
            project_id = "default"

    return rule_service.check_all(lv_document_id, project_id)


@app.get("/api/v1/documents/{lv_document_id}/violations", response_model=list[RuleViolation])
def list_document_violations(lv_document_id: str) -> list[RuleViolation]:
    return rule_service.list_violations(lv_document_id)


@app.post("/api/v1/documents/{document_id}/extract-summary", response_model=InvoiceSummary)
def extract_invoice_summary(document_id: str) -> InvoiceSummary:
    return invoice_summary_service.extract(document_id)


@app.get("/api/v1/documents/{document_id}/summary", response_model=InvoiceSummary | None)
def get_invoice_summary(document_id: str) -> InvoiceSummary | None:
    return invoice_summary_service.get_summary(document_id)


@app.post("/api/v1/auth/token")
def create_auth_token(payload: AuthTokenInput) -> dict:
    email = payload.email.strip().lower()
    with get_session() as session:
        user = session.exec(select(User).where(User.email == email)).first()

    if user is None:
        raise HTTPException(status_code=401, detail="Ungültige Zugangsdaten")

    try:
        password_valid = bcrypt.checkpw(
            payload.password.encode("utf-8"),
            user.password_hash.encode("utf-8"),
        )
    except (ValueError, UnicodeEncodeError):
        password_valid = False

    if not password_valid:
        raise HTTPException(status_code=401, detail="Ungültige Zugangsdaten")

    return {
        "access_token": encode_user_token(user.id),
        "token_type": "bearer",
        "user_id": user.id,
        "role": user.role,
    }


@app.get("/api/v1/auth/me")
def auth_me(user_id: str = Depends(get_current_user_id)) -> dict:
    return {"user_id": user_id}


@app.api_route("/{full_path:path}", methods=["GET", "HEAD"])
async def serve_frontend(request: Request, full_path: str) -> Response:
    """Leitet nur Nicht-API-Pfade an den lokalen Next.js-Server."""
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API-Route nicht gefunden")

    target_url = f"http://127.0.0.1:3000/{full_path}"
    if request.url.query:
        target_url += f"?{request.url.query}"

    async with httpx.AsyncClient(follow_redirects=False) as client:
        upstream = await client.request(request.method, target_url)

    response_headers = {
        key: value
        for key, value in upstream.headers.items()
        if key.lower() not in {"content-length", "transfer-encoding", "connection"}
    }
    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        headers=response_headers,
        media_type=upstream.headers.get("content-type"),
    )
