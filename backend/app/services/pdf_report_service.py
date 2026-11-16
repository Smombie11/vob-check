from __future__ import annotations

from datetime import datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlmodel import select

from app.db import get_session
from app.models.comparison_result import ComparisonResult
from app.models.document import Document
from app.models.document_type import DocumentType
from app.models.lv_position import LVPosition
from app.models.rule_violation import RuleViolation


class PdfReportService:
    """Generiert PDF-Prüfberichte für LV-Dokumente."""

    def generate_report(self, lv_document_id: str) -> bytes:
        """
        Generiert einen PDF-Prüfbericht für ein LV-Dokument.

        Schritte:
        1. Lade das Dokument (Document) und die ComparisonResults.
        2. Erstelle ein PDF mit:
           - Titel: "VOB-Check Prüfbericht"
           - Datum
           - Projektname (aus Document.filename)
           - Tabelle mit allen Vergleichen:
             Spalten: OZ | Beschreibung | Abweichung | Status | Grund
           - Zusammenfassung: Anzahl OK/Gelb/Rot
           - VOB/B-Verstöße (RuleViolations)
           - Unterschriftszeile
        3. Gib das PDF als bytes zurück.
        """
        with get_session() as session:
            document = session.get(Document, lv_document_id)
            if document is None:
                raise ValueError(f"LV-Dokument mit ID '{lv_document_id}' wurde nicht gefunden.")

            document_type = session.exec(
                select(DocumentType).where(DocumentType.document_id == lv_document_id)
            ).first()
            if document_type is not None and document_type.type != "lv":
                document_type_name = document_type.type or "unbekannt"
                raise ValueError(
                    f"Das Dokument ist als '{document_type_name}' klassifiziert und kein LV-Dokument."
                )

            comparisons = session.exec(
                select(ComparisonResult)
                .where(ComparisonResult.lv_document_id == lv_document_id)
                .order_by(ComparisonResult.created_at)
            ).all()
            violations = session.exec(
                select(RuleViolation)
                .where(RuleViolation.lv_document_id == lv_document_id)
                .order_by(RuleViolation.created_at)
            ).all()
            lv_positions = session.exec(
                select(LVPosition).where(LVPosition.document_id == lv_document_id)
            ).all()

        lv_position_map = {position.id: position for position in lv_positions}

        summary_counts = {"OK": 0, "Gelb": 0, "Rot": 0, "Unbekannt": 0}
        comparison_rows: list[tuple[list[str], str]] = []

        for comparison in comparisons:
            status_label, status_color = self._status_details(comparison.status)
            if status_label not in summary_counts:
                status_label = "Unbekannt"
            summary_counts[status_label] += 1

            lv_position = lv_position_map.get(comparison.lv_position_id)
            oz = lv_position.oz if lv_position else "-"
            description = lv_position.description if lv_position else "Unbekannt"
            deviation_value = self._format_deviation(comparison)
            reason = comparison.reason or "-"

            comparison_rows.append(
                (
                    [
                        self._clean_text(oz),
                        self._clean_text(description),
                        self._clean_text(deviation_value),
                        self._clean_text(status_label),
                        self._clean_text(reason),
                    ],
                    status_color,
                )
            )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "CustomTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            alignment=1,
            spaceAfter=0.4 * cm,
        )
        heading_style = ParagraphStyle(
            "CustomHeading",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=14,
            spaceAfter=0.2 * cm,
        )
        body_style = ParagraphStyle(
            "CustomBody",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=11,
        )

        project_name = document.filename or "Unbekanntes Projekt"
        report_date = datetime.now().strftime("%d.%m.%Y")

        story: list[object] = []
        story.append(Paragraph("VOB-Check Prüfbericht", title_style))
        story.append(Spacer(1, 0.3 * cm))
        story.append(Paragraph(f"Datum: {report_date}", body_style))
        story.append(Paragraph(f"Projekt: {project_name}", body_style))
        story.append(Spacer(1, 0.6 * cm))

        table_data = [
            ["OZ", "Beschreibung", "Abweichung", "Status", "Grund"],
        ]
        for row, _ in comparison_rows:
            wrapped_row = [Paragraph(str(cell), body_style) for cell in row]
            table_data.append(wrapped_row)

        comparison_table = Table(table_data, colWidths=[1.2 * cm, 4.5 * cm, 2.2 * cm, 1.8 * cm, 8.0 * cm])
        comparison_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2F3A4A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 9),
                    ("FONTSIZE", (0, 1), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ALIGN", (2, 1), (2, -1), "RIGHT"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F9FA")]),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )

        for row_index, (_, status_color) in enumerate(comparison_rows, start=1):
            comparison_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (3, row_index), (3, row_index), colors.HexColor(status_color)),
                        ("TEXTCOLOR", (3, row_index), (3, row_index), colors.white),
                        ("FONTNAME", (3, row_index), (3, row_index), "Helvetica-Bold"),
                    ]
                )
            )

        story.append(Spacer(1, 0.5 * cm))
        story.append(Paragraph("Vergleiche", heading_style))
        story.append(comparison_table)

        summary_data = [["Status", "Anzahl"], ["OK", str(summary_counts["OK"])], ["Gelb", str(summary_counts["Gelb"])], ["Rot", str(summary_counts["Rot"])]]
        summary_table = Table(summary_data, colWidths=[3 * cm, 2.2 * cm])
        summary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2F3A4A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F9FA"), colors.white, colors.HexColor("#F8F9FA")]),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                ]
            )
        )
        story.append(Spacer(1, 0.5 * cm))
        story.append(Paragraph("Zusammenfassung", heading_style))
        story.append(summary_table)

        story.append(Spacer(1, 0.6 * cm))
        story.append(Paragraph("VOB/B-Verstöße", heading_style))
        if violations:
            violation_rows = [["Regel", "Paragraph", "Schweregrad", "Grund"]]
            for violation in violations:
                violation_rows.append(
                    [
                        self._clean_text(violation.rule_id),
                        self._clean_text(violation.paragraph or "-"),
                        self._clean_text(violation.severity or "-"),
                        self._clean_text(violation.reason or "-"),
                    ]
                )
            violation_table = Table(violation_rows, colWidths=[2.3 * cm, 2.0 * cm, 2.6 * cm, 8.8 * cm])
            violation_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2F3A4A")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, 0), 9),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F9FA")]),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ]
                )
            )
            story.append(violation_table)
        else:
            story.append(Paragraph("Keine VOB/B-Verstöße erkannt.", body_style))

        story.append(Spacer(1, 1.2 * cm))
        story.append(
            Paragraph(
                "Unterschrift: ________________________________    Datum: ____________________",
                body_style,
            )
        )

        buffer = BytesIO()
        document_template = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=1.2 * cm,
            leftMargin=1.2 * cm,
            topMargin=1.2 * cm,
            bottomMargin=1.5 * cm,
        )

        def footer(canvas, doc):
            canvas.saveState()
            canvas.setFont("Helvetica", 8)
            canvas.drawRightString(19.5 * cm, 0.7 * cm, f"Seite {doc.page}")
            canvas.restoreState()

        document_template.build(story, onFirstPage=footer, onLaterPages=footer)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        return pdf_bytes

    def _status_details(self, status: str) -> tuple[str, str]:
        normalized_status = (status or "").strip().lower()
        if normalized_status == "gruen":
            return "OK", "#4CAF50"
        if normalized_status == "gelb":
            return "Gelb", "#FFC107"
        if normalized_status == "rot":
            return "Rot", "#F44336"
        return "Unbekannt", "#9E9E9E"

    def _format_deviation(self, comparison: ComparisonResult) -> str:
        if comparison.deviation_value is None:
            return comparison.deviation_type or "-"
        return f"{comparison.deviation_type}: {comparison.deviation_value:g}"

    def _clean_text(self, value: str) -> str:
        if value is None:
            return "-"
        value = str(value).replace("\n", " ").strip()
        return value if value else "-"
