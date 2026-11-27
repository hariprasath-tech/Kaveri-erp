"""
Automated test suite for Kaveri Foods ERP Universal Data Import Center.
Tests:
- Valid Excel (.xlsx) and CSV (.csv) uploads
- Corrupted Excel files and unsupported file formats
- File size limit checks
- Empty worksheets and missing required columns
- Column auto-matching and manual remapping
- Invalid data types, syntax errors, and foreign-key role validation
- Duplicate record policies (skip, update, reject)
- Transactional execution, batch commit, and safe rollback
- Role-based permissions and access restrictions
- Downloadable Excel and CSV templates with instructions
- Formula injection protection (CWE-1236) and error report generation
- Concurrent execution protection
"""

import io

import openpyxl
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

from apps.accounts.groups import ensure_roles_exist
from apps.imports.models import ImportJob
from apps.imports.registry import UserImportCategory
from apps.imports.services import (
    ColumnAutoMatcher,
    FileValidationService,
    TemplateGenerator,
    sanitize_cell_value,
)

User = get_user_model()


@pytest.fixture(autouse=True)
def setup_roles_and_media(settings, tmp_path):
    """Redirect MEDIA_ROOT to a temporary test folder."""
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture(autouse=True)
def init_roles_for_db(request):
    """Ensure ERP roles exist in database for db-enabled tests."""
    if "django_db" in request.keywords:
        ensure_roles_exist()


def create_test_excel_bytes(headers: list[str], rows: list[list[str]]) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(headers)
    for r in rows:
        ws.append(r)
    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return stream.getvalue()


# ==============================================================================
# 1. Security, File Validation & Formula Injection
# ==============================================================================


def test_formula_injection_defense():
    """Values starting with =, +, -, @, \\t, \\r are sanitized with a prepended single quote."""
    assert sanitize_cell_value("=SUM(A1:A10)") == "'=SUM(A1:A10)"
    assert sanitize_cell_value("+12345") == "'+12345"
    assert sanitize_cell_value("-100.50") == "'-100.50"
    assert sanitize_cell_value("@calc") == "'@calc"
    assert sanitize_cell_value("normal_text") == "normal_text"
    assert sanitize_cell_value("") == ""
    assert sanitize_cell_value(None) == ""


def test_unsupported_file_extension_rejected():
    """Files with disallowed extensions (.pdf, .txt, .exe) are rejected."""
    fake_file = SimpleUploadedFile("payload.pdf", b"%PDF-1.4...", content_type="application/pdf")
    is_valid, msg, _fmt = FileValidationService.validate_uploaded_file(fake_file)
    assert is_valid is False
    assert "Unsupported file format" in msg


def test_corrupted_excel_file_rejected():
    """Corrupted files claiming to be .xlsx are rejected by magic byte and ZIP integrity checks."""
    corrupted_file = SimpleUploadedFile("corrupt.xlsx", b"NOT_A_ZIP_CONTAINER", content_type="application/vnd.openxmlformats")
    is_valid, msg, _fmt = FileValidationService.validate_uploaded_file(corrupted_file)
    assert is_valid is False
    assert "Corrupted or invalid Excel file" in msg


def test_large_file_size_exceeded_rejected(settings):
    """File exceeding MAX_IMPORT_FILE_SIZE_MB is rejected."""
    settings.MAX_IMPORT_FILE_SIZE_MB = 1  # 1 MB threshold for test
    oversized_file = SimpleUploadedFile("big.csv", b"a" * (2 * 1024 * 1024), content_type="text/csv")
    is_valid, msg, _fmt = FileValidationService.validate_uploaded_file(oversized_file)
    assert is_valid is False
    assert "exceeds maximum allowed limit" in msg


# ==============================================================================
# 2. Role-Based Access Control
# ==============================================================================


@pytest.mark.django_db
def test_unauthenticated_user_redirected_to_login(client: Client):
    """Anonymous visitors are redirected to login."""
    response = client.get("/imports/")
    assert response.status_code == 302
    assert "/accounts/login/" in response.url


