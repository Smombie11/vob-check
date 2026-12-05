import json
from pathlib import Path

from sqlmodel import select

from app.db import get_session
from app.models.comparison_result import ComparisonResult
from app.models.document import Document
from app.models.document_page import DocumentPage
from app.models.document_type import DocumentType
from app.models.invoice_summary import InvoiceSummary
from app.models.rule_violation import RuleViolation

RULES_PATH = Path(__file__).resolve().parent.parent / "rules" / "vob_rules.json"


class RuleService:
    """Prüft Dokumente und Vergleichsergebnisse gegen VOB/B-Regeln."""

    def _load_rules(self) -> list[dict]:
        with open(RULES_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("rules", [])

    def _find_rule(self, rule_id: str) -> dict | None:
        for rule in self._load_rules():
            if rule.get("id") == rule_id:
                return rule
        return None

    def _save_violations(self, rule_id: str, lv_document_id: str, project_id: str, violations: list[RuleViolation]) -> list[RuleViolation]:
        """Speichert die Violations und loescht alte."""
        with get_session() as session:
            existing = session.exec(
                select(RuleViolation)
                .where(RuleViolation.project_id == project_id)
                .where(RuleViolation.rule_id == rule_id)
            ).all()
            for old in existing:
                session.delete(old)

            for v in violations:
                session.add(v)

            session.commit()
            for v in violations:
                session.refresh(v)
            return violations

    # ------------------------------------------------------------------
    # Regel 1: Mengenabweichung
    # ------------------------------------------------------------------
    def check_mengenabweichung(self, lv_document_id: str, project_id: str | None = None) -> list[RuleViolation]:
        rule = self._find_rule("vob_b_2_3_mengenabweichung_10pct")
        if rule is None:
            return []

        threshold_pct = float(rule["trigger"]["threshold_pct"])

        with get_session() as session:
            comparisons = session.exec(
                select(ComparisonResult)
                .where(ComparisonResult.lv_document_id == lv_document_id)
                .where(ComparisonResult.deviation_type == "menge")
            ).all()

            violations: list[RuleViolation] = []
            for comp in comparisons:
                if comp.deviation_value is None:
                    continue
                if abs(comp.deviation_value) < threshold_pct:
                    continue

                reason = (
                    f"Mengenabweichung {comp.deviation_value:+.2f} % "
                    f"überschreitet die Grenze von {threshold_pct:.1f} %. "
                    f"{rule['explanation']}"
                )

                violations.append(RuleViolation(
                    project_id=project_id or "default",
                    lv_document_id=lv_document_id,
                    rule_id=rule["id"],
                    rule_name=rule["name"],
                    paragraph=rule["paragraph"],
                    severity=rule["severity"],
                    lv_position_id=comp.lv_position_id,
                    comparison_result_id=comp.id,
                    reason=reason,
                ))

            return self._save_violations(rule["id"], lv_document_id, project_id or "default", violations)

    # ------------------------------------------------------------------
    # Regel 2: Bürgschaft
    # ------------------------------------------------------------------
    def check_buergschaft(self, project_id: str = "default") -> list[RuleViolation]:
        rule = self._find_rule("vob_b_17_1_buergschaft_fehlend")
        if rule is None:
            return []

        keywords = [k.lower() for k in rule["trigger"]["requires_keyword_in_document"]["keywords"]]
        required_doc_type = rule["trigger"]["requires_document_type"]

        with get_session() as session:
            vertrag_docs = session.exec(
                select(DocumentType).where(DocumentType.type == "vertrag")
            ).all()

            violations: list[RuleViolation] = []
            for dt in vertrag_docs:
                doc = session.get(Document, dt.document_id)
                if doc is None or doc.project_id != project_id:
                    continue

                pages = session.exec(
                    select(DocumentPage).where(DocumentPage.document_id == dt.document_id)
                ).all()
                combined_text = "\n".join(p.text.lower() for p in pages)

                found_keywords = [k for k in keywords if k in combined_text]
                if not found_keywords:
                    continue

                buergschaft_doc = session.exec(
                    select(DocumentType).where(DocumentType.type == required_doc_type)
                ).first()
                if buergschaft_doc is not None:
                    continue

                reason = (
                    f"Im Vertrag sind folgende Begriffe erwähnt: "
                    f"{', '.join(found_keywords)}. "
                    f"Es liegt jedoch kein separates Dokument vom Typ "
                    f"'{required_doc_type}' vor. "
                    f"{rule['explanation']}"
                )

                violations.append(RuleViolation(
                    project_id=project_id,
                    lv_document_id=dt.document_id,
                    rule_id=rule["id"],
                    rule_name=rule["name"],
                    paragraph=rule["paragraph"],
                    severity="gelb",
                    lv_position_id=None,
                    comparison_result_id=None,
                    reason=reason,
                ))

            return self._save_violations(rule["id"], "", project_id, violations)

    # ------------------------------------------------------------------
    # Regel 3: Nachtragsfrist
    # ------------------------------------------------------------------
    def check_nachtragsfrist(self, project_id: str = "default") -> list[RuleViolation]:
        rule = self._find_rule("vob_b_2_5_nachtragsfrist_fehlend")
        if rule is None:
            return []

        with get_session() as session:
            nachtrag_docs = session.exec(
                select(DocumentType).where(DocumentType.type == "nachtrag")
            ).all()

            violations: list[RuleViolation] = []
            for dt in nachtrag_docs:
                doc = session.get(Document, dt.document_id)
                if doc is None or doc.project_id != project_id:
                    continue

                reason = (
                    f"Nachtrags-Dokument '{doc.filename}' gefunden. "
                    f"Bitte prüfen, ob der Nachtrag vor Ausführung schriftlich "
                    f"angezeigt und durch den Auftraggeber freigegeben wurde. "
                    f"{rule['explanation']}"
                )

                violations.append(RuleViolation(
                    project_id=project_id,
                    lv_document_id=dt.document_id,
                    rule_id=rule["id"],
                    rule_name=rule["name"],
                    paragraph=rule["paragraph"],
                    severity="gelb",
                    lv_position_id=None,
                    comparison_result_id=None,
                    reason=reason,
                ))

            return self._save_violations(rule["id"], "", project_id, violations)

    # ------------------------------------------------------------------
    # Regel 4: Sicherheitseinbehalt
    # ------------------------------------------------------------------
    def check_sicherheitseinbehalt(self, project_id: str = "default") -> list[RuleViolation]:
        rule = self._find_rule("vob_b_17_6_sicherheit_max_5pct")
        if rule is None:
            return []

        max_pct = float(rule["trigger"]["max_pct"])
        field = rule["trigger"]["field"]

        with get_session() as session:
            summaries = session.exec(select(InvoiceSummary)).all()

            violations: list[RuleViolation] = []
            for s in summaries:
                doc = session.get(Document, s.document_id)
                if doc is None or doc.project_id != project_id:
                    continue

                sicherheit = getattr(s, field, None)
                if sicherheit is None or sicherheit <= max_pct:
                    continue

                reason = (
                    f"Sicherheitseinbehalt {sicherheit:.1f} % "
                    f"überschreitet die Grenze von {max_pct:.1f} %. "
                    f"{rule['explanation']}"
                )

                violations.append(RuleViolation(
                    project_id=project_id,
                    lv_document_id=s.document_id,
                    rule_id=rule["id"],
                    rule_name=rule["name"],
                    paragraph=rule["paragraph"],
                    severity=rule["severity"],
                    lv_position_id=None,
                    comparison_result_id=None,
                    reason=reason,
                ))

            return self._save_violations(rule["id"], "", project_id, violations)

    # ------------------------------------------------------------------
    # Regel 5: Zahlungsfrist 30 Tage
    # ------------------------------------------------------------------
    def check_zahlungsfrist(self, project_id: str = "default") -> list[RuleViolation]:
        rule = self._find_rule("vob_b_16_1_zahlungsfrist_30_tage")
        if rule is None:
            return []

        max_tage = float(rule["trigger"]["max_tage"])
        field = rule["trigger"]["field"]

        with get_session() as session:
            summaries = session.exec(select(InvoiceSummary)).all()
            violations: list[RuleViolation] = []

            for s in summaries:
                doc = session.get(Document, s.document_id)
                if doc is None or doc.project_id != project_id:
                    continue

                frist = getattr(s, field, None)
                if frist is None or frist <= max_tage:
                    continue

                reason = (
                    f"Zahlungsfrist {frist:.0f} Tage "
                    f"überschreitet die Grenze von {max_tage:.0f} Tagen. "
                    f"{rule['explanation']}"
                )

                violations.append(RuleViolation(
                    project_id=project_id,
                    lv_document_id=s.document_id,
                    rule_id=rule["id"],
                    rule_name=rule["name"],
                    paragraph=rule["paragraph"],
                    severity=rule["severity"],
                    lv_position_id=None,
                    comparison_result_id=None,
                    reason=reason,
                ))

            return self._save_violations(rule["id"], "", project_id, violations)

    # ------------------------------------------------------------------
    # Regel 6: Verzugszinsen
    # ------------------------------------------------------------------
    def check_verzugszinsen(self, project_id: str = "default") -> list[RuleViolation]:
        rule = self._find_rule("vob_b_16_3_verzugszinsen")
        if rule is None:
            return []

        min_tage = float(rule["trigger"]["min_tage"])
        field = rule["trigger"]["field"]

        with get_session() as session:
            summaries = session.exec(select(InvoiceSummary)).all()
            violations: list[RuleViolation] = []

            for s in summaries:
                doc = session.get(Document, s.document_id)
                if doc is None or doc.project_id != project_id:
                    continue

                verzug = getattr(s, field, None)
                if verzug is None or verzug < min_tage:
                    continue

                reason = (
                    f"Zahlungsverzug {verzug:.0f} Tage. "
                    f"{rule['explanation']}"
                )

                violations.append(RuleViolation(
                    project_id=project_id,
                    lv_document_id=s.document_id,
                    rule_id=rule["id"],
                    rule_name=rule["name"],
                    paragraph=rule["paragraph"],
                    severity=rule["severity"],
                    lv_position_id=None,
                    comparison_result_id=None,
                    reason=reason,
                ))

            return self._save_violations(rule["id"], "", project_id, violations)

    # ------------------------------------------------------------------
    # Regel 7: Bedenkenhinweis
    # ------------------------------------------------------------------
    def check_bedenkenhinweis(self, project_id: str = "default") -> list[RuleViolation]:
        rule = self._find_rule("vob_b_4_7_bedenkenhinweis")
        if rule is None:
            return []

        keywords = [k.lower() for k in rule["trigger"]["requires_keyword_in_document"]["keywords"]]

        with get_session() as session:
            vertrag_docs = session.exec(
                select(DocumentType).where(DocumentType.type == "vertrag")
            ).all()
            violations: list[RuleViolation] = []

            for dt in vertrag_docs:
                doc = session.get(Document, dt.document_id)
                if doc is None or doc.project_id != project_id:
                    continue

                pages = session.exec(
                    select(DocumentPage).where(DocumentPage.document_id == dt.document_id)
                ).all()
                combined_text = "\n".join(p.text.lower() for p in pages)

                found = [k for k in keywords if k in combined_text]
                if not found:
                    continue

                reason = (
                    f"Im Vertrag sind folgende Begriffe erwähnt: "
                    f"{', '.join(found)}. Bitte prüfen. "
                    f"{rule['explanation']}"
                )

                violations.append(RuleViolation(
                    project_id=project_id,
                    lv_document_id=dt.document_id,
                    rule_id=rule["id"],
                    rule_name=rule["name"],
                    paragraph=rule["paragraph"],
                    severity=rule["severity"],
                    lv_position_id=None,
                    comparison_result_id=None,
                    reason=reason,
                ))

            return self._save_violations(rule["id"], "", project_id, violations)

    # ------------------------------------------------------------------
    # Regel 8: Mängelhaftung
    # ------------------------------------------------------------------
    def check_maengelhaftung(self, project_id: str = "default") -> list[RuleViolation]:
        rule = self._find_rule("vob_b_13_4_maengelhaftung_4_jahre")
        if rule is None:
            return []

        keywords = [k.lower() for k in rule["trigger"]["requires_keyword_in_document"]["keywords"]]

        with get_session() as session:
            vertrag_docs = session.exec(
                select(DocumentType).where(DocumentType.type == "vertrag")
            ).all()
            violations: list[RuleViolation] = []

            for dt in vertrag_docs:
                doc = session.get(Document, dt.document_id)
                if doc is None or doc.project_id != project_id:
                    continue

                pages = session.exec(
                    select(DocumentPage).where(DocumentPage.document_id == dt.document_id)
                ).all()
                combined_text = "\n".join(p.text.lower() for p in pages)

                found = [k for k in keywords if k in combined_text]
                if not found:
                    continue

                reason = (
                    f"Im Vertrag sind folgende Begriffe erwähnt: "
                    f"{', '.join(found)}. Bitte prüfen, ob die Mängelhaftung "
                    f"von 4 Jahren abweicht. "
                    f"{rule['explanation']}"
                )

                violations.append(RuleViolation(
                    project_id=project_id,
                    lv_document_id=dt.document_id,
                    rule_id=rule["id"],
                    rule_name=rule["name"],
                    paragraph=rule["paragraph"],
                    severity=rule["severity"],
                    lv_position_id=None,
                    comparison_result_id=None,
                    reason=reason,
                ))

            return self._save_violations(rule["id"], "", project_id, violations)

    # ------------------------------------------------------------------
    # Regel 9: Stundenlohn
    # ------------------------------------------------------------------
    def check_stundenlohn(self, project_id: str = "default") -> list[RuleViolation]:
        rule = self._find_rule("vob_b_15_stundenlohn_nachweis")
        if rule is None:
            return []

        keywords = [k.lower() for k in rule["trigger"]["requires_keyword_in_document"]["keywords"]]

        with get_session() as session:
            vertrag_docs = session.exec(
                select(DocumentType).where(DocumentType.type == "vertrag")
            ).all()
            violations: list[RuleViolation] = []

            for dt in vertrag_docs:
                doc = session.get(Document, dt.document_id)
                if doc is None or doc.project_id != project_id:
                    continue

                pages = session.exec(
                    select(DocumentPage).where(DocumentPage.document_id == dt.document_id)
                ).all()
                combined_text = "\n".join(p.text.lower() for p in pages)

                found = [k for k in keywords if k in combined_text]
                if not found:
                    continue

                reason = (
                    f"Im Vertrag sind folgende Begriffe erwähnt: "
                    f"{', '.join(found)}. Bitte Stundenzettel prüfen. "
                    f"{rule['explanation']}"
                )

                violations.append(RuleViolation(
                    project_id=project_id,
                    lv_document_id=dt.document_id,
                    rule_id=rule["id"],
                    rule_name=rule["name"],
                    paragraph=rule["paragraph"],
                    severity=rule["severity"],
                    lv_position_id=None,
                    comparison_result_id=None,
                    reason=reason,
                ))

            return self._save_violations(rule["id"], "", project_id, violations)

    # ------------------------------------------------------------------
    # Regel 10: Schlussrechnung Frist
    # ------------------------------------------------------------------
    def check_schlussrechnung_frist(self, project_id: str = "default") -> list[RuleViolation]:
        rule = self._find_rule("vob_b_16_3_schlussrechnung_frist")
        if rule is None:
            return []

        max_tage = float(rule["trigger"]["max_tage"])
        field = rule["trigger"]["field"]

        with get_session() as session:
            summaries = session.exec(select(InvoiceSummary)).all()
            violations: list[RuleViolation] = []

            for s in summaries:
                doc = session.get(Document, s.document_id)
                if doc is None or doc.project_id != project_id:
                    continue

                frist = getattr(s, field, None)
                if frist is None or frist <= max_tage:
                    continue

                reason = (
                    f"Schlussrechnung nach {frist:.0f} Tagen eingereicht "
                    f"(Grenze: {max_tage:.0f} Tage). "
                    f"{rule['explanation']}"
                )

                violations.append(RuleViolation(
                    project_id=project_id,
                    lv_document_id=s.document_id,
                    rule_id=rule["id"],
                    rule_name=rule["name"],
                    paragraph=rule["paragraph"],
                    severity=rule["severity"],
                    lv_position_id=None,
                    comparison_result_id=None,
                    reason=reason,
                ))

            return self._save_violations(rule["id"], "", project_id, violations)

    # ------------------------------------------------------------------
    # Alle Regeln
    # ------------------------------------------------------------------
    def check_all(self, lv_document_id: str, project_id: str | None = None) -> list[RuleViolation]:
        with get_session() as session:
            lv_document = session.get(Document, lv_document_id)
            if lv_document is not None:
                project_id = lv_document.project_id
            elif project_id is None:
                project_id = "default"

            project_documents = session.exec(
                select(Document).where(Document.project_id == project_id)
            ).all()

        print(f"[RULES] Prüfe {len(project_documents)} Dokumente für project_id={project_id}")

        violations: list[RuleViolation] = []
        violations.extend(self.check_mengenabweichung(lv_document_id, project_id))
        violations.extend(self.check_buergschaft(project_id))
        violations.extend(self.check_nachtragsfrist(project_id))
        violations.extend(self.check_sicherheitseinbehalt(project_id))
        violations.extend(self.check_zahlungsfrist(project_id))
        violations.extend(self.check_verzugszinsen(project_id))
        violations.extend(self.check_bedenkenhinweis(project_id))
        violations.extend(self.check_maengelhaftung(project_id))
        violations.extend(self.check_stundenlohn(project_id))
        violations.extend(self.check_schlussrechnung_frist(project_id))
        return violations

    def list_violations(self, lv_document_id: str) -> list[RuleViolation]:
        with get_session() as session:
            doc = session.get(Document, lv_document_id)
            if doc is None:
                return []

            project_id = doc.project_id

            results = session.exec(
                select(RuleViolation)
                .where(RuleViolation.project_id == project_id)
                .where(RuleViolation.lv_document_id == lv_document_id)
            ).all()

            if not results:
                return []

            severity_order = {"rot": 0, "gelb": 1}

            def sort_key(v: RuleViolation) -> tuple[int, str]:
                return (severity_order.get(v.severity, 2), v.rule_name)

            return sorted(results, key=sort_key)
