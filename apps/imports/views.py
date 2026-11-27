"""
Views for Kaveri Foods ERP Universal Data Import Center.
Implements the 6-step import pipeline, template downloads, error reports, and rollbacks.
"""

import os
from functools import wraps
from typing import Any

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required

User = get_user_model()
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.core.events import publish_erp_event
from apps.imports.forms import (
    ColumnMappingForm,
    DuplicatePolicyForm,
    ImportFileUploadForm,
)
from apps.imports.models import ImportJob
from apps.imports.registry import ImportRegistry
from apps.imports.services import (
    ColumnAutoMatcher,
    ErrorReportGenerator,
    SpreadsheetReader,
    TemplateGenerator,
)


def import_permission_required(view_func):
    """
    Requires authentication and checks role-based permissions (admin_desk, owner, superuser).
    """

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        user = request.user
        if user.is_superuser:
            return view_func(request, *args, **kwargs)
        groups = set(user.groups.values_list("name", flat=True))
        if any(role in groups for role in ("admin_desk", "owner")):
            return view_func(request, *args, **kwargs)
        raise PermissionDenied(
            "Access Denied: Only Factory Admin and Owner roles have authorization to access the Data Import Center."
        )

    return _wrapped


# ==============================================================================
# 1. Import Center Dashboard
# ==============================================================================


@import_permission_required
@require_GET
def import_dashboard_view(request):
    """
    Main landing dashboard: previous import history, active/upcoming categories, and KPIs.
    """
    history_jobs = ImportJob.objects.select_related("user").order_by("-created_at")[:50]

    total_jobs = ImportJob.objects.count()
    completed_jobs = ImportJob.objects.filter(status=ImportJob.STATUS_COMPLETED).count()
    failed_jobs = ImportJob.objects.filter(status=ImportJob.STATUS_FAILED).count()

    # Calculate total successful rows
    total_imported_rows = sum(
        ImportJob.objects.filter(status=ImportJob.STATUS_COMPLETED).values_list(
            "successful_rows", flat=True
        )
    )

    active_categories = ImportRegistry.get_active_categories()
    upcoming_categories = ImportRegistry.get_upcoming_categories()

    return render(
        request,
        "imports/dashboard.html",
        {
            "history_jobs": history_jobs,
            "total_jobs": total_jobs,
            "completed_jobs": completed_jobs,
            "failed_jobs": failed_jobs,
            "total_imported_rows": total_imported_rows,
            "active_categories": active_categories,
            "upcoming_categories": upcoming_categories,
            "active_nav": "imports",
        },
    )


# ==============================================================================
# 2. Step 1: Upload File & Select Category
# ==============================================================================


@import_permission_required
@require_http_methods(["GET", "POST"])
def import_upload_view(request):
    """
    Step 1: Select category, inspect file, and upload to storage.
    """
    if request.method == "POST":
        form = ImportFileUploadForm(request.POST, request.FILES)
        if form.is_valid():
            category_id = form.cleaned_data["category"]
            uploaded_file = form.cleaned_data["file"]
            detected_format = getattr(form, "detected_format", "xlsx")

            category_cls = ImportRegistry.get_category(category_id)
            if not category_cls or not category_cls.is_active:
                messages.error(
                    request,
                    f"Selected category '{category_id}' is not yet active in this ERP phase.",
                )
                return redirect("imports:upload")

            # Secure file destination under media/imports/
            imports_dir = os.path.join(settings.MEDIA_ROOT, "imports")
            os.makedirs(imports_dir, exist_ok=True)

            job = ImportJob(
                category=category_id,
                original_filename=uploaded_file.name,
                file_format=detected_format,
                user=request.user,
                status=ImportJob.STATUS_PENDING,
            )
            safe_name = f"{job.job_uuid}_{os.path.basename(uploaded_file.name)}"
            dest_path = os.path.join(imports_dir, safe_name)

            with open(dest_path, "wb") as f:
                f.writelines(uploaded_file.chunks())

            job.file_path = dest_path
            job.save()

            return redirect("imports:mapping", job_uuid=job.job_uuid)
    else:
        initial_cat = request.GET.get("category", "users")
        form = ImportFileUploadForm(initial={"category": initial_cat})

    active_categories = ImportRegistry.get_active_categories()
    upcoming_categories = ImportRegistry.get_upcoming_categories()

    return render(
        request,
        "imports/upload.html",
        {
            "form": form,
            "active_categories": active_categories,
            "upcoming_categories": upcoming_categories,
            "active_nav": "imports",
        },
    )