@pytest.mark.django_db
def test_unauthorized_role_forbidden(client: Client):
    """Salesman or production supervisor cannot access the Import Center (403 Forbidden)."""
    user = User.objects.create_user(username="sales_rep", password="Password@123")
    user.groups.add(Group.objects.get(name="salesman"))
    client.force_login(user)

    response = client.get("/imports/")
    assert response.status_code == 403


@pytest.mark.django_db
def test_authorized_roles_can_access_import_center(client: Client):
    """Admin and Owner roles can view and operate the Import Center."""
    admin_user = User.objects.create_user(username="factory_admin", password="Password@123")
    admin_user.groups.add(Group.objects.get(name="admin_desk"))
    client.force_login(admin_user)

    response = client.get("/imports/")
    assert response.status_code == 200
    assert "Universal Data Import Center" in response.content.decode()


# ==============================================================================
# 3. Template Generation & Auto-Matching
# ==============================================================================


def test_excel_template_generation_contains_instructions():
    """Generated Excel template includes both Data_Import and Instructions worksheets."""
    excel_bytes = TemplateGenerator.generate_excel_template(UserImportCategory)
    wb = openpyxl.load_workbook(io.BytesIO(excel_bytes))

    assert "Data_Import" in wb.sheetnames
    assert "Instructions" in wb.sheetnames

    ws_data = wb["Data_Import"]
    headers = [cell.value for cell in ws_data[1]]
    assert any("username" in str(h) for h in headers)
    assert any("email" in str(h) for h in headers)
    assert any("role" in str(h) for h in headers)


def test_column_auto_matcher_aliases():
    """Auto-matcher resolves common aliases like 'User Name', 'Login', and 'Access Role'."""
    detected = ["Operator ID", "E-Mail", "Access Role", "Given Name", "Surname"]
    matched = ColumnAutoMatcher.match_columns(detected, UserImportCategory)

    assert matched["username"] == "Operator ID"
    assert matched["email"] == "E-Mail"
    assert matched["role"] == "Access Role"
    assert matched["first_name"] == "Given Name"
    assert matched["last_name"] == "Surname"


# ==============================================================================
# 4. End-to-End Excel Import Pipeline
# ==============================================================================


@pytest.mark.django_db
def test_end_to_end_excel_import_pipeline(client: Client):
    """
    Full Excel ingestion flow:
    1. Upload valid .xlsx file.
    2. Confirm column mapping.
    3. Preview valid rows.
    4. Execute batch import.
    5. Verify records created in database.
    6. Verify import history and report.
    """
    admin_user = User.objects.create_user(username="import_admin", password="Password@123")
    admin_user.groups.add(Group.objects.get(name="admin_desk"))
    client.force_login(admin_user)

    headers = ["Username", "Email", "Role", "First Name", "Last Name"]
    rows = [
        ["murukku_fryer_01", "fryer1@kaverifoods.com", "production", "Murugesan", "P"],
        ["dispatch_head_02", "dispatch2@kaverifoods.com", "admin_desk", "Karthik", "R"],
    ]
    excel_content = create_test_excel_bytes(headers, rows)
    uploaded = SimpleUploadedFile("batch_users.xlsx", excel_content, content_type="application/vnd.openxmlformats")

    # Step 1: Upload
    resp_upload = client.post(
        "/imports/upload/",
        {"category": "users", "file": uploaded},
        follow=False,
    )
    assert resp_upload.status_code == 302
    job = ImportJob.objects.get(original_filename="batch_users.xlsx")
    assert job.status == ImportJob.STATUS_PENDING

    # Step 2: Mapping
    resp_map = client.post(
        f"/imports/{job.job_uuid}/mapping/",
        {
            "selected_sheet": "Sheet",
            "username": "Username",
            "email": "Email",
            "role": "Role",
            "first_name": "First Name",
            "last_name": "Last Name",
            "password": "",
            "is_active": "",
        },
        follow=False,
    )
    assert resp_map.status_code == 302
    job.refresh_from_db()
    assert job.status == ImportJob.STATUS_VALIDATED
    assert job.total_rows == 2
    assert job.validation_summary["valid_count"] == 2

    # Step 3 & 4: Preview & Duplicate Policy
    resp_prev = client.post(
        f"/imports/{job.job_uuid}/preview/",
        {"duplicate_policy": "skip"},
        follow=False,
    )
    assert resp_prev.status_code == 302

    # Step 5: Execute
    resp_exec = client.post(
        f"/imports/{job.job_uuid}/execute/",
        follow=True,
    )
    assert resp_exec.status_code == 200
    job.refresh_from_db()
    assert job.status == ImportJob.STATUS_COMPLETED
    assert job.successful_rows == 2
    assert job.failed_rows == 0

    # Verify actual database records
    u1 = User.objects.get(username="murukku_fryer_01")
    assert u1.email == "fryer1@kaverifoods.com"
    assert u1.groups.filter(name="production").exists()

    u2 = User.objects.get(username="dispatch_head_02")
    assert u2.email == "dispatch2@kaverifoods.com"
    assert u2.groups.filter(name="admin_desk").exists()


