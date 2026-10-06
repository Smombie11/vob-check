"""Konkreter Extraktor für LV-Positionen."""

from app.models.lv_position import LVPosition
from app.services.base_position_extractor_service import BasePositionExtractorService


class LvExtractorService(BasePositionExtractorService[LVPosition]):
    """Konkreter Extraktor für LV-Positionen."""

    def _get_target_class(self) -> type[LVPosition]:
        return LVPosition

    def _get_expected_document_type(self) -> str:
        return "lv"

    def _post_process_format2(
        self, zahlen: list[str], rest: str
    ) -> tuple[float | None, float | None, float | None]:
        total_price = self._parse_german_float(zahlen[-1])
        unit_price = self._parse_german_float(zahlen[-2])
        quantity = None
        if len(zahlen) >= 3:
            quantity = self._parse_german_float(zahlen[-3])
        return quantity, unit_price, total_price