# ==============================================================================
# 3. Step 2: Worksheet & Column Mapping
# ==============================================================================


@import_permission_required
@require_http_methods(["GET", "POST"])
def import_mapping_view(request, job_uuid):
    """
    Step 2: Select worksheet (for multi-sheet .xlsx) and verify/edit column mapping.
    """
    job = get_object_or_404(ImportJob, job_uuid=job_uuid)
    category_cls = ImportRegistry.get_category(job.category)
    if not category_cls:
        raise Http404("Category not found")

    sheets = SpreadsheetReader.get_worksheets(job.file_path, job.file_format)
    selected_sheet = (
        request.GET.get("sheet")
        or request.POST.get("selected_sheet")
        or (sheets[0] if sheets else "")
    )

    detected_headers = SpreadsheetReader.get_headers(
        job.file_path, job.file_format, sheet_name=selected_sheet
    )

    if not detected_headers:
        messages.error(
            request,
            f"No header columns detected in worksheet '{selected_sheet}'. Please verify file contents.",
        )

    # Perform auto-matching
    pre_matched = ColumnAutoMatcher.match_columns(detected_headers, category_cls)

    if request.method == "POST":
        form = ColumnMappingForm(
            category_cls=category_cls,
            detected_headers=detected_headers,
            pre_matched=pre_matched,
            data=request.POST,
        )
        if form.is_valid():
            mapping: dict[str, str] = {}
            for f in category_cls.fields:
                val = form.cleaned_data.get(f.name, "")
                if val:
                    mapping[f.name] = val

            # Check that all required fields are mapped
            required_unmapped = [
                f.label for f in category_cls.fields if f.required and not mapping.get(f.name)
            ]
            if required_unmapped:
                messages.error(
                    request,
                    f"Required columns cannot remain unmapped: {', '.join(required_unmapped)}",
                )
            else:
                job.column_mapping = mapping
                job.selected_sheet = selected_sheet

                # Perform Validation on Rows
                mapped_rows = SpreadsheetReader.get_rows_with_headers(
                    file_path=job.file_path,
                    file_format=job.file_format,
                    column_mapping=mapping,
                    sheet_name=selected_sheet,
                )

                if not mapped_rows:
                    messages.error(
                        request,
                        "Uploaded spreadsheet contains no data rows below the header row.",
                    )
                    return redirect("imports:mapping", job_uuid=job.job_uuid)

                # Collect existing DB keys for duplicate check
                existing_keys = set(
                    User.objects.values_list("username", flat=True)
                )
                existing_keys_lower = {k.lower() for k in existing_keys if k}

                seen_file_keys: set[str] = set()
                all_errors: list[dict[str, Any]] = []
                valid_count = 0
                duplicate_count = 0
                preview_rows: list[dict[str, Any]] = []

                for row_idx, row_dict in mapped_rows:
                    is_valid, row_errors, is_dup = category_cls.validate_row(
                        row_dict=row_dict,
                        row_number=row_idx,
                        existing_keys=existing_keys_lower,
                        seen_file_keys=seen_file_keys,
                    )
                    if is_dup:
                        duplicate_count += 1
                    if is_valid:
                        valid_count += 1
                    else:
                        for err in row_errors:
                            all_errors.append(
                                {
                                    "row_number": err.row_number,
                                    "column_name": err.column_name,
                                    "invalid_value": str(err.invalid_value),
                                    "reason": err.reason,
                                    "suggested_correction": err.suggested_correction,
                                }
                            )

                    # Keep a sample of preview rows (up to first 50 rows)
                    if len(preview_rows) < 50:
                        preview_rows.append(
                            {
                                "row_number": row_idx,
                                "data": row_dict,
                                "is_valid": is_valid,
                                "is_duplicate": is_dup,
                                "error_count": len(row_errors),
                            }
                        )

                job.total_rows = len(mapped_rows)
                job.error_details = all_errors
                job.validation_summary = {
                    "valid_count": valid_count,
                    "invalid_count": len(mapped_rows) - valid_count,
                    "duplicate_count": duplicate_count,
                    "error_count": len(all_errors),
                    "preview_rows": preview_rows,
                }
                job.status = ImportJob.STATUS_VALIDATED
                job.save()

                return redirect("imports:preview", job_uuid=job.job_uuid)
    else:
        form = ColumnMappingForm(
            category_cls=category_cls,
            detected_headers=detected_headers,
            pre_matched=pre_matched,
        )

    return render(
        request,
        "imports/mapping.html",
        {
            "job": job,
            "category": category_cls,
            "sheets": sheets,
            "selected_sheet": selected_sheet,
            "detected_headers": detected_headers,
            "form": form,
            "active_nav": "imports",
        },
    )


