"""
Spreadsheet processing, column auto-matching, template generation, and validation services
for Kaveri Foods ERP Universal Data Import Center.
"""

import csv
import io
import os
import re
import zipfile
from typing import Any

import openpyxl
from django.conf import settings
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from apps.imports.registry import BaseImportCategory


def sanitize_cell_value(val: Any) -> Any:
    """
    Protects against CSV / Excel Formula Injection (CSV Injection / CWE-1236).
    If a cell starts with =, +, -, @, \\t, or \\r, prepends a single quote.
    """
    if val is None:
        return ""
    s = str(val)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


class FileValidationService:
    """Validates uploaded spreadsheet size, format, extension, and content integrity."""

    ALLOWED_EXTENSIONS = (".xlsx", ".csv")

    @classmethod
    def validate_uploaded_file(cls, uploaded_file) -> tuple[bool, str, str]:
        """
        Validates file extension, size, and header magic bytes.
        Returns (is_valid, error_message, detected_format).
        """
        filename = uploaded_file.name
        ext = os.path.splitext(filename)[1].lower()

        if ext not in cls.ALLOWED_EXTENSIONS:
            return (
                False,
                f"Unsupported file format '{ext}'. Only Excel (.xlsx) and CSV (.csv) files are allowed.",
                "",
            )

        max_mb = getattr(settings, "MAX_IMPORT_FILE_SIZE_MB", 10)
        max_bytes = max_mb * 1024 * 1024
        if uploaded_file.size > max_bytes:
            return (
                False,
                f"File size ({uploaded_file.size / (1024 * 1024):.1f} MB) exceeds maximum allowed limit of {max_mb} MB.",
                "",
            )

        # Inspect magic bytes / content
        uploaded_file.seek(0)
        header_bytes = uploaded_file.read(512)
        uploaded_file.seek(0)

        if ext == ".xlsx":
            # XLSX must be a ZIP archive starting with PK\x03\x04
            if not header_bytes.startswith(b"PK\x03\x04"):
                return (
                    False,
                    "Corrupted or invalid Excel file. File header signature is not a valid XLSX container.",
                    "",
                )
            try:
                # Verify zip integrity without extracting
                uploaded_file.seek(0)
                with zipfile.ZipFile(uploaded_file, "r") as zf:
                    if zf.testzip() is not None:
                        return False, "Corrupted Excel ZIP structure.", ""
                uploaded_file.seek(0)
            except Exception as exc:  # noqa: BLE001
                return (
                    False,
                    f"Unable to read Excel workbook: {exc}",
                    "",
                )
            return True, "", "xlsx"

        elif ext == ".csv":
            try:
                # Try decoding sample
                text_sample = header_bytes.decode("utf-8-sig")
                # Ensure csv can be sniffed or read
                dialect = csv.Sniffer().sniff(text_sample)
                _ = dialect
            except Exception:  # noqa: BLE001
                # Fallback to standard utf-8 or latin-1 test
                try:
                    _ = header_bytes.decode("latin-1")
                except Exception:  # noqa: BLE001
                    return (
                        False,
                        "CSV file contains invalid or unreadable text encoding.",
                        "",
                    )
            return True, "", "csv"

        return False, "Unknown file validation failure.", ""


