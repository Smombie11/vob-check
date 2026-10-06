"""Konkreter Extraktor für Rechnungspositionen."""

from app.models.rechnung_position import RechnungPosition
from app.services.base_position_extractor_service import BasePositionExtractorService


class RechnungExtractorService(BasePositionExtractorService[RechnungPosition]):
    """Konkreter Extraktor für Rechnungspositionen."""

    def _get_target_class(self) -> type[RechnungPosition]:
        return RechnungPosition

    def _get_expected_document_type(self) -> str:
        return "rechnung"

    def _post_process_format2(
        self, zahlen: list[str], rest: str
    ) -> tuple[float | None, float | None, float | None]:
        total_price = self._parse_german_float(zahlen[-1])
        unit_price = self._parse_german_float(zahlen[-2])
        quantity = None
        if len(zahlen) >= 3:
            quantity = self._parse_german_float(zahlen[-3])
        return quantity, unit_price, total_price
