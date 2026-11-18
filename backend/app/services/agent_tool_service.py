"""Tool-Service für die Ausführung von Agenten-Tasks auf Dokumenten."""


class AgentToolService:
    """Ausführung einzelner Agenten-Tools für OCR, Klassifikation, Extraktion und Vergleich."""

    def run_ocr(self, document_id: str) -> dict:
        """Führt die OCR auf einem Dokument aus."""
        from app.services.ocr_service import OcrService

        try:
            pages = OcrService().extract(document_id)
            print(f"[AGENT-TOOL] OCR abgeschlossen für {document_id}: {len(pages)} Seiten")
            return {"status": "ok", "pages": len(pages)}
        except Exception as e:
            print(f"[AGENT-TOOL] OCR FEHLER: {e}")
            return {"status": "error", "message": str(e)}

    def run_classify(self, document_id: str) -> dict:
        """Klassifiziert ein Dokument anhand des Dokumenttyps."""
        from app.services.classifier_service import ClassifierService

        try:
            doc_type = ClassifierService().classify(document_id)
            detected_type = doc_type.type if doc_type else "unbekannt"

            from app.db import get_session
            from app.models.document import Document
            from app.models.document_page import DocumentPage
            from sqlmodel import select

            with get_session() as session:
                document = session.get(Document, document_id)
                pages = session.exec(
                    select(DocumentPage).where(DocumentPage.document_id == document_id)
                ).all()

            if detected_type == "unbekannt" or document is None or not pages:
                print("Typ nicht erkannt, nehme lv als Fallback")
                detected_type = "lv"

            if detected_type == "unbekannt":
                filename = (document.filename if document else "").lower()
                if "lv" in filename or "leistungsverzeichnis" in filename:
                    detected_type = "lv"
                elif "rechnung" in filename:
                    detected_type = "rechnung"
                elif "aufmass" in filename:
                    detected_type = "aufmass"
                else:
                    detected_type = "lv"

            print(f"[AGENT] Typ erkannt: {detected_type}")

            # Projekt-Gedächtnis aktualisieren
            try:
                from app.services.memory_service import memory_service
                memory_service.link_documents(document_id, detected_type)
                print(f"[AGENT-TOOL] Memory aktualisiert für {document_id}")
            except Exception as e:
                print(f"[AGENT-TOOL] Memory-Update fehlgeschlagen: {e}")

            return {"status": "ok", "type": detected_type}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def run_extract(self, document_id: str) -> dict:
        """Prüft den Dokumenttyp und ruft den passenden KI-Extractor auf."""
        from sqlmodel import select

        from app.db import get_session
        from app.models.document_type import DocumentType
        from app.services.classifier_service import ClassifierService
        from app.services.ki_aufmass_extractor_service import ki_aufmass_extractor_service
        from app.services.ki_lv_extractor_service import ki_lv_extractor_service
        from app.services.ki_rechnung_extractor_service import ki_rechnung_extractor_service

        # Typ laden (falls nicht vorhanden, klassifizieren)
        with get_session() as session:
            doc_type = session.exec(
                select(DocumentType).where(DocumentType.document_id == document_id)
            ).first()

        if not doc_type:
            print(f"[AGENT-TOOL] Kein Typ gefunden, klassifiziere {document_id}...")
            try:
                doc_type = ClassifierService().classify(document_id)
            except Exception as e:
                return {"status": "error", "message": f"Klassifikation fehlgeschlagen: {e}"}

        try:
            if doc_type.type == "lv":
                positions = ki_lv_extractor_service.extract(document_id)
            elif doc_type.type == "rechnung":
                positions = ki_rechnung_extractor_service.extract(document_id)
            elif doc_type.type == "aufmass":
                positions = ki_aufmass_extractor_service.extract(document_id)
            else:
                return {
                    "status": "skipped",
                    "message": f"Kein Extraktor für Typ {doc_type.type}",
                }
            print(f"[AGENT-TOOL] Extraktion: {len(positions)} Positionen")

            # Dokument als "processed" markieren
            try:
                from app.models.document import Document
                with get_session() as session:
                    doc = session.get(Document, document_id)
                    if doc is not None:
                        doc.status = "processed"
                        session.add(doc)
                        session.commit()
                print(f"[AGENT-TOOL] Dokument {document_id} auf 'processed' gesetzt")
            except Exception as e:
                print(f"[AGENT-TOOL] Konnte Status nicht setzen: {e}")

            return {"status": "ok", "positions": len(positions)}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def run_compare(self, document_id: str) -> dict:
        """Vergleicht das LV mit den zugehörigen Rechnungen und Aufmaßen."""
        from sqlmodel import select

        from app.db import get_session
        from app.models.document_type import DocumentType
        from app.services.comparison_service import ComparisonService
        from app.services.memory_service import memory_service

        # Suche das richtige LV für dieses Dokument
        lv_id = document_id
        with get_session() as session:
            doc_type = session.exec(
                select(DocumentType).where(DocumentType.document_id == document_id)
            ).first()
            if doc_type and doc_type.type == "rechnung":
                lv_id = memory_service.get_lv_for_rechnung(document_id) or document_id
            elif doc_type and doc_type.type == "aufmass":
                lv_id = memory_service.get_lv_for_aufmass(document_id) or document_id

        # Nutze das Projekt-Gedächtnis
        related = memory_service.get_related_documents(lv_id)
        rechnung_ids = related.get("rechnung", [])
        aufmass_ids = related.get("aufmass", [])

        # Fallback: Wenn das Gedächtnis leer ist, nimm alle
        if not rechnung_ids and not aufmass_ids:
            with get_session() as session:
                types = session.exec(select(DocumentType)).all()
                rechnung_ids = [t.document_id for t in types if t.type == "rechnung"]
                aufmass_ids = [t.document_id for t in types if t.type == "aufmass"]

        try:
            results = ComparisonService().compare(
                lv_document_id=lv_id,
                rechnung_document_id=rechnung_ids[0] if rechnung_ids else None,
                aufmass_document_id=aufmass_ids[0] if aufmass_ids else None,
            )
            errors = len([r for r in results if r.status == "rot"])
            print(f"[AGENT-TOOL] Vergleich: {len(results)} Positionen, {errors} Fehler")
            return {"status": "ok", "comparisons": len(results), "errors": errors}
        except Exception as e:
            return {"status": "error", "message": str(e)}


# Singleton
agent_tool_service = AgentToolService()