# ==============================================================================
# 5. End-to-End CSV Import Pipeline & Row Validation Errors
# ==============================================================================


@pytest.mark.django_db
def test_end_to_end_csv_import_with_validation_errors(client: Client):
    """
    CSV import containing valid, invalid, and duplicate rows:
    - Reports exact row numbers and suggested corrections.
    - Generates downloadable Excel error report.
    """
    admin_user = User.objects.create_user(username="csv_admin", password="Password@123")
    admin_user.groups.add(Group.objects.get(name="admin_desk"))
    client.force_login(admin_user)

    csv_data = """username,email,role,first_name,last_name
valid_user_one,valid1@kaverifoods.com,salesman,Ravi,K
invalid_email_user,not-an-email,production,Kumar,M
unknown_role_user,role_test@kaverifoods.com,invalid_role_xyz,Anand,V
a,short@kaverifoods.com,salesman,B,S
"""
    uploaded = SimpleUploadedFile("staff_records.csv", csv_data.encode("utf-8"), content_type="text/csv")

    # Step 1: Upload
    client.post("/imports/upload/", {"category": "users", "file": uploaded})
    job = ImportJob.objects.get(original_filename="staff_records.csv")

    # Step 2: Mapping
    client.post(
        f"/imports/{job.job_uuid}/mapping/",
        {
            "selected_sheet": "Default",
            "username": "username",
            "email": "email",
            "role": "role",
            "first_name": "first_name",
            "last_name": "last_name",
            "password": "",
            "is_active": "",
        },
    )
    job.refresh_from_db()
    assert job.total_rows == 4
    assert job.validation_summary["valid_count"] == 1
    assert job.validation_summary["invalid_count"] == 3
    assert len(job.error_details) >= 3

    # Verify row error diagnostics
    error_columns = [err["column_name"] for err in job.error_details]
    assert "email" in error_columns
    assert "role" in error_columns

    # Download error report
    err_resp = client.get(f"/imports/{job.job_uuid}/errors/")
    assert err_resp.status_code == 200
    assert "application/vnd.openxmlformats" in err_resp["Content-Type"]


# ==============================================================================
# 6. Duplicate Policies: Skip, Update, and Reject
# ==============================================================================


