"""Konkreter Extraktor fuer Aufmaß-Positionen."""

import re

from app.models.aufmass_position import AufmassPosition
from app.services.base_position_extractor_service import BasePositionExtractorService


class AufmassExtractorService(BasePositionExtractorService[AufmassPosition]):
    """Konkreter Extraktor fuer Aufmaß-Positionen."""

    def _get_target_class(self) -> type[AufmassPosition]:
        return AufmassPosition

    def _get_expected_document_type(self) -> str:
        return "aufmass"

    def _post_process_format2(
        self, zahlen: list[str], rest: str
    ) -> tuple[float | None, float | None, float | None]:
        total_price = self._parse_german_float(zahlen[-1])
        unit_price = self._parse_german_float(zahlen[-2])
        quantity = None
        if len(zahlen) >= 3:
            quantity = self._parse_german_float(zahlen[-3])
        return quantity, unit_price, total_price

    def _parse_pipe_format(self, document_id: str, page_number: int, page_text: str) -> list[AufmassPosition]:
        """Parst Aufmaß-Pipe-Format: Pos | OZ | Beschr | Laenge | Breite | Hoehe | Menge | Einheit"""
        if not page_text or "|" not in page_text:
            return []

        target_class = self._get_target_class()
        positions: list[AufmassPosition] = []

        text = page_text.replace("\xa0", " ").replace("\u2007", " ").replace("\u202f", " ")

        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or "|" not in line:
                continue

            # Header/Trennzeile ueberspringen
            if re.match(r"^\s*(?:Pos\.?|OZ)\s*\|", line, re.IGNORECASE):
                continue
            if re.match(r"^[\s\-\|]+$", line):
                continue

            # Praefixe entfernen
            previous = None
            while previous != line:
                previous = line
                line = re.sub(
                    r"^\s*(?:LV|TEST|VERTRAG|RECHNUNG|AUFMASS|NACHTRAG|LV[- ]?TEST)\b[\s:.\-]*",
                    "",
                    line,
                    flags=re.IGNORECASE,
                ).strip()

            # An "|" splitten
            raw_columns = line.split("|")
            columns = [c.strip() for c in raw_columns]

            # Fuehrende leere Spalten entfernen
            while columns and not columns[0]:
                columns.pop(0)

            if len(columns) < 3:
                continue

            # Aufmass-Format: OZ | Beschr | Laenge | Breite | Hoehe | Menge | Einheit
            oz = columns[0]
            if not re.match(r"^\d{1,2}\.\d{1,2}(?:\.\d{1,2}){0,2}\.?$", oz):
                continue

            # Datum als OZ verwerfen
            if self._is_date_oz(oz):
                continue

            description = columns[1] if len(columns) > 1 else ""

            # Bei Aufmass: 7 Spalten (OZ, Beschr, Laenge, Breite, Hoehe, Menge, Einheit)
            # oder 4 Spalten (OZ, Beschr, Menge, Einheit)
            quantity = None
            unit = ""

            if len(columns) >= 7:
                # Format: OZ | Beschr | Laenge | Breite | Hoehe | Menge | Einheit
                quantity = self._parse_decimal_value(columns[5])
                unit = columns[6] if len(columns) > 6 else ""
            elif len(columns) >= 4:
                # Format: OZ | Beschr | Menge | Einheit
                quantity = self._parse_decimal_value(columns[2])
                unit = columns[3] if len(columns) > 3 else ""

            if not description:
                continue
            if len(description) > 250:
                continue
            if quantity is None:
                continue

            positions.append(
                target_class(
                    document_id=document_id,
                    oz=oz,
                    description=description,
                    unit=unit,
                    quantity=quantity,
                    unit_price=None,
                    total_price=None,
                    page_number=page_number,
                    source_text=line,
                )
            )

        for p in positions:
            print(
                f"[PIPE-AUFMASS] {p.oz} | {p.description[:40]} | {p.quantity} | {p.unit}"
            )
        return positions
