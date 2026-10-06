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
        """Lädt den Regel-Katalog aus der JSON-Datei."""
        with open(RULES_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("rules", [])

    def _find_rule(self, rule_id: str) -> dict | None:
        """Findet eine Regel nach ID. Gibt None zurück, wenn nicht gefunden."""
        for rule in self._load_rules():
            if rule.get("id") == rule_id:
                return rule
        return None

    def check_mengenabweichung(self, lv_document_id: str) -> list[RuleViolation]:
        """
        Prüft Regel § 2 Abs. 3 VOB/B: Mengenabweichung > 10 %.

        Liest alle ComparisonResults für das LV-Dokument mit
        deviation_type='menge' und abs(deviation_value) >= 10.0.
        Erzeugt für jeden Treffer eine RuleViolation.
        Alte RuleViolations für diese Regel + dieses LV werden vorher gelöscht.
        """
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

                violation = RuleViolation(
                    project_id=comp.project_id,
                    lv_document_id=lv_document_id,
                    rule_id=rule["id"],
                    rule_name=rule["name"],
                    paragraph=rule["paragraph"],
                    severity=rule["severity"],
                    lv_position_id=comp.lv_position_id,
                    comparison_result_id=comp.id,
                    reason=reason,
                )
                violations.append(violation)

            existing = session.exec(
                select(RuleViolation)
                .where(RuleViolation.lv_document_id == lv_document_id)
                .where(RuleViolation.rule_id == rule["id"])
            ).all()
            for old in existing:
                session.delete(old)

            for v in violations:
                session.add(v)

            session.commit()
            for v in violations:
                session.refresh(v)

            return violations

    def check_buergschaft(self, project_id: str = "default") -> list[RuleViolation]:
        """
        Prüft Regel § 17 Abs. 1 VOB/B: Bürgschaft.

        STUB: Wir prüfen, ob ein Vertragsdokument existiert, das
        'bürgschaft' oder 'sicherheit' oder 'sicherheitsleistung' erwähnt.
        Wenn ja, erzeugen wir eine RuleViolation mit severity='gelb'
        (manuell prüfen), weil wir keine automatische Bürgschafts-Erkennung
        haben (Kunde muss Bürgschafts-Dokument liefern).

        Später (Phase 7b): Wenn DocumentType.type == 'buergschaft' existiert,
        dann grün. Sonst rot.
        """
        rule = self._find_rule("vob_b_17_1_buergschaft_fehlend")
        if rule is None:
            return []

        keywords = [k.lower() for k in rule["trigger"]["requires_keyword_in_document"]["keywords"]]
        required_doc_type = rule["trigger"]["requires_document_type"]

        with get_session() as session:
            vertrag_docs = session.exec(
                select(DocumentType)
                .where(DocumentType.type == "vertrag")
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

                violation = RuleViolation(
                    project_id=project_id,
                    lv_document_id=dt.document_id,
                    rule_id=rule["id"],
                    rule_name=rule["name"],
                    paragraph=rule["paragraph"],
                    severity="gelb",
                    lv_position_id=None,
                    comparison_result_id=None,
                    reason=reason,
                )
                violations.append(violation)

            existing = session.exec(
                select(RuleViolation)
                .where(RuleViolation.project_id == project_id)
                .where(RuleViolation.rule_id == rule["id"])
            ).all()
            for old in existing:
                session.delete(old)

            for v in violations:
                session.add(v)

            session.commit()
            for v in violations:
                session.refresh(v)

            return violations

    def check_nachtragsfrist(self, project_id: str = "default") -> list[RuleViolation]:
        """
        Prüft Regel § 2 Abs. 5 VOB/B: Nachtragsfrist.

        STUB: Wir prüfen, ob ein Dokument als 'nachtrag' klassifiziert ist.
        Wenn ja, erzeugen wir eine RuleViolation mit severity='gelb'
        (manuell prüfen, ob Freigabe + 30-Tage-Vorlauf eingehalten).

        Später (Phase 7b): Wenn DocumentType ein Feld 'freigegeben' bekommt,
        können wir das exakt prüfen.
        """
        rule = self._find_rule("vob_b_2_5_nachtragsfrist_fehlend")
        if rule is None:
            return []

        with get_session() as session:
            nachtrag_docs = session.exec(
                select(DocumentType)
                .where(DocumentType.type == "nachtrag")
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

                violation = RuleViolation(
                    project_id=project_id,
                    lv_document_id=dt.document_id,
                    rule_id=rule["id"],
                    rule_name=rule["name"],
                    paragraph=rule["paragraph"],
                    severity="gelb",
                    lv_position_id=None,
                    comparison_result_id=None,
                    reason=reason,
                )
                violations.append(violation)

            existing = session.exec(
                select(RuleViolation)
                .where(RuleViolation.project_id == project_id)
                .where(RuleViolation.rule_id == rule["id"])
            ).all()
            for old in existing:
                session.delete(old)

            for v in violations:
                session.add(v)

            session.commit()
            for v in violations:
                session.refresh(v)

            return violations

    def check_sicherheitseinbehalt(self, project_id: str = "default") -> list[RuleViolation]:
        """
        Prüft Regel § 17 Abs. 6 VOB/B: Sicherheitseinbehalt > 5 %.

        Liest alle InvoiceSummary-Einträge für das Projekt.
        Für jede Rechnung mit sicherheit_prozent > max_pct:
        Erzeugt eine RuleViolation mit severity='rot'.
        """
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
                if sicherheit is None:
                    continue

                if sicherheit > max_pct:
                    reason = (
                        f"Sicherheitseinbehalt {sicherheit:.1f} % "
                        f"überschreitet die Grenze von {max_pct:.1f} %. "
                        f"{rule['explanation']}"
                    )

                    violation = RuleViolation(
                        project_id=project_id,
                        lv_document_id=s.document_id,
                        rule_id=rule["id"],
                        rule_name=rule["name"],
                        paragraph=rule["paragraph"],
                        severity=rule["severity"],
                        lv_position_id=None,
                        comparison_result_id=None,
                        reason=reason,
                    )
                    violations.append(violation)

            existing = session.exec(
                select(RuleViolation)
                .where(RuleViolation.project_id == project_id)
                .where(RuleViolation.rule_id == rule["id"])
            ).all()
            for old in existing:
                session.delete(old)

            for v in violations:
                session.add(v)

            session.commit()
            for v in violations:
                session.refresh(v)

            return violations

    def check_all(
        self,
        lv_document_id: str,
        project_id: str = "default",
    ) -> list[RuleViolation]:
        """
        Führt alle Regel-Prüfungen aus.

        - Regel 1 (Mengenabweichung): pro LV-Dokument.
        - Regel 2 (Bürgschaft): projektweit.
        - Regel 3 (Nachtragsfrist): projektweit.
        - Regel 4 (Sicherheitseinbehalt): projektweit.
        Speichert alle RuleViolations und gibt sie kombiniert zurück.
        """
        violations: list[RuleViolation] = []
        violations.extend(self.check_mengenabweichung(lv_document_id))
        violations.extend(self.check_buergschaft(project_id))
        violations.extend(self.check_nachtragsfrist(project_id))
        violations.extend(self.check_sicherheitseinbehalt(project_id))
        return violations

    def list_violations(self, lv_document_id: str) -> list[RuleViolation]:
        """
        Liest alle gespeicherten RuleViolations für das Projekt des
        angegebenen Dokuments.

        Wir nutzen den project_id des LV-Dokuments, um ALLE Violations
        im Projekt zu lesen - nicht nur die mit dieser lv_document_id.
        Grund: Projektweite Regeln (Bürgschaft, Sicherheit) speichern
        Violations unter der Quelldokument-ID (z.B. Rechnungs-ID).
        """
        with get_session() as session:
            doc = session.get(Document, lv_document_id)
            if doc is None:
                return []

            project_id = doc.project_id

            results = session.exec(
                select(RuleViolation)
                .where(RuleViolation.project_id == project_id)
            ).all()

            if not results:
                return []

            severity_order = {"rot": 0, "gelb": 1}

            def sort_key(v: RuleViolation) -> tuple[int, str]:
                return (severity_order.get(v.severity, 2), v.rule_name)

            return sorted(results, key=sort_key)