# ==============================================================================
# 4. Step 3 & 4: Preview, Validation & Duplicate Policy
# ==============================================================================


@import_permission_required
@require_http_methods(["GET", "POST"])
def import_preview_view(request, job_uuid):
    """
    Step 3 & 4: Preview valid/invalid/duplicate rows and select duplicate policy.
    """
    job = get_object_or_404(ImportJob, job_uuid=job_uuid)
    category_cls = ImportRegistry.get_category(job.category)
    if not category_cls:
        raise Http404("Category not found")

    summary = job.validation_summary or {}
    preview_rows = summary.get("preview_rows", [])
    errors = job.error_details or []

    if request.method == "POST":
        form = DuplicatePolicyForm(request.POST)
        if form.is_valid():
            policy = form.cleaned_data["duplicate_policy"]
            job.duplicate_policy = policy
            job.save(update_fields=["duplicate_policy"])
            return redirect("imports:execute", job_uuid=job.job_uuid)
    else:
        form = DuplicatePolicyForm(initial={"duplicate_policy": job.duplicate_policy})

    return render(
        request,
        "imports/preview.html",
        {
            "job": job,
            "category": category_cls,
            "summary": summary,
            "preview_rows": preview_rows,
            "errors": errors[:100],  # Show up to first 100 errors in table
            "form": form,
            "active_nav": "imports",
        },
    )


# ==============================================================================
# 5. Step 5: Execute Import
# ==============================================================================


@import_permission_required
@require_POST
def import_execute_view(request, job_uuid):
    """
    Step 5: Perform transactional batch import and update statistics.
    """
    job = get_object_or_404(ImportJob, job_uuid=job_uuid)
    category_cls = ImportRegistry.get_category(job.category)
    if not category_cls:
        raise Http404("Category not found")

    if job.status in (ImportJob.STATUS_COMPLETED, ImportJob.STATUS_PROCESSING):
        messages.warning(request, "This import job has already been executed.")
        return redirect("imports:report", job_uuid=job.job_uuid)

    job.status = ImportJob.STATUS_PROCESSING
    job.save(update_fields=["status"])

    # Read rows using saved mapping
    mapped_rows = SpreadsheetReader.get_rows_with_headers(
        file_path=job.file_path,
        file_format=job.file_format,
        column_mapping=job.column_mapping,
        sheet_name=job.selected_sheet,
    )

    # Filter to only valid rows
    existing_keys = set(User.objects.values_list("username", flat=True))
    existing_keys_lower = {k.lower() for k in existing_keys if k}
    seen_file_keys: set[str] = set()

    valid_rows_to_import: list[dict[str, Any]] = []
    failed_count = 0

    for row_idx, row_dict in mapped_rows:
        is_valid, _, _ = category_cls.validate_row(
            row_dict=row_dict,
            row_number=row_idx,
            existing_keys=existing_keys_lower,
            seen_file_keys=seen_file_keys,
        )
        if is_valid:
            valid_rows_to_import.append(row_dict)
        else:
            failed_count += 1

    try:
        success_count, skipped_count, imported_pks = category_cls.execute_import(
            valid_rows=valid_rows_to_import,
            duplicate_policy=job.duplicate_policy,
            user=request.user,
        )

        job.successful_rows = success_count
        job.skipped_rows = skipped_count
        job.failed_rows = failed_count
        job.imported_record_ids = imported_pks
        job.status = ImportJob.STATUS_COMPLETED
        job.completed_at = timezone.now()
        job.can_rollback = bool(imported_pks)
        job.save()

        publish_erp_event(
            module="import",
            action="import_complete",
            record_id=str(job.job_uuid),
            extra={
                "category": job.category,
                "successful_rows": job.successful_rows,
                "skipped_rows": job.skipped_rows,
                "failed_rows": job.failed_rows,
            },
        )
        if job.category in ("products", "product"):
            publish_erp_event(
                module="product",
                action="batch_update",
                record_id=str(job.job_uuid),
                extra={"count": job.successful_rows},
            )

        messages.success(
            request,
            f"Successfully processed import: {success_count} rows imported, {skipped_count} skipped, {failed_count} failed.",
        )
    except Exception as exc:  # noqa: BLE001
        job.status = ImportJob.STATUS_FAILED
        job.completed_at = timezone.now()
        job.save()
        messages.error(request, f"Import transaction failed and was rolled back: {exc}")

    return redirect("imports:report", job_uuid=job.job_uuid)


