"""
Business services, pricing resolution, unit conversions, export engine, and audit logging for Master Data.
"""

import csv
import io
from decimal import Decimal

import openpyxl
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from apps.core.money import rate
from apps.imports.services import sanitize_cell_value
from apps.masters.models import (
    MasterAuditLog,
    Product,
    ProductPrice,
    Unit,
    UnitConversion,
)


def get_client_ip(request) -> str:
    """Extracts client IP address safely from Django request."""
    if not request:
        return ""
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


def log_master_event(
    user,
    action: str,
    module: str,
    record_id: str,
    record_name: str,
    changes: dict | None = None,
    request=None,
) -> MasterAuditLog:
    """
    Creates an immutable audit log entry for master data actions.
    """
    ip = get_client_ip(request) if request else ""
    return MasterAuditLog.objects.create(
        user=user if user and user.is_authenticated else None,
        action=action,
        module=module,
        record_id=str(record_id),
        record_name=str(record_name)[:255],
        changes=changes or {},
        ip_address=ip or None,
    )


def resolve_product_price(
    product: Product,
    customer=None,
    price_tier: str | None = None,
    as_of_date=None,
) -> Decimal:
    """
    Resolves the applicable selling price rate (excluding GST) for a product.
    Hierarchy:
    1. Customer-specific price override
    2. Customer price tier rate
    3. Active standard selling price from ProductPrice rules
    4. Base product standard_price
    """
    date = as_of_date or timezone.now().date()
    tier = price_tier or (customer.price_tier if customer else None)

    # 1. Customer-specific price override
    if customer:
        cust_rule = (
            ProductPrice.objects.filter(
                product=product,
                price_type="customer_specific",
                customer=customer,
                is_active=True,
                effective_from__lte=date,
            )
            .filter(Q(effective_to__isnull=True) | Q(effective_to__gte=date))
            .order_by("-effective_from")
            .first()
        )
        if cust_rule:
            return rate(cust_rule.rate)

    # 2. Customer price tier rate
    if tier:
        tier_rule = (
            ProductPrice.objects.filter(
                product=product,
                price_type="price_tier",
                price_tier=tier,
                is_active=True,
                effective_from__lte=date,
            )
            .filter(Q(effective_to__isnull=True) | Q(effective_to__gte=date))
            .order_by("-effective_from")
            .first()
        )
        if tier_rule:
            return rate(tier_rule.rate)

    # 3. Standard selling price rule
    std_rule = (
        ProductPrice.objects.filter(
            product=product,
            price_type="standard_selling",
            is_active=True,
            effective_from__lte=date,
        )
        .filter(Q(effective_to__isnull=True) | Q(effective_to__gte=date))
        .order_by("-effective_from")
        .first()
    )
    if std_rule:
        return rate(std_rule.rate)

    # 4. Fallback to product.standard_price
    return rate(product.standard_price)


def convert_units(amount: Decimal, from_unit: Unit, to_unit: Unit) -> Decimal:
    """
    Converts quantity between two units using defined conversion rules.
    Raises ValidationError if units belong to different physical dimensions without an explicit rule.
    """
    if from_unit.pk == to_unit.pk or from_unit.code.upper() == to_unit.code.upper():
        return amount

    # Check direct conversion
    direct = UnitConversion.objects.filter(
        from_unit=from_unit,
        to_unit=to_unit,
        is_active=True,
    ).first()
    if direct:
        return amount * direct.conversion_factor

    # Check inverse conversion
    inverse = UnitConversion.objects.filter(
        from_unit=to_unit,
        to_unit=from_unit,
        is_active=True,
    ).first()
    if inverse:
        return amount / inverse.conversion_factor

    # Check physical dimension compatibility
    if from_unit.measurement_type != to_unit.measurement_type:
        raise ValidationError(
            f"Cannot convert between different physical dimensions: "
            f"{from_unit.code} ({from_unit.get_measurement_type_display()}) and "
            f"{to_unit.code} ({to_unit.get_measurement_type_display()}) without a density rule."
        )

    raise ValidationError(
        f"No active conversion rule found between {from_unit.code} and {to_unit.code}."
    )


# ==============================================================================
# Excel and CSV Export Engines
# ==============================================================================


def export_queryset_to_excel(
    title: str,
    headers: list[str],
    rows: list[list[any]],
    user=None,
) -> bytes:
    """
    Generates a professionally formatted Excel workbook (.xlsx) for master data.
    Sanitizes values against formula injection (CWE-1236).
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = title[:31]
    ws.views.sheetView[0].showGridLines = True

    # Styling definitions
    header_fill = PatternFill(start_color="164E3B", end_color="164E3B", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    data_font = Font(name="Calibri", size=10)
    meta_font = Font(name="Calibri", size=9, italic=True, color="6B7280")
    border_side = Side(border_style="thin", color="E5E7EB")
    cell_border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)

    # 1. Title Banner
    ws.append([f"Kaveri Foods ERP — {title.upper()}"])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    title_cell = ws.cell(row=1, column=1)
    title_cell.font = Font(name="Calibri", size=13, bold=True, color="164E3B")
    title_cell.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 24

    # 2. Metadata Subtitle
    now_str = timezone.now().strftime("%d-%b-%Y %I:%M %p")
    uname = user.username if user and user.is_authenticated else "System"
    ws.append([f"Exported By: {uname}  |  Generated At: {now_str}  |  Total Records: {len(rows)}"])
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(headers))
    meta_cell = ws.cell(row=2, column=1)
    meta_cell.font = meta_font
    ws.row_dimensions[2].height = 18

    ws.append([])  # Spacer row

    # 3. Table Header Row (Row 4)
    ws.append(headers)
    ws.row_dimensions[4].height = 24
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=4, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    # 4. Data Rows
    for row_data in rows:
        sanitized_row = [sanitize_cell_value(val) for val in row_data]
        ws.append(sanitized_row)
        current_row = ws.max_row
        ws.row_dimensions[current_row].height = 20
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=current_row, column=col_idx)
            cell.font = data_font
            cell.border = cell_border
            if isinstance(cell.value, (int, Decimal)):
                cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

    # 5. Auto-fit column widths
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            # Skip title and meta rows when calculating column width
            if cell.row in [1, 2, 3]:
                continue
            val_str = str(cell.value or "")
            max_len = max(max_len, len(val_str))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return stream.getvalue()


def export_queryset_to_csv(
    headers: list[str],
    rows: list[list[any]],
) -> str:
    """
    Generates CSV string with formula injection protection (CWE-1236).
    """
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([sanitize_cell_value(val) for val in row])
    return output.getvalue()
