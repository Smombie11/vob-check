"""Basisklasse für positionsbasierte Extrahierer (LV, Rechnung, Aufmaß, Nachtrag)."""

import re
from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from fastapi import HTTPException
from sqlmodel import SQLModel, select

T = TypeVar("T", bound=SQLModel)

from app.db import get_session
from app.models.document import Document
from app.models.document_page import DocumentPage
from app.models.document_type import DocumentType


class BasePositionExtractorService(ABC, Generic[T]):
    """Basisklasse für positionsbasierte Extrahierer."""

    _OZ_PATTERN = re.compile(r"(?<![\d.])(\d{1,2}\.\d{1,2}(?:\.\d{1,2}){0,2})(?![\d])")
    _OZ_FORMAT1_PATTERN = re.compile(r"(?<![\d.])(\d{1,2}\.\d{1,2}\.\d{3,4})(?![\d.])")
    _OZ_FORMAT3_PATTERN = re.compile(r"(?<![\d.])(\d{1,2}\.\d{1,2}(?:\.\d{1,2}){0,2})(?![\d])")
    _OZ_FORMAT4_PATTERN = re.compile(
        r"(?<![\d.])(\d{1,2}(?:\.\d{1,2}){0,3}\.)\s+(?!"
        r"OG\b|EG\b|KG\b|DG\b"
        r"|(?:Ober|Erd|Keller|Dach)\w*schoss"
        r")(?=[A-ZÄÖÜ0-9])"
    )
    _DATE_PATTERN = re.compile(r"^\d{2}\.\d{2}\.(?:19|20)\d{2}\b")
    _OZ_FORMAT2_PATTERN = re.compile(r"^(\d{1,2})\s+([A-ZÄÖÜ].+)$")
    _PIPE_HEADER_PATTERN = re.compile(
        r"(?i)\bOZ\b\s*\|\s*Beschreibung\s*\|\s*Menge\s*\|\s*Einheit\s*\|\s*EP\s*\|\s*GP\b"
    )
    # OZ-Pattern für Pipe-Format: erlaubt optionalen Punkt am Ende (1.3., 3.4.1.)
    _PIPE_OZ_PATTERN = re.compile(
        r"(?<![\d.])"
        r"(?P<oz>\d{1,2}\.\d{1,2}(?:\.\d{1,2}){0,2}\.?)"
        r"(?![\d.])"
    )
    _UNITS = ("psch.", "psch", "m3", "m2", "kg", "stk", "st", "lfd", "lfdm", "h", "std", "Stk", "St")
    _OZ_ALONE_PATTERN = re.compile(r"^\d{1,2}\.\d{1,2}(?:\.\d{1,2})?$")

    @abstractmethod
    def _get_target_class(self) -> type[T]:
        ...

    @abstractmethod
    def _get_expected_document_type(self) -> str:
        ...

    @abstractmethod
    def _post_process_format2(self, zahlen: list[str], rest: str) -> tuple[float | None, float | None, float | None]:
        ...

    def extract(self, document_id: str) -> list[T]:
        with get_session() as session:
            document = session.get(Document, document_id)
            if document is None or document.project_id != "default":
                raise HTTPException(status_code=404, detail="Dokument nicht gefunden.")

            document_type = session.exec(
                select(DocumentType).where(DocumentType.document_id == document_id)
            ).first()
            if document_type is None:
                raise HTTPException(
                    status_code=400,
                    detail="Dokument wurde noch nicht klassifiziert. Erst classify ausführen.",
                )

            expected_type = self._get_expected_document_type()
            if document_type.type != expected_type:
                raise HTTPException(
                    status_code=400,
                    detail=f"Dokument ist kein {expected_type.upper()} (Typ: {document_type.type}). Keine Positionen extrahierbar.",
                )

            pages = session.exec(
                select(DocumentPage)
                .where(DocumentPage.document_id == document_id)
                .order_by(DocumentPage.page_number.asc())
            ).all()

            target_class = self._get_target_class()
            positions: list[T] = []
            for page in pages:
                positions.extend(self._parse_page_text(document_id, page.page_number, page.text))

            existing_positions = session.exec(
                select(target_class).where(target_class.document_id == document_id)
            ).all()
            for existing_position in existing_positions:
                session.delete(existing_position)

            for position in positions:
                session.add(position)

            session.commit()
            for position in positions:
                session.refresh(position)

            return positions

    def list_positions(self, document_id: str) -> list[T]:
        with get_session() as session:
            target_class = self._get_target_class()
            results = session.exec(
                select(target_class)
                .where(target_class.document_id == document_id)
                .order_by(target_class.oz.asc())
            ).all()
            return list(results)

    def _parse_decimal_value(self, text: str | None) -> float | None:
        if text is None:
            return None
        value = str(text).strip().replace("€", "").replace(" ", "")
        if not value or value in {"-", "–", "—"}:
            return None

        if "," in value and "." in value:
            if value.rfind(",") > value.rfind("."):
                value = value.replace(".", "").replace(",", ".")
            else:
                value = value.replace(",", "")
        elif "," in value:
            value = value.replace(".", "").replace(",", ".")
        elif "." in value and re.search(r"\.\d{3}(?:$|\D)", value):
            value = value.replace(".", "")

        try:
            return float(value)
        except ValueError:
            return None

    def _parse_german_float(self, text: str) -> float | None:
        return self._parse_decimal_value(text)

    def _is_date(self, line: str) -> bool:
        return bool(self._DATE_PATTERN.match(line.strip()))

    def _is_oz_alone(self, line: str) -> bool:
        stripped = line.strip()
        if self._is_date(stripped):
            return False
        return bool(self._OZ_ALONE_PATTERN.match(stripped))

    # ------------------------------------------------------------------
    # Pipe-Format
    # ------------------------------------------------------------------

    def _parse_pipe_format(self, document_id: str, page_number: int, page_text: str) -> list[T]:
        """Parst Pipe-getrennte Positionen: OZ | Beschr | Menge | Einheit | EP | GP"""
        if not page_text or "|" not in page_text:
            return []

        target_class = self._get_target_class()
        positions: list[T] = []

        # 1) Normalisieren
        text = page_text.replace("\xa0", " ").replace("\u2007", " ").replace("\u202f", " ")
        text = text.replace("\n", " ")
        text = re.sub(r"\s+", " ", text).strip()

        # 2) Präfixe entfernen (auch mehrfach)
        previous = None
        while previous != text:
            previous = text
            text = re.sub(
                r"^\s*(?:LV|TEST|VERTRAG|RECHNUNG|AUFMASS|NACHTRAG|LV[- ]?TEST)\b[\s:.\-]*",
                "",
                text,
                flags=re.IGNORECASE,
            ).strip()

        # 3) Datum als OZ erkennen
        def is_date_oz(oz_value: str) -> bool:
            normalized = oz_value.rstrip(".")
            parts = normalized.split(".")
            if len(parts) == 3 and len(parts[-1]) == 4:
                try:
                    day, month, year = int(parts[0]), int(parts[1]), int(parts[2])
                    if 1 <= day <= 31 and 1 <= month <= 12 and 1900 <= year <= 2100:
                        return True
                except ValueError:
                    pass
            return False

        # 4) Alle OZ-Vorkommen finden
        matches = list(self._PIPE_OZ_PATTERN.finditer(text))
        if not matches:
            return []

        # 5) Blöcke bilden
        for index, match in enumerate(matches):
            oz_raw = match.group("oz").strip()

            # Datum als OZ verwerfen
            if is_date_oz(oz_raw):
                continue

            start = match.start()
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            block = text[start:end].strip()
            if not block:
                continue

            # 6) An "|" splitten
            raw_columns = block.split("|")
            columns = [c.strip() for c in raw_columns]

            if len(columns) < 6:
                continue

            oz = columns[0].strip()
            description = columns[1].strip()
            menge_raw = columns[2].strip()
            einheit = columns[3].strip()
            ep_raw = columns[4].strip()
            gp_raw = columns[5].strip()

            # 7) OZ aus Match nehmen (sauberer als Spalte 0)
            oz = oz_raw

            # 8) GP: OCR-Müll am Ende abschneiden
            gp_match = re.match(
                r"^\s*([+-]?(?:\d{1,3}(?:\.\d{3})*|\d+)(?:,\d+)?)",
                gp_raw,
            )
            if gp_match:
                gp_raw = gp_match.group(1)

            # 9) Beschreibung prüfen
            if not description:
                continue
            if len(description) > 250:
                continue

            # 10) Zahlen parsen
            menge = self._parse_decimal_value(menge_raw)
            ep = self._parse_decimal_value(ep_raw)
            gp = self._parse_decimal_value(gp_raw)

            # 11) Titel/Überschriften verwerfen
            if menge is None and ep is None and gp is None:
                continue

            # 12) Position bauen
            positions.append(
                target_class(
                    document_id=document_id,
                    oz=oz,
                    description=description,
                    unit=einheit,
                    quantity=menge,
                    unit_price=ep,
                    total_price=gp,
                    page_number=page_number,
                    source_text=block,
                )
            )

        # 13) Debug
        for p in positions:
            print(
                f"[PIPE] {p.oz} | {p.description} | {p.quantity} | "
                f"{p.unit} | {p.unit_price} | {p.total_price}"
            )
        return positions

    # ------------------------------------------------------------------
    # Format 5 (Aufmaß)
    # ------------------------------------------------------------------

    def _looks_like_format5(self, lines: list[str]) -> bool:
        for i, line in enumerate(lines):
            if self._is_oz_alone(line) and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                if next_line and next_line[0].isalpha():
                    return True
        return False

    def _parse_page_text_format5(self, document_id, page_number, lines):
        positions: list[T] = []
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if not self._is_oz_alone(line):
                i += 1
                continue
            if i + 1 >= len(lines):
                i += 1
                continue
            next_line = lines[i + 1].strip()
            if not next_line or not next_line[0].isalpha():
                i += 1
                continue

            oz = line
            description = next_line
            following: list[str] = []
            j = i + 2
            while j < len(lines):
                l = lines[j].strip()
                if self._is_oz_alone(l) and j + 1 < len(lines):
                    nxt = lines[j + 1].strip()
                    if nxt and nxt[0].isalpha():
                        break
                if l:
                    following.append(l)
                j += 1

            positions.append(
                self._build_position_format5(oz, description, following, document_id, page_number)
            )
            i = j
        return positions

    def _build_position_format5(self, oz, description, following, document_id, page_number):
        target_class = self._get_target_class()
        quantity = None
        unit = ""
        unit_price = None
        total_price = None

        first_eur_idx = None
        for idx, line in enumerate(following):
            if "€" in line or "EUR" in line:
                first_eur_idx = idx
                break

        if first_eur_idx is not None and first_eur_idx > 0:
            for line in reversed(following[:first_eur_idx]):
                m = re.match(
                    r"^(\d{1,3}(?:\.\d{3})*(?:,\d+)?)\s*(m²|m³|m2|m3|m|kg|Stk\.?|stk|psch\.?|Pausch\.?|)\s*$",
                    line,
                )
                if m is not None:
                    quantity = self._parse_german_float(m.group(1))
                    unit = m.group(2) or ""
                    break

        eur_count = 0
        for line in following:
            if "€" in line or "EUR" in line:
                amounts = re.findall(r"\d{1,3}(?:\.\d{3})*,\d{2}", line)
                for amt in amounts:
                    value = self._parse_german_float(amt)
                    if value is None:
                        continue
                    if eur_count == 0:
                        unit_price = value
                    elif eur_count == 1:
                        total_price = value
                    eur_count += 1

        source_text = oz + "\n" + description + "\n" + "\n".join(following)
        return target_class(
            document_id=document_id,
            oz=oz,
            description=description,
            unit=unit,
            quantity=quantity,
            unit_price=unit_price,
            total_price=total_price,
            page_number=page_number,
            source_text=source_text,
        )

    # ------------------------------------------------------------------
    # Zeilenweise Formate
    # ------------------------------------------------------------------

    def _extract_oz(self, line: str) -> str | None:
        stripped = line.strip()
        if self._is_date(stripped):
            return None
        match1 = self._OZ_FORMAT1_PATTERN.search(stripped)
        if match1 is not None:
            return match1.group(1)
        match4 = self._OZ_FORMAT4_PATTERN.match(stripped)
        if match4 is not None:
            return match4.group(1)
        match3 = self._OZ_FORMAT3_PATTERN.match(stripped)
        if match3 is not None and match3.end() == len(stripped):
            return match3.group(1)
        return None

    def _split_oz_description(self, line: str) -> tuple[str, str]:
        stripped = line.strip()
        match = self._OZ_FORMAT1_PATTERN.search(stripped)
        if match is not None:
            oz = match.group(1)
            return oz, stripped[match.end():].strip()
        match4 = self._OZ_FORMAT4_PATTERN.match(stripped)
        if match4 is not None:
            oz = match4.group(1)
            return oz, stripped[match4.end():].strip()
        match3 = self._OZ_FORMAT3_PATTERN.match(stripped)
        if match3 is not None and match3.end() == len(stripped):
            return match3.group(1), ""
        return "", stripped

    def _looks_broken(self, line: str, next_line: str) -> bool:
        if not line or not next_line:
            return False
        l = line.strip()
        n = next_line.strip()
        if l.endswith(tuple("0123456789")) and (n.startswith(".") or n.startswith(",")):
            return True
        if re.search(r"\d[.,]$", l) and n and n[0].isdigit():
            return True
        if re.match(r"^\d{2}\.\d{2}\.\d{1,3}$", l) and re.match(r"^\d{1,4}\b", n):
            return True
        if l and n and l[-1].isalpha() and n[0].islower():
            return True
        return False

    def _join_broken_lines(self, lines: list[str]) -> list[str]:
        joined: list[str] = []
        i = 0
        while i < len(lines):
            line = lines[i]
            if i + 1 < len(lines) and self._looks_broken(line, lines[i + 1]):
                joined.append((line.rstrip() + lines[i + 1].lstrip()).strip())
                i += 2
            else:
                joined.append(line.strip())
                i += 1
        return joined

    def _build_position(self, current: dict, document_id: str, page_number: int) -> T:
        target_class = self._get_target_class()
        oz_line = current["oz_and_desc"]
        oz, description = self._split_oz_description(oz_line)
        following = current["following"]

        quantity = None
        unit = ""
        unit_price = None
        total_price = None

        for line in following:
            m = re.match(
                r"^(\d{1,3}(?:\.\d{3})*,\d+)\s+(Psch\.?|psch\.?|St\.?|Stk\.?|m2|m3|m²|m³|m|kg|h|cm|Wo\.?)(?:\s|$)",
                line,
            )
            if m is not None:
                quantity = self._parse_german_float(m.group(1))
                unit = m.group(2).strip()
                break

        eur_count = 0
        for line in following:
            if "€" in line:
                amounts = re.findall(r"\d{1,3}(?:\.\d{3})*,\d{2}", line)
                for amt in amounts:
                    value = self._parse_german_float(amt)
                    if value is None:
                        continue
                    if eur_count == 0:
                        unit_price = value
                    elif eur_count == 1:
                        total_price = value
                    eur_count += 1

        source_text = oz_line + "\n" + "\n".join(following)
        return target_class(
            document_id=document_id,
            oz=oz or "",
            description=description or "",
            unit=unit,
            quantity=quantity,
            unit_price=unit_price,
            total_price=total_price,
            page_number=page_number,
            source_text=source_text,
        )

    def _extract_format2(self, line: str) -> dict | None:
        m = self._OZ_FORMAT2_PATTERN.match(line)
        if not m:
            return None
        oz = m.group(1)
        rest = m.group(2)
        zahlen = re.findall(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,3},\d{2}", rest)
        if len(zahlen) < 2:
            return None
        quantity, unit_price, total_price = self._post_process_format2(zahlen, rest)
        unit_found = ""
        for unit in self._UNITS:
            if unit in rest:
                unit_found = unit
                break
        description = rest
        if unit_found:
            idx = description.find(unit_found)
            if idx > 0:
                description = description[:idx].strip()
        description = re.sub(r"\s+\d{1,3}(?:\.\d{3})*,\d{2}\s*$", "", description).strip()
        if not description:
            description = re.sub(r"(\s+\d{1,3}(?:\.\d{3})*,\d{1,2}){1,3}\s*$", "", rest).strip()
        return {
            "oz": oz,
            "description": description,
            "unit": unit_found,
            "quantity": quantity,
            "unit_price": unit_price,
            "total_price": total_price,
            "source_text": line,
        }

    def _parse_page_text(self, document_id: str, page_number: int, page_text: str) -> list[T]:
        raw_lines = page_text.splitlines()
        lines = self._join_broken_lines(raw_lines)
        lines = [line.strip() for line in lines if line.strip()]

        if not lines:
            return []

        # 1) Pipe-Format
        pipe_positions = self._parse_pipe_format(document_id, page_number, "\n".join(lines))
        if pipe_positions:
            return pipe_positions

        # 2) Aufmaß-Format
        if self._looks_like_format5(lines):
            return self._parse_page_text_format5(document_id, page_number, lines)

        # 3) Zeilenweise
        positions: list[T] = []
        current: dict | None = None
        for line in lines:
            oz = self._extract_oz(line)
            if oz is not None:
                if current is not None:
                    positions.append(self._build_position(current, document_id, page_number))
                current = {"oz_and_desc": line, "following": []}
            elif current is not None:
                current["following"].append(line)

        if current is not None:
            positions.append(self._build_position(current, document_id, page_number))

        for line in lines:
            if self._OZ_PATTERN.search(line):
                continue
            data = self._extract_format2(line)
            if data is None:
                continue
            target_class = self._get_target_class()
            positions.append(
                target_class(
                    document_id=document_id,
                    oz=data["oz"],
                    description=data["description"],
                    unit=data["unit"],
                    quantity=data["quantity"],
                    unit_price=data["unit_price"],
                    total_price=data["total_price"],
                    page_number=page_number,
                    source_text=data["source_text"],
                )
            )

        return positions
