"""Konkreter Extraktor für Nachtragspositionen."""

from app.models.nachtrag_position import NachtragPosition
from app.services.base_position_extractor_service import BasePositionExtractorService


class NachtragExtractorService(BasePositionExtractorService[NachtragPosition]):
    """Konkreter Extraktor für Nachtragspositionen."""

    def _get_target_class(self) -> type[NachtragPosition]:
        return NachtragPosition

    def _get_expected_document_type(self) -> str:
        return "nachtrag"

    def _post_process_format2(
        self, zahlen: list[str], rest: str
    ) -> tuple[float | None, float | None, float | None]:
        total_price = self._parse_german_float(zahlen[-1])
        unit_price = self._parse_german_float(zahlen[-2])
        quantity = None
        if len(zahlen) >= 3:
            quantity = self._parse_german_float(zahlen[-3])
        return quantity, unit_price, total_price