class SpreadsheetReader:
    """Reads Excel and CSV files safely without evaluating formulas."""

    @classmethod
    def get_worksheets(cls, file_path: str, file_format: str) -> list[str]:
        if file_format == "csv":
            return ["Default"]

        try:
            wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
            sheets = wb.sheetnames
            wb.close()
            return sheets
        except Exception:  # noqa: BLE001
            return ["Sheet1"]

    @classmethod
    def get_headers(
        cls, file_path: str, file_format: str, sheet_name: str | None = None
    ) -> list[str]:
        if file_format == "csv":
            try:
                with open(file_path, "r", encoding="utf-8-sig", errors="replace") as f:
                    reader = csv.reader(f)
                    for row in reader:
                        # Find first non-empty header row
                        headers = [str(c).strip() for c in row if str(c).strip()]
                        if headers:
                            return [str(c).strip() for c in row]
            except Exception:  # noqa: BLE001
                return []
            return []

        # Excel
        try:
            wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
            ws = (
                wb[sheet_name]
                if (sheet_name and sheet_name in wb.sheetnames)
                else wb.active
            )
            for row in ws.iter_rows(values_only=True):
                non_empty = [c for c in row if c is not None and str(c).strip()]
                if non_empty:
                    wb.close()
                    return [str(c or "").strip() for c in row]
            wb.close()
        except Exception:  # noqa: BLE001
            return []
        return []

    @classmethod
    def get_rows_with_headers(
        cls,
        file_path: str,
        file_format: str,
        column_mapping: dict[str, str],
        sheet_name: str | None = None,
    ) -> list[tuple[int, dict[str, Any]]]:
        """
        Reads data rows and maps them to canonical field names according to column_mapping.
        Returns list of tuples: (excel_row_number, mapped_row_dict).
        Skips empty rows.
        """
        mapped_rows: list[tuple[int, dict[str, Any]]] = []

        if file_format == "csv":
            with open(file_path, "r", encoding="utf-8-sig", errors="replace") as f:
                reader = csv.reader(f)
                headers: list[str] = []
                for row_idx, row in enumerate(reader, start=1):
                    if not headers:
                        if any(str(c).strip() for c in row):
                            headers = [str(c).strip() for c in row]
                        continue

                    # Check if entire row is empty
                    if not any(str(c).strip() for c in row if c is not None):
                        continue

                    raw_dict = {}
                    for col_idx, col_name in enumerate(headers):
                        val = row[col_idx] if col_idx < len(row) else ""
                        raw_dict[col_name] = str(val).strip()

                    mapped_dict = {}
                    for field_name, source_col in column_mapping.items():
                        if source_col and source_col in raw_dict:
                            mapped_dict[field_name] = raw_dict[source_col]
                        else:
                            mapped_dict[field_name] = ""

                    mapped_rows.append((row_idx, mapped_dict))

        else:
            wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
            ws = (
                wb[sheet_name]
                if (sheet_name and sheet_name in wb.sheetnames)
                else wb.active
            )
            headers = []
            for row_idx, row in enumerate(
                ws.iter_rows(values_only=True), start=1
            ):
                if not headers:
                    if any(c is not None and str(c).strip() for c in row):
                        headers = [str(c or "").strip() for c in row]
                    continue

                if not any(c is not None and str(c).strip() for c in row):
                    continue

                raw_dict = {}
                for col_idx, col_name in enumerate(headers):
                    val = row[col_idx] if col_idx < len(row) else ""
                    raw_dict[col_name] = val if val is not None else ""

                mapped_dict = {}
                for field_name, source_col in column_mapping.items():
                    if source_col and source_col in raw_dict:
                        mapped_dict[field_name] = raw_dict[source_col]
                    else:
                        mapped_dict[field_name] = ""

                mapped_rows.append((row_idx, mapped_dict))
            wb.close()

        return mapped_rows


class ColumnAutoMatcher:
    """Matches uploaded spreadsheet column headers against ERP category fields."""

    @classmethod
    def normalize_str(cls, s: str) -> str:
        return re.sub(r"[^a-z0-9]", "", str(s).lower())

    @classmethod
    def match_columns(
        cls,
        detected_headers: list[str],
        category_cls: type[BaseImportCategory],
    ) -> dict[str, str]:
        """
        Returns a dictionary mapping: {field_name: matched_detected_header or ""}.
        """
        mapping: dict[str, str] = {}
        norm_headers = {cls.normalize_str(h): h for h in detected_headers if h}

        for import_field in category_cls.fields:
            field_name = import_field.name
            matched_header = ""

            # 1. Exact match on name
            norm_name = cls.normalize_str(field_name)
            if norm_name in norm_headers:
                matched_header = norm_headers[norm_name]

            # 2. Match on label
            if not matched_header:
                norm_label = cls.normalize_str(import_field.label)
                if norm_label in norm_headers:
                    matched_header = norm_headers[norm_label]

            # 3. Match on aliases
            if not matched_header:
                for alias in import_field.aliases:
                    norm_alias = cls.normalize_str(alias)
                    if norm_alias in norm_headers:
                        matched_header = norm_headers[norm_alias]
                        break

            mapping[field_name] = matched_header

        return mapping