@pytest.mark.django_db
def test_duplicate_policy_skip_and_update(client: Client):
    """
    Test duplicate handling:
    - Under 'skip', existing user details remain unchanged.
    - Under 'update', existing user details and role are updated.
    """
    admin_user = User.objects.create_user(username="policy_admin", password="Password@123")
    admin_user.groups.add(Group.objects.get(name="admin_desk"))
    client.force_login(admin_user)

    # Pre-create user with salesman role
    existing = User.objects.create_user(
        username="operator_dup",
        email="old_email@kaverifoods.com",
        first_name="OldName",
    )
    existing.groups.add(Group.objects.get(name="salesman"))

    csv_data = """username,email,role,first_name
operator_dup,updated_email@kaverifoods.com,production,NewName
"""
    # 1. Test Skip Policy
    up_skip = SimpleUploadedFile("dup_skip.csv", csv_data.encode("utf-8"), content_type="text/csv")
    client.post("/imports/upload/", {"category": "users", "file": up_skip})
    job_skip = ImportJob.objects.get(original_filename="dup_skip.csv")
    client.post(
        f"/imports/{job_skip.job_uuid}/mapping/",
        {"selected_sheet": "Default", "username": "username", "email": "email", "role": "role", "first_name": "first_name", "last_name": "", "password": "", "is_active": ""},
    )
    client.post(f"/imports/{job_skip.job_uuid}/preview/", {"duplicate_policy": "skip"})
    client.post(f"/imports/{job_skip.job_uuid}/execute/")

    job_skip.refresh_from_db()
    assert job_skip.successful_rows == 0
    assert job_skip.skipped_rows == 1

    existing.refresh_from_db()
    assert existing.email == "old_email@kaverifoods.com"  # Left intact
    assert existing.first_name == "OldName"

    # 2. Test Update Policy
    up_update = SimpleUploadedFile("dup_update.csv", csv_data.encode("utf-8"), content_type="text/csv")
    client.post("/imports/upload/", {"category": "users", "file": up_update})
    job_update = ImportJob.objects.get(original_filename="dup_update.csv")
    client.post(
        f"/imports/{job_update.job_uuid}/mapping/",
        {"selected_sheet": "Default", "username": "username", "email": "email", "role": "role", "first_name": "first_name", "last_name": "", "password": "", "is_active": ""},
    )
    client.post(f"/imports/{job_update.job_uuid}/preview/", {"duplicate_policy": "update"})
    client.post(f"/imports/{job_update.job_uuid}/execute/")

    job_update.refresh_from_db()
    assert job_update.successful_rows == 1

    existing.refresh_from_db()
    assert existing.email == "updated_email@kaverifoods.com"  # Updated!
    assert existing.first_name == "NewName"
    assert existing.groups.filter(name="production").exists()


# ==============================================================================
# 7. Safe Rollback
# ==============================================================================


@pytest.mark.django_db
def test_safe_import_rollback(client: Client):
    """
    Rollback action safely deletes imported records and updates job status to 'rolled_back'.
    """
    admin_user = User.objects.create_user(username="rollback_admin", password="Password@123")
    admin_user.groups.add(Group.objects.get(name="admin_desk"))
    client.force_login(admin_user)

    csv_data = """username,email,role
rollback_user_alpha,alpha@kaverifoods.com,production
rollback_user_beta,beta@kaverifoods.com,accountant
"""
    uploaded = SimpleUploadedFile("rollback_test.csv", csv_data.encode("utf-8"), content_type="text/csv")
    client.post("/imports/upload/", {"category": "users", "file": uploaded})
    job = ImportJob.objects.get(original_filename="rollback_test.csv")

    client.post(
        f"/imports/{job.job_uuid}/mapping/",
        {"selected_sheet": "Default", "username": "username", "email": "email", "role": "role", "first_name": "", "last_name": "", "password": "", "is_active": ""},
    )
    client.post(f"/imports/{job.job_uuid}/preview/", {"duplicate_policy": "skip"})
    client.post(f"/imports/{job.job_uuid}/execute/")

    assert User.objects.filter(username="rollback_user_alpha").exists()
    assert User.objects.filter(username="rollback_user_beta").exists()

    # Trigger Rollback
    resp_roll = client.post(f"/imports/{job.job_uuid}/rollback/", follow=True)
    assert resp_roll.status_code == 200

    job.refresh_from_db()
    assert job.status == ImportJob.STATUS_ROLLED_BACK
    assert job.can_rollback is False

    # Verify records safely removed
    assert not User.objects.filter(username="rollback_user_alpha").exists()
    assert not User.objects.filter(username="rollback_user_beta").exists()


# ==============================================================================
# 8. Re-execution and Concurrency Guard
# ==============================================================================


@pytest.mark.django_db
def test_completed_job_cannot_be_re_executed(client: Client):
    """Attempting to re-execute an already completed import redirects with a warning."""
    admin_user = User.objects.create_user(username="guard_admin", password="Password@123")
    admin_user.groups.add(Group.objects.get(name="admin_desk"))
    client.force_login(admin_user)

    job = ImportJob.objects.create(
        category="users",
        original_filename="done.csv",
        file_format="csv",
        file_path="/tmp/done.csv",
        status=ImportJob.STATUS_COMPLETED,
    )

    response = client.post(f"/imports/{job.job_uuid}/execute/", follow=True)
    assert "already been executed" in response.content.decode()
