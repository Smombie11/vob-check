"""Excel-Import für LV-Positionen."""

from io import BytesIO
from pathlib import Path
from uuid import uuid4

import openpyxl
from fastapi import HTTPException, UploadFile
from sqlmodel import select

from app.db import get_session
from app.models.document import Document
from app.models.document_type import DocumentType
from app.models.lv_position import LVPosition
from app.models.aufmass_position import AufmassPosition
from app.models.rechnung_position import RechnungPosition
from app.models.nachtrag_position import NachtragPosition


class ExcelImportService:
    """Liest LV-Positionen aus Excel-Dateien und speichert sie."""

    # Spaltennamen (case-insensitive), die erkannt werden sollen
    COLUMN_ALIASES = {
        "oz": ["oz", "pos", "pos.", "pos.nr", "pos.nr.", "position", "ordnungszahl"],
        "description": ["beschreibung", "bezeichnung", "leistung", "text", "description"],
        "quantity": ["menge", "quantity", "qty"],
        "unit": ["einheit", "unit", "me"],
        "unit_price": ["ep", "ep netto", "einheitspreis", "unit price", "preis"],
        "total_price": ["gp", "gp netto", "gesamtpreis", "gesamt", "total price", "summe"],
    }

    def validate(self, file: UploadFile) -> None:
        filename = (file.filename or "").lower()
        if not (filename.endswith(".xlsx") or filename.endswith(".xlsm")):
            raise HTTPException(
                status_code=400,
                detail="Nur Excel-Dateien (.xlsx, .xlsm) sind erlaubt.",
            )

    def _find_columns(self, header_row: list) -> dict[str, int]:
        """Findet die Spaltenindizes für OZ, Beschreibung, Menge, etc."""
        found: dict[str, int] = {}
        for idx, cell in enumerate(header_row):
            if cell is None:
                continue
            value = str(cell).strip().lower()
            if not value:
                continue
            for field, aliases in self.COLUMN_ALIASES.items():
                if field in found:
                    continue
                if value in aliases:
                    found[field] = idx
                    break

        if "oz" not in found:
            raise HTTPException(
                status_code=400,
                detail="Spalte 'OZ' nicht gefunden. Die Excel-Datei muss eine Spalte mit 'OZ' enthalten.",
            )
        if "description" not in found:
            raise HTTPException(
                status_code=400,
                detail="Spalte 'Beschreibung' nicht gefunden.",
            )
        return found

    def _parse_number(self, value) -> float | None:
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)
        text = str(value).strip().replace("€", "").replace(" ", "")
        if not text or text in {"-", "–", "—"}:
            return None
        if "," in text and "." in text:
            if text.rfind(",") > text.rfind("."):
                text = text.replace(".", "").replace(",", ".")
            else:
                text = text.replace(",", "")
        elif "," in text:
            text = text.replace(".", "").replace(",", ".")
        try:
            return float(text)
        except ValueError:
            return None



    def _get_position_class(self, doc_type: str):
        """Liefert die passende Position-Klasse je nach Dokumenttyp."""
        if doc_type == "aufmass":
            return AufmassPosition
        if doc_type == "rechnung":
            return RechnungPosition
        if doc_type == "nachtrag":
            return NachtragPosition
        return LVPosition  # Standard + lv

    def _detect_document_type(self, filename: str) -> str:
        """Erkennt den Dokumenttyp aus dem Dateinamen."""
        name = (filename or "").lower()
        if "rechnung" in name or "re-1" in name or "abschlagsrechnung" in name:
            return "rechnung"
        if "aufmass" in name or "aufmaß" in name:
            return "aufmass"
        if "nachtrag" in name:
            return "nachtrag"
        if "vertrag" in name:
            return "vertrag"
        if "buergschaft" in name or "bürgschaft" in name:
            return "buergschaft"
        # Standard: LV
        return "lv"

    async def import_lv(self, file: UploadFile, project_id: str, user_id: str = "default") -> tuple[Document, int]:
        """Liest die Excel-Datei und speichert die LV-Positionen."""
        self.validate(file)

        contents = await file.read()
        try:
            workbook = openpyxl.load_workbook(BytesIO(contents), data_only=True)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Excel-Datei konnte nicht gelesen werden: {exc}") from exc

        sheet = workbook.active
        rows = list(sheet.iter_rows(values_only=True))
        if not rows:
            raise HTTPException(status_code=400, detail="Excel-Datei ist leer.")

        # Erste Zeile = Header
        header = list(rows[0])
        columns = self._find_columns(header)

        # Dokument anlegen
        document_id = str(uuid4())
        target_folder = Path(__file__).resolve().parents[3] / "storage" / project_id
        target_folder.mkdir(parents=True, exist_ok=True)
        target_path = target_folder / f"{document_id}.xlsx"
        target_path.write_bytes(contents)

        relative_path = f"{project_id}/{document_id}.xlsx"

        # Positionen parsen
        positions: list[LVPosition] = []
        for row_idx, row in enumerate(rows[1:], start=2):
            if not row or all(cell is None for cell in row):
                continue

            oz_raw = row[columns["oz"]] if columns["oz"] < len(row) else None
            if oz_raw is None or str(oz_raw).strip() == "":
                continue

            oz = str(oz_raw).strip()

            description = ""
            if "description" in columns and columns["description"] < len(row):
                desc_raw = row[columns["description"]]
                description = str(desc_raw).strip() if desc_raw is not None else ""

            quantity = None
            if "quantity" in columns and columns["quantity"] < len(row):
                quantity = self._parse_number(row[columns["quantity"]])

            unit = ""
            if "unit" in columns and columns["unit"] < len(row):
                unit_raw = row[columns["unit"]]
                unit = str(unit_raw).strip() if unit_raw is not None else ""

            unit_price = None
            if "unit_price" in columns and columns["unit_price"] < len(row):
                unit_price = self._parse_number(row[columns["unit_price"]])

            total_price = None
            if "total_price" in columns and columns["total_price"] < len(row):
                total_price = self._parse_number(row[columns["total_price"]])

            position_class = self._get_position_class(self._detect_document_type(file.filename or ""))
            positions.append(
                position_class(
                    document_id=document_id,
                    oz=oz,
                    description=description,
                    unit=unit,
                    quantity=quantity,
                    unit_price=unit_price,
                    total_price=total_price,
                    page_number=row_idx,
                    source_text=f"Excel Zeile {row_idx}",
                )
            )

        print(f"[EXCEL] Positionen geparst: {len(positions)}")
        for p in positions[:5]:
            print(f"[EXCEL]   {p.oz} | {p.description} | {p.quantity} | {p.unit}")

        if not positions:
            raise HTTPException(
                status_code=400,
                detail="Keine Positionen in der Excel-Datei gefunden.",
            )

        document = Document(
            id=document_id,
            project_id=project_id,
            user_id=user_id,
            filename=file.filename or "upload.xlsx",
            file_path=relative_path,
            file_size=len(contents),
            content_type=file.content_type or "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            status="processed",
        )

        # Dokumenttyp automatisch erkennen
        doc_type = self._detect_document_type(file.filename or "")

        with get_session() as session:
            session.add(document)
            for position in positions:
                session.add(position)

            # Dokumenttyp anlegen (damit Klassifizierung uebersprungen wird)
            session.add(DocumentType(
                document_id=document_id,
                type=doc_type,
                confidence=1.0,
                reason=f"Excel-Import (erkannt aus Dateiname: {file.filename})",
            ))

            print(f"[EXCEL] Vor commit: {len(positions)} Positionen in Session")
            session.commit()
            print(f"[EXCEL] Nach commit: gespeichert")
            session.refresh(document)

        return document, len(positions)
