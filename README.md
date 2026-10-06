# Bauprüf-Tool

Ein KI-gestütztes Prüfwerkzeug für Rechnungen, Aufmaße und Nachträge mit Fokus auf VOB/B, VOB/C, Bauvertrag, LV und BGB.

## Grundprinzipien

- Keine Rechtsentscheidungen im Code.
- Jede Prüfaussage benötigt eine SourceReference.
- Lokale Entwicklung ohne Docker-Zwang.
- Tests vor Code.
- Phase 0 bleibt bewusst minimal.

## Tech Stack

- Frontend: Next.js + TypeScript
- Backend: FastAPI + Python 3.11
- Datenbank: SQLite

## Phase 0

- Minimaler Backend-Health-Endpoint
- Minimaler Frontend-Start mit Titel und Banner
- Keine Fake-Daten, keine Statuszahlen, keine Dashboard-Elemente

## Definition of Done

- uvicorn app.main:app --reload startet ohne Fehler
- curl http://localhost:8000/health → {"status":"ok",...}
- npm run dev startet ohne Fehler
- Startseite zeigt Titel + Banner
- Keine Fake-Zahlen in der UI
- Alle 6 docs existieren
- .env.example existiert
- storage/ existiert

## Lokale Ausführung

### Backend

```bash
cd backend
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```