# ==============================================================================
# 6. Step 6: Final Execution Summary & Report
# ==============================================================================


@import_permission_required
@require_GET
def import_report_view(request, job_uuid):
    """
    Step 6: Displays final execution statistics, error download, and rollback options.
    """
    job = get_object_or_404(ImportJob, job_uuid=job_uuid)
    category_cls = ImportRegistry.get_category(job.category)

    return render(
        request,
        "imports/report.html",
        {
            "job": job,
            "category": category_cls,
            "active_nav": "imports",
        },
    )


# ==============================================================================
# 7. Template Downloads (.xlsx & .csv)
# ==============================================================================


@import_permission_required
@require_GET
def download_excel_template_view(request, category_id):
    """
    Generates and serves downloadable formatted Excel template with instructions worksheet.
    """
    category_cls = ImportRegistry.get_category(category_id)
    if not category_cls:
        raise Http404("Category not found")

    excel_bytes = TemplateGenerator.generate_excel_template(category_cls)
    filename = f"kaveri_{category_id}_template.xlsx"

    response = HttpResponse(
        excel_bytes,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@import_permission_required
@require_GET
def download_csv_template_view(request, category_id):
    """
    Generates and serves downloadable CSV template.
    """
    category_cls = ImportRegistry.get_category(category_id)
    if not category_cls:
        raise Http404("Category not found")

    csv_text = TemplateGenerator.generate_csv_template(category_cls)
    filename = f"kaveri_{category_id}_template.csv"

    response = HttpResponse(csv_text, content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


# ==============================================================================
# 8. Error Report Download & Rollback
# ==============================================================================


@import_permission_required
@require_GET
def download_error_report_view(request, job_uuid):
    """
    Generates downloadable Excel error report with row numbers, error reasons, and suggestions.
    """
    job = get_object_or_404(ImportJob, job_uuid=job_uuid)
    category_cls = ImportRegistry.get_category(job.category)
    category_name = category_cls.name if category_cls else job.category

    if not job.error_details:
        messages.info(request, "No errors recorded for this import job.")
        return redirect("imports:report", job_uuid=job.job_uuid)

    excel_bytes = ErrorReportGenerator.generate_error_excel(
        category_name=category_name,
        error_details=job.error_details,
    )
    filename = f"kaveri_import_errors_{job.job_uuid}.xlsx"

    response = HttpResponse(
        excel_bytes,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@import_permission_required
@require_POST
def import_rollback_view(request, job_uuid):
    """
    Safely rolls back records created by this import job.
    """
    job = get_object_or_404(ImportJob, job_uuid=job_uuid)
    category_cls = ImportRegistry.get_category(job.category)

    if not job.can_rollback or job.status != ImportJob.STATUS_COMPLETED:
        messages.error(
            request, "This import job cannot be rolled back or is not completed."
        )
        return redirect("imports:report", job_uuid=job.job_uuid)

    if not job.imported_record_ids:
        messages.warning(request, "No records were recorded for rollback.")
        return redirect("imports:report", job_uuid=job.job_uuid)

    try:
        deleted_count = category_cls.rollback(job.imported_record_ids)
        job.status = ImportJob.STATUS_ROLLED_BACK
        job.can_rollback = False
        job.save()

        publish_erp_event(
            module="import",
            action="rollback",
            record_id=str(job.job_uuid),
            extra={"category": job.category, "deleted_count": deleted_count},
        )
        if job.category in ("products", "product"):
            publish_erp_event(
                module="product",
                action="batch_update",
                record_id="rollback",
                extra={"count": deleted_count, "rollback": True},
            )

        messages.success(
            request,
            f"Rollback successful: {deleted_count} imported record(s) were safely removed.",
        )
    except Exception as exc:  # noqa: BLE001
        messages.error(request, f"Rollback failed: {exc}")

    return redirect("imports:dashboard")
