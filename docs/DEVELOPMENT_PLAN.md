# DEVELOPMENT_PLAN.md – Bauprüf-Tool

## Phase 0 – Projektgrundlage (aktuell)
- Ziel: Lauffähiges Grundgerüst
- Aufgaben: Next.js + FastAPI + SQLite, Health-Endpoint, Startseite
- DoD: uvicorn startet, /health liefert ok, npm run dev startet,
       Startseite zeigt Titel + Banner, keine Fake-Daten

## Phase 1 – PDF-Upload
- Ziel: PDFs hochladen und speichern
- Aufgaben: Upload-Endpoint, Storage, DB-Eintrag

## Phase 2 – OCR
- Ziel: Text aus Scans extrahieren
- Aufgaben: Tesseract-Integration, OCR-Status

## Phase 3 – Dokumentextraktion
- Ziel: Struktur aus Text
- Aufgaben: Parser, Klassifizierer, Extraktor

## Phase 4 – LV
- Ziel: LV-Positionen verwalten

## Phase 5 – Rechnung
- Ziel: Rechnungspositionen verwalten

## Phase 6 – Aufmaß
- Ziel: Aufmaßdaten verwalten

## Phase 7 – Rule Engine
- Ziel: Deterministische Prüfregeln (mind. 20)

## Phase 8 – RAG + LLM
- Ziel: Vertragsstellen finden, Begründungen formulieren

## Phase 9 – UI
- Ziel: Dashboard, Prüfergebnisse, Viewer

## Phase 10 – Tests
- Ziel: Coverage > 80 %, E2E-Tests

## Regel
Jede Phase endet mit Definition of Done.
Keine Phase wird ohne Freigabe gestartet. 
