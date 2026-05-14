import csv
import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from interfaces.file_service_interface import FileServiceInterface


class FileService(FileServiceInterface):
    def __init__(self, base_directory):
        self.base_directory = Path(base_directory)
        self.base_directory.mkdir(parents=True, exist_ok=True)

    def save_inventory_backup(self, products):
        backup_path = self.base_directory / "inventory_backup.json"
        product_data = [asdict(product) for product in products]
        backup_path.write_text(
            json.dumps(product_data, indent=2),
            encoding="utf-8",
        )
        return backup_path

    def export_csv(self, file_path, rows, fieldnames):
        report_path = self._resolve_export_path(file_path)
        report_path.parent.mkdir(parents=True, exist_ok=True)

        with report_path.open("w", newline="", encoding="utf-8") as report_file:
            writer = csv.DictWriter(report_file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

        return report_path

    def export_pdf(self, file_path, title, rows, fieldnames, column_labels):
        reportlab_modules = self._load_reportlab_modules()
        colors = reportlab_modules["colors"]
        landscape = reportlab_modules["landscape"]
        letter = reportlab_modules["letter"]
        get_sample_style_sheet = reportlab_modules["get_sample_style_sheet"]
        paragraph = reportlab_modules["paragraph"]
        paragraph_style = reportlab_modules["paragraph_style"]
        simple_doc_template = reportlab_modules["simple_doc_template"]
        spacer = reportlab_modules["spacer"]
        table = reportlab_modules["table"]
        table_style = reportlab_modules["table_style"]
        ta_center = reportlab_modules["ta_center"]
        ta_right = reportlab_modules["ta_right"]
        report_path = self._resolve_export_path(file_path)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        styles = get_sample_style_sheet()
        generated_at = datetime.now().strftime("%B %d, %Y at %I:%M %p").replace(" 0", " ")
        page_size = landscape(letter)
        document = simple_doc_template(
            str(report_path),
            pagesize=page_size,
            rightMargin=36,
            leftMargin=36,
            topMargin=42,
            bottomMargin=44,
            title=title,
            author="HappyPaws Pet Shop",
        )

        title_style = paragraph_style(
            "ReportTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#111827"),
            spaceAfter=4,
        )
        brand_style = paragraph_style(
            "ReportBrand",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=12,
            textColor=colors.HexColor("#2563eb"),
        )
        meta_style = paragraph_style(
            "ReportMeta",
            parent=styles["Normal"],
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor("#4b5563"),
        )
        header_cell_style = paragraph_style(
            "ReportHeaderCell",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.8,
            leading=9.5,
            textColor=colors.white,
            alignment=ta_center,
        )
        body_cell_style = paragraph_style(
            "ReportBodyCell",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=7.4,
            leading=9.2,
            textColor=colors.HexColor("#111827"),
        )
        numeric_cell_style = paragraph_style(
            "ReportNumericCell",
            parent=body_cell_style,
            alignment=ta_right,
        )

        table_data = [
            [paragraph(escape(str(label)), header_cell_style) for label in column_labels]
        ]

        for row in rows:
            table_data.append(
                [
                    paragraph(
                        escape(self._format_pdf_cell(fieldname, row[fieldname])),
                        numeric_cell_style if self._is_numeric_report_field(fieldname) else body_cell_style,
                    )
                    for fieldname in fieldnames
                ]
            )

        if len(table_data) == 1:
            table_data.append(
                [paragraph("No records available", body_cell_style)]
                + [paragraph("", body_cell_style) for _ in fieldnames[1:]]
            )

        report_table = table(
            table_data,
            colWidths=self._get_pdf_column_widths(fieldnames, document.width),
            repeatRows=1,
            hAlign="LEFT",
        )
        report_table.setStyle(
            table_style(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3a36")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("LINEBELOW", (0, 0), (-1, 0), 1, colors.HexColor("#d6b46f")),
                    ("LINEBELOW", (0, 1), (-1, -1), 0.25, colors.HexColor("#e5e7eb")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ]
            )
        )
        summary_table = table(
            [
                [
                    paragraph(f"<b>Generated:</b> {generated_at}", meta_style),
                    paragraph(f"<b>Total records:</b> {len(rows)}", meta_style),
                ]
            ],
            colWidths=[document.width * 0.62, document.width * 0.38],
        )
        summary_table.setStyle(
            table_style(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                    ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#dbe3ea")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        document.build(
            [
                paragraph("HappyPaws Pet Shop", brand_style),
                paragraph(title, title_style),
                summary_table,
                spacer(1, 14),
                report_table,
            ],
            onFirstPage=self._draw_pdf_footer,
            onLaterPages=self._draw_pdf_footer,
        )
        return report_path

    def _resolve_export_path(self, file_path):
        report_path = Path(file_path)
        if report_path.is_absolute():
            return report_path
        return self.base_directory / report_path

    def _format_cell(self, value):
        if isinstance(value, float):
            return f"{value:.2f}"

        return str(value)

    def _format_pdf_cell(self, fieldname, value):
        if self._is_money_report_field(fieldname):
            return f"PHP {float(value):,.2f}"

        return self._format_cell(value)

    def _get_pdf_column_widths(self, fieldnames, available_width):
        preferred_weights_by_field = {
            "order_id": 1.0,
            "customer_name": 1.15,
            "customer_email": 1.55,
            "ordered_at": 1.2,
            "items_ordered": 2.35,
            "email_status": 0.95,
            "total_amount": 0.85,
            "product_id": 1.15,
            "product_name": 2.4,
            "price": 0.75,
            "quantity_on_hand": 0.85,
            "quantity_sold": 0.7,
            "inventory_value": 1.05,
        }
        weights = [preferred_weights_by_field.get(fieldname, 1.0) for fieldname in fieldnames]
        total_weight = sum(weights)
        return [available_width * weight / total_weight for weight in weights]

    def _is_numeric_report_field(self, fieldname):
        return fieldname in {
            "price",
            "quantity_on_hand",
            "quantity_sold",
            "inventory_value",
            "total_amount",
        }

    def _is_money_report_field(self, fieldname):
        return fieldname in {
            "price",
            "inventory_value",
            "total_amount",
        }

    def _draw_pdf_footer(self, canvas, document):
        canvas.saveState()
        canvas.setStrokeColorRGB(0.86, 0.88, 0.90)
        canvas.line(document.leftMargin, 30, document.pagesize[0] - document.rightMargin, 30)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColorRGB(0.35, 0.39, 0.45)
        canvas.drawString(document.leftMargin, 18, "HappyPaws Pet Shop")
        canvas.drawRightString(
            document.pagesize[0] - document.rightMargin,
            18,
            f"Page {document.page}",
        )
        canvas.restoreState()

    def _load_reportlab_modules(self):
        try:
            from reportlab.lib import colors
            from reportlab.lib.enums import TA_CENTER, TA_RIGHT
            from reportlab.lib.pagesizes import landscape, letter
            from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
            from reportlab.platypus import (
                Paragraph,
                SimpleDocTemplate,
                Spacer,
                Table,
                TableStyle,
            )
        except ModuleNotFoundError as error:
            if error.name != "reportlab":
                raise

            raise RuntimeError(
                "ReportLab is required for PDF export. Run: python -m pip install -r requirements.txt"
            )

        return {
            "colors": colors,
            "landscape": landscape,
            "letter": letter,
            "get_sample_style_sheet": getSampleStyleSheet,
            "paragraph": Paragraph,
            "paragraph_style": ParagraphStyle,
            "simple_doc_template": SimpleDocTemplate,
            "spacer": Spacer,
            "table": Table,
            "table_style": TableStyle,
            "ta_center": TA_CENTER,
            "ta_right": TA_RIGHT,
        }
