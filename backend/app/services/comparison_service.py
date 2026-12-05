"""Vergleicht LV-Positionen mit Rechnungs- und Aufmaß-Positionen."""

import re

from sqlmodel import select

from app.db import get_session
from app.models.aufmass_position import AufmassPosition
from app.models.comparison_result import ComparisonResult
from app.models.document import Document
from app.models.lv_position import LVPosition
from app.models.rechnung_position import RechnungPosition


class ComparisonService:
    """Vergleicht LV-Positionen mit Rechnungs- und Aufmaß-Positionen."""

    MENGE_GRUEN_PCT = 5.0    # ≤ 5 % Abweichung → grün
    MENGE_GELB_PCT = 10.0    # ≤ 10 % Abweichung → gelb; > 10 % → rot
    PREIS_GRUEN_PCT = 0.0    # EP muss exakt sein → grün
    PREIS_GELB_PCT = 5.0     # ≤ 5 % Preisabweichung → gelb; > 5 % → rot
    MENGE_TOLERANCE_PCT = 10.0   # für Vergleiche im Service
    PREIS_TOLERANCE_PCT = 5.0

    def _load_lv_positions(self, lv_document_id: str) -> list[LVPosition]:
        """Lädt alle LV-Positionen für ein Dokument."""
        with get_session() as session:
            results = session.exec(
                select(LVPosition)
                .where(LVPosition.document_id == lv_document_id)
                .order_by(LVPosition.oz.asc())
            ).all()
            return list(results)

    def _load_rechnung_positions(self, rechnung_document_id: str) -> list[RechnungPosition]:
        """Lädt alle Rechnungspositionen für ein Dokument."""
        with get_session() as session:
            results = session.exec(
                select(RechnungPosition)
                .where(RechnungPosition.document_id == rechnung_document_id)
                .order_by(RechnungPosition.oz.asc())
            ).all()
            return list(results)

    def _load_aufmass_positions(self, aufmass_document_id: str) -> list[AufmassPosition]:
        """Lädt alle Aufmaßpositionen für ein Dokument."""
        with get_session() as session:
            results = session.exec(
                select(AufmassPosition)
                .where(AufmassPosition.document_id == aufmass_document_id)
                .order_by(AufmassPosition.oz.asc())
            ).all()
            return list(results)

    def _normalize_oz(self, oz: str) -> str:
        """
        Normalisiert eine OZ, sodass Varianten wie 01.01.0010, 1.1.10 und 01.01.10 gleich sind.
        """
        if not oz:
            return ""

        cleaned = re.sub(r"[^0-9.]", "", str(oz).strip()).rstrip(".")
        if not cleaned:
            return ""

        parts = [part for part in cleaned.split(".") if part]
        if not parts:
            return ""

        normalized = [str(int(part)) for part in parts]
        return ".".join(normalized)

    def _oz_matches(self, lv_oz: str, other_oz: str) -> bool:
        """Prüft, ob zwei OZ semantisch zusammengehören, auch bei unterschiedlichen Schreibweisen."""
        lv_norm = self._normalize_oz(lv_oz)
        other_norm = self._normalize_oz(other_oz)

        if not lv_norm or not other_norm:
            return False

        if lv_norm == other_norm:
            return True

        lv_parts = [int(part) for part in lv_norm.split(".") if part]
        other_parts = [int(part) for part in other_norm.split(".") if part]

        if len(lv_parts) == 0 or len(other_parts) == 0:
            return False

        common_len = min(len(lv_parts), len(other_parts))
        if lv_parts[:common_len] == other_parts[:common_len]:
            return True

        if len(lv_parts) == len(other_parts) and lv_parts[:-1] == other_parts[:-1]:
            return abs(lv_parts[-1] - other_parts[-1]) <= 1

        return False

    def _match_positions_by_oz(
        self,
        lv_positions: list[LVPosition],
        other_positions: list,
    ) -> dict[str, object]:
        """
        Matcht Positionen über die OZ mit Normalisierung.

        Wenn mehrere andere Positionen matchen, wird die erste genommen.
        """
        matched: dict[str, object] = {}
        used_other_ids: set[str] = set()

        for lv_pos in lv_positions:
            for other_pos in other_positions:
                other_id = getattr(other_pos, "id", None)
                if other_id in used_other_ids:
                    continue
                if self._oz_matches(lv_pos.oz, other_pos.oz):
                    matched[lv_pos.oz] = other_pos
                    if other_id:
                        used_other_ids.add(other_id)
                    break

        return matched

    def _compare_menge(
        self,
        lv_quantity: float | None,
        other_quantity: float | None,
    ) -> tuple[str, float | None, str]:
        """
        Vergleicht zwei Mengen.

        Rückgabe: (status, deviation_pct, reason)
          - status: "gruen", "gelb" oder "rot"
          - deviation_pct: prozentuale Abweichung (positiv = other > lv)
          - reason: Klartext-Begründung
        """
        if lv_quantity is None and other_quantity is None:
            return "gelb", None, "Menge in beiden Dokumenten fehlt."

        if lv_quantity is None:
            return "gelb", None, "LV-Menge nicht vorhanden."

        if other_quantity is None:
            return "rot", None, f"Menge fehlt (LV: {lv_quantity})."

        if lv_quantity == 0:
            return "gelb", None, "LV-Menge ist 0, Abweichung nicht berechenbar."

        deviation_pct = (other_quantity - lv_quantity) / lv_quantity * 100
        abs_pct = abs(deviation_pct)

        if abs_pct <= self.MENGE_GRUEN_PCT:
            status = "gruen"
            reason = f"Menge {other_quantity} entspricht LV ({lv_quantity})."
        elif abs_pct <= self.MENGE_TOLERANCE_PCT:
            status = "gelb"
            reason = (
                f"Menge {other_quantity} weicht um {deviation_pct:+.2f} % "
                f"von LV ({lv_quantity}) ab."
            )
        else:
            status = "rot"
            reason = (
                f"Menge {other_quantity} weicht um {deviation_pct:+.2f} % "
                f"von LV ({lv_quantity}) ab."
            )

        return status, deviation_pct, reason

    def _compare_preis(
        self,
        lv_unit_price: float | None,
        other_unit_price: float | None,
    ) -> tuple[str, float | None, str]:
        """
        Vergleicht zwei Einheitspreise.

        Rückgabe: (status, deviation_pct, reason)
          - status: "gruen", "gelb" oder "rot"
          - deviation_pct: prozentuale Abweichung (positiv = other > lv)
          - reason: Klartext-Begründung
        """
        if lv_unit_price is None and other_unit_price is None:
            return "gelb", None, "Einheitspreis in beiden Dokumenten fehlt."

        if lv_unit_price is None:
            return "gelb", None, "LV-Einheitspreis nicht vorhanden."

        if other_unit_price is None:
            return "gelb", None, f"Einheitspreis in Rechnung fehlt (LV: {lv_unit_price})."

        if lv_unit_price == 0:
            return "gelb", None, "LV-Einheitspreis ist 0, Abweichung nicht berechenbar."

        deviation_pct = (other_unit_price - lv_unit_price) / lv_unit_price * 100
        abs_pct = abs(deviation_pct)

        if abs_pct <= self.PREIS_GRUEN_PCT:
            status = "gruen"
            reason = f"Einheitspreis {other_unit_price} entspricht LV ({lv_unit_price})."
        elif abs_pct <= self.PREIS_TOLERANCE_PCT:
            status = "gelb"
            reason = (
                f"Einheitspreis {other_unit_price} weicht um {deviation_pct:+.2f} % "
                f"von LV ({lv_unit_price}) ab."
            )
        else:
            status = "rot"
            reason = (
                f"Einheitspreis {other_unit_price} weicht um {deviation_pct:+.2f} % "
                f"von LV ({lv_unit_price}) ab."
            )

        return status, deviation_pct, reason

    def _get_vob_reference(
        self,
        deviation_type: str,
    ) -> str | None:
        """
        Liefert den VOB/B- oder BGB-Bezug für einen Abweichungstyp.

        Rückgabe: Klartext-Referenz oder None.
        """
        if deviation_type == "menge":
            return "§ 2 Abs. 3 VOB/B (Mengenänderungen bei Einheitspreisen)"
        if deviation_type == "preis":
            return "§ 2 Abs. 1 VOB/B (Vergütung nach Einheitspreisen)"
        if deviation_type == "fehlt":
            return "§ 2 Abs. 5 VOB/B (Nachtragsvergütung) / § 631 BGB (Werkvertrag)"
        if deviation_type == "unklar":
            return None
        return None

    def compare(
        self,
        lv_document_id: str,
        rechnung_document_id: str | None = None,
        aufmass_document_id: str | None = None,
    ) -> list[ComparisonResult]:
        """
        Vergleicht LV-Positionen mit Rechnung und/oder Aufmaß.

        - Für jede LV-Position wird EIN ComparisonResult erzeugt.
        - Menge wird gegen Aufmaß (falls vorhanden) und/oder Rechnung geprüft.
        - Preis wird gegen Rechnung geprüft (Aufmaß hat keine Preise).
        - Status ist der schlechteste Einzelstatus (rot > gelb > gruen).
        - Alte ComparisonResults für dieses LV-Dokument werden vorher gelöscht.
        """
        lv_positions = self._load_lv_positions(lv_document_id)
        if not lv_positions:
            return []

        rechnung_positions = (
            self._load_rechnung_positions(rechnung_document_id)
            if rechnung_document_id
            else []
        )
        aufmass_positions = (
            self._load_aufmass_positions(aufmass_document_id)
            if aufmass_document_id
            else []
        )

        rechnung_by_oz = self._match_positions_by_oz(lv_positions, rechnung_positions)
        aufmass_by_oz = self._match_positions_by_oz(lv_positions, aufmass_positions)

        results: list[ComparisonResult] = []

        lv_user_id = "default"
        lv_project_id = "default"
        with get_session() as session:
            lv_document = session.get(Document, lv_document_id)
            if lv_document is not None:
                lv_user_id = lv_document.user_id
                lv_project_id = lv_document.project_id

        for lv_pos in lv_positions:
            rechnung_pos = rechnung_by_oz.get(lv_pos.oz)
            aufmass_pos = aufmass_by_oz.get(lv_pos.oz)

            statuses: list[str] = []
            reasons: list[str] = []
            deviation_values: list[float] = []
            deviation_type = "unklar"

            menge_other = None
            menge_source = ""
            if aufmass_pos is not None:
                menge_other = aufmass_pos.quantity
                menge_source = "Aufmaß"
            elif rechnung_pos is not None:
                menge_other = rechnung_pos.quantity
                menge_source = "Rechnung"

            if menge_other is not None or aufmass_pos is not None or rechnung_pos is not None:
                m_status, m_dev, m_reason = self._compare_menge(
                    lv_pos.quantity, menge_other
                )
                statuses.append(m_status)
                reasons.append(f"Menge ({menge_source}): {m_reason}")
                if m_dev is not None:
                    deviation_values.append(m_dev)
                if m_status != "gruen":
                    deviation_type = "menge"

            if rechnung_pos is not None:
                p_status, p_dev, p_reason = self._compare_preis(
                    lv_pos.unit_price, rechnung_pos.unit_price
                )
                statuses.append(p_status)
                reasons.append(f"Preis: {p_reason}")
                if p_dev is not None:
                    deviation_values.append(p_dev)
                if p_status != "gruen" and deviation_type == "unklar":
                    deviation_type = "preis"

            if not statuses:
                statuses.append("gelb")
                reasons.append("Keine Vergleichsdaten vorhanden.")
                deviation_type = "unklar"

            if "rot" in statuses:
                final_status = "rot"
            elif "gelb" in statuses:
                final_status = "gelb"
            else:
                final_status = "gruen"

            final_deviation = max(deviation_values, key=abs) if deviation_values else None

            final_reason = " | ".join(reasons)
            vob_ref = self._get_vob_reference(deviation_type)

            result = ComparisonResult(
                project_id=lv_project_id,
                user_id=lv_user_id,
                lv_document_id=lv_document_id,
                lv_position_id=lv_pos.id,
                rechnung_position_id=rechnung_pos.id if rechnung_pos else None,
                aufmass_position_id=aufmass_pos.id if aufmass_pos else None,
                status=final_status,
                deviation_type=deviation_type,
                deviation_value=final_deviation,
                reason=final_reason,
                vob_reference=vob_ref,
            )
            results.append(result)

        with get_session() as session:
            existing = session.exec(
                select(ComparisonResult).where(
                    ComparisonResult.lv_document_id == lv_document_id
                )
            ).all()
            for old in existing:
                session.delete(old)
            for r in results:
                session.add(r)
            session.commit()
            for r in results:
                session.refresh(r)

        return results

    def list_comparisons(
        self,
        lv_document_id: str,
    ) -> list[ComparisonResult]:
        """
        Liest alle gespeicherten ComparisonResults für ein LV-Dokument.

        Sortierung: rot zuerst, dann gelb, dann grün.
        Innerhalb der Gruppen nach OZ aufsteigend.
        """
        with get_session() as session:
            results = session.exec(
                select(ComparisonResult)
                .where(ComparisonResult.lv_document_id == lv_document_id)
            ).all()

            if not results:
                return []

            lv_position_ids = [r.lv_position_id for r in results]
            lv_positions = session.exec(
                select(LVPosition)
                .where(LVPosition.id.in_(lv_position_ids))
            ).all()
            oz_by_position_id = {p.id: p.oz for p in lv_positions}

            status_order = {"rot": 0, "gelb": 1, "gruen": 2}

            def sort_key(r: ComparisonResult) -> tuple[int, str]:
                oz = oz_by_position_id.get(r.lv_position_id, "")
                return (status_order.get(r.status, 3), oz)

            sorted_results = sorted(results, key=sort_key)
            return sorted_results
