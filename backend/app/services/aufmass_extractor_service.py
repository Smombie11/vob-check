"""Konkreter Extraktor für Aufmaßpositionen."""

import re

from app.models.aufmass_position import AufmassPosition
from app.services.base_position_extractor_service import BasePositionExtractorService


class AufmassExtractorService(BasePositionExtractorService[AufmassPosition]):
    """Konkreter Extraktor für Aufmaßpositionen."""

    def _get_target_class(self) -> type[AufmassPosition]:
        return AufmassPosition

    def _get_expected_document_type(self) -> str:
        return "aufmass"

    def _post_process_format2(
        self, zahlen: list[str], rest: str
    ) -> tuple[float | None, float | None, float | None]:
        # Aufmaß: Menge = Zahl direkt vor der ersten Einheit.
        # Keine Preise.
        # Wir suchen die erste Einheit im rest-String.
        # Dann die Zahl direkt davor.

        # Einheit muss nach einer Zahl stehen: \d\s*UNIT
        # Wir suchen die ERSTE Position, an der eine Einheit nach einer Zahl steht.
        first_unit_idx = None
        for unit in self._UNITS:
            pattern = rf"\d\s*{re.escape(unit)}(?:\s|$|[.,;])"
            match = re.search(pattern, rest)
            if match:
                # Die Einheit beginnt NACH der Zahl und dem Whitespace.
                # Wir wollen den Index, an dem die Einheit beginnt.
                # \d\s*UNIT - der Einheiten-Teil beginnt bei match.start() + Anzahl der Ziffern+Whitespace
                # Einfacher: finde die Einheit im Match-String.
                unit_in_match = match.group(0)
                # Finde Einheit im Match: "126,00 m3" → m3 Position
                unit_pos_in_match = unit_in_match.find(unit)
                idx = match.start() + unit_pos_in_match
                if first_unit_idx is None or idx < first_unit_idx:
                    first_unit_idx = idx

        if first_unit_idx is None:
            return self._parse_german_float(zahlen[-1]) if zahlen else None, None, None

        prefix = rest[:first_unit_idx]
        zahlen_prefix = re.findall(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,3},\d{2}", prefix)
        if not zahlen_prefix:
            return None, None, None

        quantity = self._parse_german_float(zahlen_prefix[-1])
        return quantity, None, None