class TemplateGenerator:
    """Generates styled Excel (.xlsx) and CSV templates with Instructions sheets."""

    @classmethod
    def generate_excel_template(
        cls, category_cls: type[BaseImportCategory]
    ) -> bytes:
        wb = openpyxl.Workbook()

        # -------------------------------------------------------------
        # Worksheet 1: Data_Import
        # -------------------------------------------------------------
        ws_data = wb.active
        ws_data.title = "Data_Import"
        ws_data.views.sheetView[0].showGridLines = True

        # Header Styles
        fill_required = PatternFill(
            start_color="164E3B", end_color="164E3B", fill_type="solid"
        )
        fill_optional = PatternFill(
            start_color="334155", end_color="334155", fill_type="solid"
        )
        font_header = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        font_example = Font(name="Calibri", size=10, italic=True, color="475569")
        font_data = Font(name="Calibri", size=10, color="000000")
        align_header = Alignment(
            horizontal="center", vertical="center", wrap_text=True
        )
        thin_border = Border(
            left=Side(style="thin", color="CBD5E1"),
            right=Side(style="thin", color="CBD5E1"),
            top=Side(style="thin", color="CBD5E1"),
            bottom=Side(style="thin", color="CBD5E1"),
        )

        # Write Headers
        ws_data.row_dimensions[1].height = 36
        for col_idx, f in enumerate(category_cls.fields, start=1):
            cell = ws_data.cell(row=1, column=col_idx)
            req_label = " * (Required)" if f.required else " (Optional)"
            cell.value = f"{f.name}{req_label}"
            cell.font = font_header
            cell.alignment = align_header
            cell.fill = fill_required if f.required else fill_optional
            cell.border = thin_border

        # Write Example Row
        ws_data.row_dimensions[2].height = 24
        for col_idx, f in enumerate(category_cls.fields, start=1):
            cell = ws_data.cell(row=2, column=col_idx)
            val = f.example_value
            cell.value = (
                f"[EXAMPLE] {val}"
                if str(val) and not str(val).startswith("[EXAMPLE]")
                else str(val)
            )
            cell.font = font_example
            cell.border = thin_border

        # Add 3 blank data template rows
        for r_idx in range(3, 6):
            ws_data.row_dimensions[r_idx].height = 20
            for col_idx in range(1, len(category_cls.fields) + 1):
                cell = ws_data.cell(row=r_idx, column=col_idx)
                cell.font = font_data
                cell.border = thin_border

        # Auto-adjust column widths
        for col_idx, f in enumerate(category_cls.fields, start=1):
            col_letter = get_column_letter(col_idx)
            max_len = max(len(f.name) + 14, len(str(f.example_value)) + 12, 18)
            ws_data.column_dimensions[col_letter].width = min(max_len, 40)

        # -------------------------------------------------------------
        # Worksheet 2: Instructions & Constraints
        # -------------------------------------------------------------
        ws_inst = wb.create_sheet(title="Instructions")
        ws_inst.views.sheetView[0].showGridLines = True

        ws_inst.cell(row=1, column=1, value="Kaveri Foods ERP - Data Import Specifications").font = Font(
            name="Calibri", size=14, bold=True, color="164E3B"
        )
        ws_inst.cell(
            row=2, column=1, value=f"Category: {category_cls.name} ({category_cls.module_group})"
        ).font = Font(name="Calibri", size=11, bold=True, color="475569")
        ws_inst.cell(
            row=3,
            column=1,
            value="Please review the column definitions and validation rules below before uploading data.",
        ).font = Font(name="Calibri", size=10, italic=True)

        inst_headers = ["Field / Column", "Required?", "Data Type", "Allowed Values / Format", "Description & Rules"]
        ws_inst.row_dimensions[5].height = 28
        for c_idx, h_text in enumerate(inst_headers, start=1):
            cell = ws_inst.cell(row=5, column=c_idx, value=h_text)
            cell.font = font_header
            cell.fill = fill_required
            cell.alignment = align_header
            cell.border = thin_border

        for r_idx, f in enumerate(category_cls.fields, start=6):
            ws_inst.row_dimensions[r_idx].height = 24
            ws_inst.cell(row=r_idx, column=1, value=f.name).font = Font(name="Calibri", size=10, bold=True)
            ws_inst.cell(row=r_idx, column=2, value="YES" if f.required else "No").font = font_data
            ws_inst.cell(row=r_idx, column=3, value=f.field_type.upper()).font = font_data
            allowed_txt = ", ".join(f.choices) if f.choices else f"Example: {f.example_value}"
            ws_inst.cell(row=r_idx, column=4, value=allowed_txt).font = font_data
            ws_inst.cell(row=r_idx, column=5, value=f.help_text or f.label).font = font_data

            for c_idx in range(1, 6):
                ws_inst.cell(row=r_idx, column=c_idx).border = thin_border

        ws_inst.column_dimensions["A"].width = 24
        ws_inst.column_dimensions["B"].width = 14
        ws_inst.column_dimensions["C"].width = 16
        ws_inst.column_dimensions["D"].width = 34
        ws_inst.column_dimensions["E"].width = 50

        stream = io.BytesIO()
        wb.save(stream)
        stream.seek(0)
        return stream.getvalue()

    @classmethod
    def generate_csv_template(cls, category_cls: type[BaseImportCategory]) -> str:
        output = io.StringIO()
        writer = csv.writer(output)
        headers = [f.name for f in category_cls.fields]
        examples = [f"[EXAMPLE] {f.example_value}" for f in category_cls.fields]
        writer.writerow(headers)
        writer.writerow(examples)
        return output.getvalue()


