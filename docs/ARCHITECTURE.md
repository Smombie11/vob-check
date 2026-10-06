# ARCHITECTURE.md – Bauprüf-Tool

## Komponenten
- Frontend: Next.js 14 (App Router) + TypeScript + Tailwind + shadcn/ui
- Backend: FastAPI + Python 3.11 + SQLModel + Pydantic v2
- DB: SQLite (MVP) → PostgreSQL (später)
- OCR: Tesseract + PaddleOCR (Fallback)
- PDF: PyMuPDF (fitz) + pdfplumber
- Vector DB: ChromaDB
- LLM: austauschbar (OpenAI / Ollama) über ein Interface
- Rule Engine: Python, deterministisch
- Audit Log: SQLite-Tabelle

## Datenfluss
PDF → OCR → Klassifikation → Extraktion → Validierung
→ DB → Rule Engine → RAG → LLM → Prüfergebnis
→ Quelle → UI → Benutzerprüfung → Audit Log

## Prinzip
- Die Rule Engine entscheidet Grün/Gelb/Rot.
- Das LLM formuliert nur Begründungen.
- Jede Prüfaussage hat eine SourceReference.
- Kein Docker-Zwang. Lokal entwickelbar.

## Phasen
- Phase 0: Grundlage (aktuell)
- Phase 1: PDF-Upload
- Phase 2: OCR
- Phase 3: Extraktion
- Phase 4–6: LV / Rechnung / Aufmaß
- Phase 7: Rule Engine
- Phase 8: RAG + LLM
- Phase 9: UI
- Phase 10: Tests 