class ErrorReportGenerator:
    """Generates Excel and CSV error reports with row numbers, error reasons, and suggestions."""

    @classmethod
    def generate_error_excel(
        cls,
        category_name: str,
        error_details: list[dict[str, Any]],
    ) -> bytes:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Import_Errors"
        ws.views.sheetView[0].showGridLines = True

        # Header styling
        fill_err = PatternFill(
            start_color="991B1B", end_color="991B1B", fill_type="solid"
        )
        font_header = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        font_data = Font(name="Calibri", size=10, color="000000")
        thin_border = Border(
            left=Side(style="thin", color="CBD5E1"),
            right=Side(style="thin", color="CBD5E1"),
            top=Side(style="thin", color="CBD5E1"),
            bottom=Side(style="thin", color="CBD5E1"),
        )

        headers = [
            "Row Number",
            "Column / Field",
            "Rejected Value",
            "Error Reason",
            "Suggested Correction",
        ]

        ws.row_dimensions[1].height = 28
        for c_idx, h in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=c_idx, value=h)
            cell.font = font_header
            cell.fill = fill_err
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = thin_border

        for r_idx, err in enumerate(error_details, start=2):
            ws.row_dimensions[r_idx].height = 22
            ws.cell(row=r_idx, column=1, value=err.get("row_number")).font = font_data
            ws.cell(row=r_idx, column=2, value=err.get("column_name")).font = font_data
            # Sanitize rejected value against formula injection
            safe_val = sanitize_cell_value(err.get("invalid_value", ""))
            ws.cell(row=r_idx, column=3, value=safe_val).font = font_data
            ws.cell(row=r_idx, column=4, value=err.get("reason")).font = font_data
            ws.cell(row=r_idx, column=5, value=err.get("suggested_correction")).font = font_data

            for c_idx in range(1, 6):
                ws.cell(row=r_idx, column=c_idx).border = thin_border

        ws.column_dimensions["A"].width = 14
        ws.column_dimensions["B"].width = 20
        ws.column_dimensions["C"].width = 24
        ws.column_dimensions["D"].width = 45
        ws.column_dimensions["E"].width = 45

        stream = io.BytesIO()
        wb.save(stream)
        stream.seek(0)
        return stream.getvalue()
