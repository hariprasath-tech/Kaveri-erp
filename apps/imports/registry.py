"""
Universal Import Category Registry for Kaveri Foods ERP.
Defines extensible import categories, fields, validation rules, and lifecycle hooks.
Active categories connect strictly to existing models; upcoming categories are cleanly staged.
"""

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any, ClassVar

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction

from apps.masters.models import Customer, Product, ProductCategory, Supplier, Unit
from apps.masters.realtime import broadcast_master_event
from apps.masters.validators import validate_gstin, validate_pan

User = get_user_model()


@dataclass
class ImportField:
    name: str
    label: str
    required: bool = False
    field_type: str = "string"  # 'string', 'email', 'choice', 'boolean', 'integer', 'decimal'
    choices: list[str] | None = None
    help_text: str = ""
    example_value: Any = ""
    aliases: list[str] = field(default_factory=list)


@dataclass
class RowError:
    row_number: int
    column_name: str
    invalid_value: Any
    reason: str
    suggested_correction: str


class BaseImportCategory:
    category_id: str = ""
    name: str = ""
    module_group: str = ""  # 'Master Data', 'Inventory', 'Sales', 'Production', 'Accounts'
    description: str = ""
    is_active: bool = False
    phase: str = ""
    unique_fields: ClassVar[list[str]] = []
    fields: ClassVar[list[ImportField]] = []

    @classmethod
    def get_field_map(cls) -> dict[str, ImportField]:
        return {f.name: f for f in cls.fields}

    @classmethod
    def get_required_fields(cls) -> list[str]:
        return [f.name for f in cls.fields if f.required]

    @classmethod
    def validate_row(
        cls,
        row_dict: dict[str, Any],
        row_number: int,
        existing_keys: set[str],
        seen_file_keys: set[str],
    ) -> tuple[bool, list[RowError], bool]:
        """
        Validates an extracted row dictionary.
        Returns (is_valid, errors_list, is_duplicate).
        Must be implemented by active categories.
        """
        raise NotImplementedError

    @classmethod
    def execute_import(
        cls,
        valid_rows: list[dict[str, Any]],
        duplicate_policy: str,
        user: Any = None,
    ) -> tuple[int, int, list[Any]]:
        """
        Executes database import with transactional safety.
        Returns (successful_rows_count, skipped_rows_count, imported_pks_list).
        """
        raise NotImplementedError

    @classmethod
    def rollback(cls, record_ids: list[Any]) -> int:
        """
        Safely rolls back records created by this import job.
        Returns number of deleted/reversed records.
        """
        raise NotImplementedError


# ==============================================================================
# Active Category: Factory Operators & System Users
# ==============================================================================


class UserImportCategory(BaseImportCategory):
    category_id = "users"
    name = "Factory Operators & System Users"
    module_group = "Master Data"
    description = (
        "Bulk import operator profiles, credentials, role assignments, and factory terminal accounts."
    )
    is_active = True
    phase = "Phase B0/F1.2 Active"
    unique_fields: ClassVar[list[str]] = ["username"]

    fields: ClassVar[list[ImportField]] = [
        ImportField(
            name="username",
            label="Operator Username",
            required=True,
            field_type="string",
            help_text="Unique operator identifier (3-150 alphanumeric characters or underscores).",
            example_value="murukku_operator_1",
            aliases=["username", "user_name", "operator_id", "login", "user", "id"],
        ),
        ImportField(
            name="email",
            label="Email Address",
            required=True,
            field_type="email",
            help_text="Valid email address for OTP verification and communications.",
            example_value="operator1@kaverifoods.com",
            aliases=["email", "email_address", "e-mail", "mail"],
        ),
        ImportField(
            name="role",
            label="ERP Access Role",
            required=True,
            field_type="choice",
            choices=["salesman", "admin_desk", "production", "accountant", "owner"],
            help_text="One of: salesman, admin_desk, production, accountant, owner",
            example_value="production",
            aliases=["role", "group", "access_role", "designation", "user_role"],
        ),
        ImportField(
            name="first_name",
            label="First Name",
            required=False,
            field_type="string",
            help_text="Operator given name.",
            example_value="Kavitha",
            aliases=["first_name", "firstname", "name", "given_name"],
        ),
        ImportField(
            name="last_name",
            label="Last Name",
            required=False,
            field_type="string",
            help_text="Operator surname / family name.",
            example_value="Raman",
            aliases=["last_name", "lastname", "surname"],
        ),
        ImportField(
            name="password",
            label="Initial Password",
            required=False,
            field_type="string",
            help_text="Initial terminal password (defaults to Demo@1234 if omitted).",
            example_value="KaveriPass@2026",
            aliases=["password", "initial_password", "pass"],
        ),
        ImportField(
            name="is_active",
            label="Active Status",
            required=False,
            field_type="boolean",
            help_text="Account active status: TRUE/FALSE or YES/NO (defaults to TRUE).",
            example_value="TRUE",
            aliases=["is_active", "active", "status", "enabled"],
        ),
    ]

    @classmethod
    def validate_row(
        cls,
        row_dict: dict[str, Any],
        row_number: int,
        existing_keys: set[str],
        seen_file_keys: set[str],
    ) -> tuple[bool, list[RowError], bool]:
        errors: list[RowError] = []
        is_duplicate = False

        username = str(row_dict.get("username", "") or "").strip()
        email = str(row_dict.get("email", "") or "").strip()
        role = str(row_dict.get("role", "") or "").strip().lower()

        # 1. Required username validation
        if not username:
            errors.append(
                RowError(
                    row_number=row_number,
                    column_name="username",
                    invalid_value="",
                    reason="Username is required and cannot be blank.",
                    suggested_correction="Provide a unique username (e.g. operator_a).",
                )
            )
        elif len(username) < 3:
            errors.append(
                RowError(
                    row_number=row_number,
                    column_name="username",
                    invalid_value=username,
                    reason="Username must be at least 3 characters long.",
                    suggested_correction="Use 3 or more characters.",
                )
            )
        elif not username.replace("_", "").isalnum():
            errors.append(
                RowError(
                    row_number=row_number,
                    column_name="username",
                    invalid_value=username,
                    reason="Username may only contain letters, numbers, and underscores.",
                    suggested_correction="Remove special characters or spaces.",
                )
            )

        # Duplicate check (in file vs database)
        norm_username = username.lower()
        if norm_username:
            if norm_username in seen_file_keys:
                is_duplicate = True
                errors.append(
                    RowError(
                        row_number=row_number,
                        column_name="username",
                        invalid_value=username,
                        reason=f"Duplicate username '{username}' found multiple times in this upload file.",
                        suggested_correction="Ensure each username in the file is unique.",
                    )
                )
            seen_file_keys.add(norm_username)

            if norm_username in existing_keys:
                is_duplicate = True

        # 2. Email validation
        if not email:
            errors.append(
                RowError(
                    row_number=row_number,
                    column_name="email",
                    invalid_value="",
                    reason="Email address is required.",
                    suggested_correction="Provide a valid corporate or operator email.",
                )
            )
        else:
            try:
                validate_email(email)
            except ValidationError:
                errors.append(
                    RowError(
                        row_number=row_number,
                        column_name="email",
                        invalid_value=email,
                        reason=f"'{email}' is not a valid email address.",
                        suggested_correction="Use standard format like name@company.com.",
                    )
                )

        # 3. Role validation
        valid_roles = ["salesman", "admin_desk", "production", "accountant", "owner"]
        if not role:
            errors.append(
                RowError(
                    row_number=row_number,
                    column_name="role",
                    invalid_value="",
                    reason="Access role is required.",
                    suggested_correction=f"Specify one of: {', '.join(valid_roles)}.",
                )
            )
        elif role not in valid_roles:
            errors.append(
                RowError(
                    row_number=row_number,
                    column_name="role",
                    invalid_value=role,
                    reason=f"Unknown role '{role}'. Allowed roles: {', '.join(valid_roles)}.",
                    suggested_correction=f"Choose one of: {', '.join(valid_roles)}.",
                )
            )

        is_valid = len(errors) == 0
        return is_valid, errors, is_duplicate

    @classmethod
    def execute_import(
        cls,
        valid_rows: list[dict[str, Any]],
        duplicate_policy: str,
        user: Any = None,
    ) -> tuple[int, int, list[Any]]:
        success_count = 0
        skipped_count = 0
        imported_pks: list[int] = []

        with transaction.atomic():
            for row in valid_rows:
                raw_username = str(row.get("username", "")).strip()
                raw_email = str(row.get("email", "")).strip().lower()
                raw_role = str(row.get("role", "")).strip().lower()
                first_name = str(row.get("first_name", "") or "").strip()
                last_name = str(row.get("last_name", "") or "").strip()
                password = str(row.get("password", "") or "").strip() or "Demo@1234"

                raw_active = row.get("is_active", True)
                if isinstance(raw_active, str):
                    is_active = raw_active.strip().lower() in (
                        "true",
                        "1",
                        "yes",
                        "t",
                        "y",
                    )
                else:
                    is_active = bool(raw_active)

                group, _ = Group.objects.get_or_create(name=raw_role)
                existing_user = User.objects.filter(
                    username__iexact=raw_username
                ).first()

                if existing_user:
                    if duplicate_policy == "skip":
                        skipped_count += 1
                        continue
                    elif duplicate_policy == "reject":
                        raise ValueError(
                            f"Duplicate username '{raw_username}' encountered under Reject policy."
                        )
                    elif duplicate_policy == "update":
                        existing_user.email = raw_email
                        existing_user.first_name = first_name
                        existing_user.last_name = last_name
                        existing_user.is_active = is_active
                        if row.get("password"):
                            existing_user.set_password(password)
                        existing_user.groups.clear()
                        existing_user.groups.add(group)
                        existing_user.save()

                        success_count += 1
                        imported_pks.append(existing_user.id)
                else:
                    new_user = User.objects.create_user(
                        username=raw_username,
                        email=raw_email,
                        password=password,
                        first_name=first_name,
                        last_name=last_name,
                        is_active=is_active,
                    )
                    new_user.groups.add(group)
                    success_count += 1
                    imported_pks.append(new_user.id)

        return success_count, skipped_count, imported_pks

    @classmethod
    def rollback(cls, record_ids: list[Any]) -> int:
        with transaction.atomic():
            deleted_count, _ = User.objects.filter(id__in=record_ids).delete()
            return deleted_count


# ==============================================================================
# Active Master Data Categories (Phase F2.1)
# ==============================================================================


class ProductCategoryImportCategory(BaseImportCategory):
    category_id = "product_categories"
    name = "Product Categories"
    module_group = "Master Data"
    description = "Hierarchical classifications (Snacks, Savories, Raw Materials)."
    is_active = True
    phase = "Phase F2.1 Active"
    unique_fields: ClassVar[list[str]] = ["code"]

    fields: ClassVar[list[ImportField]] = [
        ImportField(name="code", label="Category Code", required=True, field_type="string", example_value="SAV-MUR", aliases=["code", "category_code", "cat_code"]),
        ImportField(name="name", label="Category Name", required=True, field_type="string", example_value="Murukku & Savories", aliases=["name", "category_name", "title"]),
        ImportField(name="description", label="Description", required=False, field_type="string", example_value="Traditional fried South Indian snacks", aliases=["description", "desc"]),
        ImportField(name="parent_code", label="Parent Category Code", required=False, field_type="string", example_value="SAVORIES", aliases=["parent_code", "parent", "parent_category"]),
        ImportField(name="is_active", label="Active Status", required=False, field_type="boolean", example_value="TRUE", aliases=["is_active", "active"]),
    ]

    @classmethod
    def validate_row(cls, row_dict, row_number, existing_keys, seen_file_keys):
        errors: list[RowError] = []
        is_duplicate = False

        code = str(row_dict.get("code", "") or "").strip().upper()
        name = str(row_dict.get("name", "") or "").strip()

        if not code:
            errors.append(RowError(row_number, "code", "", "Category Code is required.", "Provide a code like SAV-01."))
        if not name:
            errors.append(RowError(row_number, "name", "", "Category Name is required.", "Provide a descriptive name."))

        if code:
            if code in seen_file_keys:
                is_duplicate = True
                errors.append(RowError(row_number, "code", code, f"Duplicate code '{code}' in upload file.", "Ensure each category code is unique."))
            seen_file_keys.add(code)
            if code in existing_keys:
                is_duplicate = True

        return len(errors) == 0, errors, is_duplicate

    @classmethod
    def execute_import(cls, valid_rows, duplicate_policy, user=None):
        success_count = 0
        skipped_count = 0
        imported_pks = []

        with transaction.atomic():
            for row in valid_rows:
                code = str(row.get("code", "") or "").strip().upper()
                name = str(row.get("name", "") or "").strip()
                desc = str(row.get("description", "") or "").strip()
                parent_code = str(row.get("parent_code", "") or "").strip().upper()
                is_active = str(row.get("is_active", "true")).lower() not in ("false", "0", "no", "f", "n")

                parent = ProductCategory.objects.filter(code=parent_code).first() if parent_code else None
                existing = ProductCategory.objects.filter(code=code).first()

                if existing:
                    if duplicate_policy == "skip":
                        skipped_count += 1
                        continue
                    elif duplicate_policy == "reject":
                        raise ValueError(f"Duplicate category code '{code}' under reject policy.")
                    elif duplicate_policy == "update":
                        existing.name = name
                        existing.description = desc
                        if parent:
                            existing.parent = parent
                        existing.is_active = is_active
                        existing.save()
                        success_count += 1
                        imported_pks.append(existing.pk)
                else:
                    cat = ProductCategory.objects.create(
                        code=code,
                        name=name,
                        description=desc,
                        parent=parent,
                        is_active=is_active,
                        created_by=user if user and user.is_authenticated else None,
                    )
                    success_count += 1
                    imported_pks.append(cat.pk)

        return success_count, skipped_count, imported_pks

    @classmethod
    def rollback(cls, record_ids):
        with transaction.atomic():
            deleted_count, _ = ProductCategory.objects.filter(id__in=record_ids).delete()
            return deleted_count


class UOMImportCategory(BaseImportCategory):
    category_id = "uom"
    name = "Units of Measurement (UOM)"
    module_group = "Master Data"
    description = "Measurement units (KG, GMS, LTR, ML, PKT, BOX) and precision."
    is_active = True
    phase = "Phase F2.1 Active"
    unique_fields: ClassVar[list[str]] = ["code"]

    fields: ClassVar[list[ImportField]] = [
        ImportField(name="code", label="Unit Code", required=True, field_type="string", example_value="KG", aliases=["code", "unit_code"]),
        ImportField(name="name", label="Unit Name", required=True, field_type="string", example_value="Kilogram", aliases=["name", "unit_name"]),
        ImportField(name="symbol", label="Symbol", required=True, field_type="string", example_value="kg", aliases=["symbol"]),
        ImportField(name="measurement_type", label="Measurement Type", required=True, field_type="choice", choices=["weight", "volume", "count", "packaging"], example_value="weight", aliases=["type", "measurement_type"]),
        ImportField(name="decimal_precision", label="Decimal Precision", required=False, field_type="integer", example_value="2", aliases=["precision", "decimal_precision"]),
        ImportField(name="is_active", label="Active Status", required=False, field_type="boolean", example_value="TRUE", aliases=["is_active", "active"]),
    ]

    @classmethod
    def validate_row(cls, row_dict, row_number, existing_keys, seen_file_keys):
        errors: list[RowError] = []
        is_duplicate = False

        code = str(row_dict.get("code", "") or "").strip().upper()
        name = str(row_dict.get("name", "") or "").strip()
        mtype = str(row_dict.get("measurement_type", "") or "").strip().lower()

        if not code:
            errors.append(RowError(row_number, "code", "", "Unit Code is required.", "Provide a code like KG or LTR."))
        if not name:
            errors.append(RowError(row_number, "name", "", "Unit Name is required.", "Provide a name like Kilogram."))
        if mtype not in ("weight", "volume", "count", "packaging"):
            errors.append(RowError(row_number, "measurement_type", mtype, "Invalid measurement type.", "Must be one of: weight, volume, count, packaging."))

        if code:
            if code in seen_file_keys:
                is_duplicate = True
                errors.append(RowError(row_number, "code", code, f"Duplicate code '{code}' in upload file.", "Ensure each unit code is unique."))
            seen_file_keys.add(code)
            if code in existing_keys:
                is_duplicate = True

        return len(errors) == 0, errors, is_duplicate

    @classmethod
    def execute_import(cls, valid_rows, duplicate_policy, user=None):
        success_count = 0
        skipped_count = 0
        imported_pks = []

        with transaction.atomic():
            for row in valid_rows:
                code = str(row.get("code", "") or "").strip().upper()
                name = str(row.get("name", "") or "").strip()
                symbol = str(row.get("symbol", "") or code.lower()).strip()
                mtype = str(row.get("measurement_type", "weight") or "weight").strip().lower()
                try:
                    prec = int(row.get("decimal_precision", 2) or 2)
                except (ValueError, TypeError):
                    prec = 2
                is_active = str(row.get("is_active", "true")).lower() not in ("false", "0", "no", "f", "n")

                existing = Unit.objects.filter(code=code).first()
                if existing:
                    if duplicate_policy == "skip":
                        skipped_count += 1
                        continue
                    elif duplicate_policy == "reject":
                        raise ValueError(f"Duplicate unit code '{code}' under reject policy.")
                    elif duplicate_policy == "update":
                        existing.name = name
                        existing.symbol = symbol
                        existing.measurement_type = mtype
                        existing.decimal_precision = min(prec, 4)
                        existing.is_active = is_active
                        existing.save()
                        success_count += 1
                        imported_pks.append(existing.pk)
                else:
                    u = Unit.objects.create(
                        code=code,
                        name=name,
                        symbol=symbol,
                        measurement_type=mtype,
                        decimal_precision=min(prec, 4),
                        is_active=is_active,
                        created_by=user if user and user.is_authenticated else None,
                    )
                    success_count += 1
                    imported_pks.append(u.pk)

        return success_count, skipped_count, imported_pks

    @classmethod
    def rollback(cls, record_ids):
        with transaction.atomic():
            deleted_count, _ = Unit.objects.filter(id__in=record_ids).delete()
            return deleted_count


class ProductImportCategory(BaseImportCategory):
    category_id = "products"
    name = "Products & Finished Goods"
    module_group = "Master Data"
    description = "Finished goods, snack packs (Murukku, Mixture), and raw ingredients."
    is_active = True
    phase = "Phase F2.1 Active"
    unique_fields: ClassVar[list[str]] = ["code"]

    fields: ClassVar[list[ImportField]] = [
        ImportField(name="code", label="SKU Code", required=True, field_type="string", example_value="MUR-200G", aliases=["code", "sku", "product_code"]),
        ImportField(name="name", label="Product Name", required=True, field_type="string", example_value="Butter Murukku 200g Pouch", aliases=["name", "product_name", "title"]),
        ImportField(name="category_code", label="Category Code", required=True, field_type="string", example_value="SAV-MUR", aliases=["category_code", "category"]),
        ImportField(name="product_type", label="Product Type", required=True, field_type="choice", choices=["raw_material", "packaging_material", "finished_goods", "semi_finished_goods"], example_value="finished_goods", aliases=["type", "product_type"]),
        ImportField(name="base_uom_code", label="Base UOM Code", required=True, field_type="string", example_value="PKT", aliases=["base_uom", "uom", "unit"]),
        ImportField(name="hsn_code", label="HSN Code", required=False, field_type="string", example_value="1905", aliases=["hsn", "hsn_code"]),
        ImportField(name="gst_percentage", label="GST %", required=False, field_type="decimal", example_value="12.00", aliases=["gst", "gst_rate", "gst_percentage"]),
        ImportField(name="min_stock_level", label="Min Buffer Stock", required=False, field_type="decimal", example_value="100.0000", aliases=["min_stock", "min_stock_level"]),
        ImportField(name="reorder_level", label="Reorder Level", required=False, field_type="decimal", example_value="250.0000", aliases=["reorder_level"]),
        ImportField(name="standard_cost", label="Standard Cost (₹)", required=False, field_type="decimal", example_value="30.00", aliases=["cost", "standard_cost"]),
        ImportField(name="standard_price", label="Standard Price (₹)", required=False, field_type="decimal", example_value="50.00", aliases=["price", "standard_price"]),
        ImportField(name="barcode", label="Barcode", required=False, field_type="string", example_value="8901234567890", aliases=["barcode", "ean", "gtin"]),
        ImportField(name="is_active", label="Active Status", required=False, field_type="boolean", example_value="TRUE", aliases=["is_active", "active"]),
    ]

    @classmethod
    def validate_row(cls, row_dict, row_number, existing_keys, seen_file_keys):
        errors: list[RowError] = []
        is_duplicate = False

        code = str(row_dict.get("code", "") or "").strip().upper()
        name = str(row_dict.get("name", "") or "").strip()
        cat_code = str(row_dict.get("category_code", "") or "").strip().upper()
        uom_code = str(row_dict.get("base_uom_code", "") or "").strip().upper()

        if not code:
            errors.append(RowError(row_number, "code", "", "SKU Code is required.", "Provide a unique SKU code like MUR-200G."))
        if not name:
            errors.append(RowError(row_number, "name", "", "Product Name is required.", "Provide trade name."))

        if cat_code and not ProductCategory.objects.filter(code=cat_code).exists():
            errors.append(RowError(row_number, "category_code", cat_code, f"Category '{cat_code}' does not exist in master data.", "Create the category first or provide a valid category code."))

        if uom_code and not Unit.objects.filter(code=uom_code).exists():
            errors.append(RowError(row_number, "base_uom_code", uom_code, f"Unit '{uom_code}' does not exist in UOM master.", "Provide a registered unit (e.g. KG, G, PKT)."))

        if code:
            if code in seen_file_keys:
                is_duplicate = True
                errors.append(RowError(row_number, "code", code, f"Duplicate SKU '{code}' in upload file.", "Ensure each SKU code in the file is unique."))
            seen_file_keys.add(code)
            if code in existing_keys:
                is_duplicate = True

        return len(errors) == 0, errors, is_duplicate

    @classmethod
    def execute_import(cls, valid_rows, duplicate_policy, user=None):
        success_count = 0
        skipped_count = 0
        imported_pks = []

        with transaction.atomic():
            for row in valid_rows:
                code = str(row.get("code", "") or "").strip().upper()
                name = str(row.get("name", "") or "").strip()
                cat_code = str(row.get("category_code", "") or "").strip().upper()
                ptype = str(row.get("product_type", "finished_goods") or "finished_goods").strip().lower()
                uom_code = str(row.get("base_uom_code", "") or "").strip().upper()
                hsn = str(row.get("hsn_code", "") or "").strip()
                barcode = str(row.get("barcode", "") or "").strip()
                is_active = str(row.get("is_active", "true")).lower() not in ("false", "0", "no", "f", "n")

                def safe_dec(v, default="0.00"):
                    try:
                        return Decimal(str(v).strip()) if str(v).strip() else Decimal(default)
                    except (InvalidOperation, TypeError):
                        return Decimal(default)

                gst = safe_dec(row.get("gst_percentage"), "0.00")
                min_stock = safe_dec(row.get("min_stock_level"), "0.0000")
                reorder = safe_dec(row.get("reorder_level"), "0.0000")
                cost = safe_dec(row.get("standard_cost"), "0.00")
                price = safe_dec(row.get("standard_price"), "0.00")

                cat = ProductCategory.objects.filter(code=cat_code).first()
                uom = Unit.objects.filter(code=uom_code).first()

                existing = Product.objects.filter(code=code).first()
                if existing:
                    if duplicate_policy == "skip":
                        skipped_count += 1
                        continue
                    elif duplicate_policy == "reject":
                        raise ValueError(f"Duplicate product SKU '{code}' under reject policy.")
                    elif duplicate_policy == "update":
                        existing.name = name
                        if cat:
                            existing.category = cat
                        existing.product_type = ptype
                        if uom:
                            existing.base_uom = uom
                        existing.hsn_code = hsn
                        existing.gst_percentage = gst
                        existing.min_stock_level = min_stock
                        existing.reorder_level = reorder
                        existing.standard_cost = cost
                        existing.standard_price = price
                        existing.barcode = barcode
                        existing.is_active = is_active
                        existing.save()
                        success_count += 1
                        imported_pks.append(existing.pk)
                else:
                    p = Product.objects.create(
                        code=code,
                        name=name,
                        category=cat,
                        product_type=ptype,
                        base_uom=uom,
                        hsn_code=hsn,
                        gst_percentage=gst,
                        min_stock_level=min_stock,
                        reorder_level=reorder,
                        standard_cost=cost,
                        standard_price=price,
                        barcode=barcode,
                        is_active=is_active,
                        created_by=user if user and user.is_authenticated else None,
                    )
                    success_count += 1
                    imported_pks.append(p.pk)

        for pid in imported_pks:
            broadcast_master_event(module="product", action="update", record_id=pid)

        return success_count, skipped_count, imported_pks

    @classmethod
    def rollback(cls, record_ids):
        with transaction.atomic():
            deleted_count, _ = Product.objects.filter(id__in=record_ids).delete()
            return deleted_count


class CustomerImportCategory(BaseImportCategory):
    category_id = "customers"
    name = "Customers & Distributors"
    module_group = "Master Data"
    description = "Retail distributors, GSTIN identification, addresses, and pricing tiers."
    is_active = True
    phase = "Phase F2.1 Active"
    unique_fields: ClassVar[list[str]] = ["code"]

    fields: ClassVar[list[ImportField]] = [
        ImportField(name="code", label="Customer Code", required=True, field_type="string", example_value="CUST-001", aliases=["code", "customer_code"]),
        ImportField(name="name", label="Customer Name", required=True, field_type="string", example_value="Annapoorna Department Stores", aliases=["name", "customer_name"]),
        ImportField(name="customer_type", label="Type", required=False, field_type="choice", choices=["retailer", "distributor", "wholesaler", "other"], example_value="retailer", aliases=["type", "customer_type"]),
        ImportField(name="contact_person", label="Contact Person", required=False, field_type="string", example_value="Ramasamy", aliases=["contact_person", "contact"]),
        ImportField(name="phone", label="Phone", required=False, field_type="string", example_value="+91 98765 43210", aliases=["phone", "mobile"]),
        ImportField(name="email", label="Email", required=False, field_type="email", example_value="orders@store.com", aliases=["email", "mail"]),
        ImportField(name="billing_address", label="Billing Address", required=False, field_type="string", example_value="12 Main Bazaar", aliases=["billing_address", "address"]),
        ImportField(name="city", label="City", required=False, field_type="string", example_value="Madurai", aliases=["city"]),
        ImportField(name="state", label="State", required=False, field_type="string", example_value="Tamil Nadu", aliases=["state"]),
        ImportField(name="pin_code", label="PIN Code", required=False, field_type="string", example_value="625001", aliases=["pin_code", "pincode", "zip"]),
        ImportField(name="gstin", label="GSTIN", required=False, field_type="string", example_value="33AAAAA0000A1Z5", aliases=["gstin", "gst_no"]),
        ImportField(name="state_code", label="State Code", required=False, field_type="string", example_value="33", aliases=["state_code"]),
        ImportField(name="credit_limit", label="Credit Limit (₹)", required=False, field_type="decimal", example_value="50000.00", aliases=["credit_limit", "limit"]),
        ImportField(name="payment_terms", label="Payment Terms", required=False, field_type="string", example_value="Net 30", aliases=["payment_terms", "terms"]),
        ImportField(name="price_tier", label="Price Tier", required=False, field_type="choice", choices=["standard", "tier_1", "tier_2", "distributor"], example_value="standard", aliases=["price_tier", "tier"]),
        ImportField(name="is_active", label="Active Status", required=False, field_type="boolean", example_value="TRUE", aliases=["is_active", "active"]),
    ]

    @classmethod
    def validate_row(cls, row_dict, row_number, existing_keys, seen_file_keys):
        errors: list[RowError] = []
        is_duplicate = False

        code = str(row_dict.get("code", "") or "").strip().upper()
        name = str(row_dict.get("name", "") or "").strip()
        gstin = str(row_dict.get("gstin", "") or "").strip().upper()
        state_code = str(row_dict.get("state_code", "33") or "33").strip()

        if not code:
            errors.append(RowError(row_number, "code", "", "Customer Code is required.", "Provide a code like CUST-001."))
        if not name:
            errors.append(RowError(row_number, "name", "", "Customer Name is required.", "Provide registered entity name."))

        if gstin:
            try:
                validate_gstin(gstin)
                if state_code and gstin[:2] != state_code:
                    errors.append(RowError(row_number, "gstin", gstin, f"First 2 digits of GSTIN ({gstin[:2]}) must match state code ({state_code}).", "Ensure GSTIN matches customer state."))
            except ValidationError as e:
                errors.append(RowError(row_number, "gstin", gstin, str(e.message if hasattr(e, "message") else e), "Provide a valid 15-character GSTIN."))

        if code:
            if code in seen_file_keys:
                is_duplicate = True
                errors.append(RowError(row_number, "code", code, f"Duplicate code '{code}' in upload file.", "Ensure each customer code is unique."))
            seen_file_keys.add(code)
            if code in existing_keys:
                is_duplicate = True

        return len(errors) == 0, errors, is_duplicate

    @classmethod
    def execute_import(cls, valid_rows, duplicate_policy, user=None):
        success_count = 0
        skipped_count = 0
        imported_pks = []

        with transaction.atomic():
            for row in valid_rows:
                code = str(row.get("code", "") or "").strip().upper()
                name = str(row.get("name", "") or "").strip()
                ctype = str(row.get("customer_type", "retailer") or "retailer").strip().lower()
                contact = str(row.get("contact_person", "") or "").strip()
                phone = str(row.get("phone", "") or "").strip()
                email = str(row.get("email", "") or "").strip()
                addr = str(row.get("billing_address", "") or "").strip()
                city = str(row.get("city", "") or "").strip()
                state = str(row.get("state", "Tamil Nadu") or "Tamil Nadu").strip()
                pin = str(row.get("pin_code", "") or "").strip()
                gstin = str(row.get("gstin", "") or "").strip().upper()
                state_code = str(row.get("state_code", "33") or "33").strip()
                terms = str(row.get("payment_terms", "Net 30") or "Net 30").strip()
                tier = str(row.get("price_tier", "standard") or "standard").strip().lower()
                is_active = str(row.get("is_active", "true")).lower() not in ("false", "0", "no", "f", "n")

                try:
                    limit = Decimal(str(row.get("credit_limit", "0.00") or "0.00").strip())
                except (InvalidOperation, TypeError):
                    limit = Decimal("0.00")

                existing = Customer.objects.filter(code=code).first()
                if existing:
                    if duplicate_policy == "skip":
                        skipped_count += 1
                        continue
                    elif duplicate_policy == "reject":
                        raise ValueError(f"Duplicate customer code '{code}' under reject policy.")
                    elif duplicate_policy == "update":
                        existing.name = name
                        existing.customer_type = ctype
                        existing.contact_person = contact
                        existing.phone = phone
                        existing.email = email
                        existing.billing_address = addr
                        existing.city = city
                        existing.state = state
                        existing.pin_code = pin
                        existing.gstin = gstin
                        existing.state_code = state_code
                        existing.credit_limit = limit
                        existing.payment_terms = terms
                        existing.price_tier = tier
                        existing.is_active = is_active
                        existing.save()
                        success_count += 1
                        imported_pks.append(existing.pk)
                else:
                    c = Customer.objects.create(
                        code=code,
                        name=name,
                        customer_type=ctype,
                        contact_person=contact,
                        phone=phone,
                        email=email,
                        billing_address=addr,
                        city=city,
                        state=state,
                        pin_code=pin,
                        gstin=gstin,
                        state_code=state_code,
                        credit_limit=limit,
                        payment_terms=terms,
                        price_tier=tier,
                        is_active=is_active,
                        created_by=user if user and user.is_authenticated else None,
                    )
                    success_count += 1
                    imported_pks.append(c.pk)

        return success_count, skipped_count, imported_pks

    @classmethod
    def rollback(cls, record_ids):
        with transaction.atomic():
            deleted_count, _ = Customer.objects.filter(id__in=record_ids).delete()
            return deleted_count


class SupplierImportCategory(BaseImportCategory):
    category_id = "suppliers"
    name = "Suppliers & Vendors"
    module_group = "Master Data"
    description = "Flour mills, edible oil refiners, packaging pouch suppliers, and GSTINs."
    is_active = True
    phase = "Phase F2.1 Active"
    unique_fields: ClassVar[list[str]] = ["code"]

    fields: ClassVar[list[ImportField]] = [
        ImportField(name="code", label="Supplier Code", required=True, field_type="string", example_value="SUP-001", aliases=["code", "supplier_code"]),
        ImportField(name="name", label="Supplier Name", required=True, field_type="string", example_value="Sri Murugan Modern Rice Mills", aliases=["name", "supplier_name", "firm_name"]),
        ImportField(name="supplier_type", label="Type", required=False, field_type="choice", choices=["manufacturer", "distributor", "trader", "service"], example_value="manufacturer", aliases=["type", "supplier_type"]),
        ImportField(name="contact_person", label="Contact Person", required=False, field_type="string", example_value="Sundaram", aliases=["contact_person", "contact"]),
        ImportField(name="phone", label="Phone", required=False, field_type="string", example_value="+91 94431 23456", aliases=["phone", "mobile"]),
        ImportField(name="email", label="Email", required=False, field_type="email", example_value="sales@flourmill.com", aliases=["email", "mail"]),
        ImportField(name="address", label="Address", required=False, field_type="string", example_value="Mill Road", aliases=["address"]),
        ImportField(name="city", label="City", required=False, field_type="string", example_value="Tirunelveli", aliases=["city"]),
        ImportField(name="state", label="State", required=False, field_type="string", example_value="Tamil Nadu", aliases=["state"]),
        ImportField(name="pin_code", label="PIN Code", required=False, field_type="string", example_value="627001", aliases=["pin_code", "pincode"]),
        ImportField(name="gstin", label="GSTIN", required=False, field_type="string", example_value="33AAAAA0000A1Z5", aliases=["gstin"]),
        ImportField(name="pan", label="PAN", required=False, field_type="string", example_value="AAAAA0000A", aliases=["pan"]),
        ImportField(name="payment_terms", label="Payment Terms", required=False, field_type="string", example_value="Net 15", aliases=["payment_terms", "terms"]),
        ImportField(name="bank_name", label="Bank Name", required=False, field_type="string", example_value="SBI", aliases=["bank_name", "bank"]),
        ImportField(name="bank_acc_no", label="Account Number", required=False, field_type="string", example_value="1234567890", aliases=["bank_acc_no", "account_no"]),
        ImportField(name="bank_ifsc", label="IFSC Code", required=False, field_type="string", example_value="SBIN0001234", aliases=["bank_ifsc", "ifsc"]),
        ImportField(name="is_active", label="Active Status", required=False, field_type="boolean", example_value="TRUE", aliases=["is_active", "active"]),
    ]

    @classmethod
    def validate_row(cls, row_dict, row_number, existing_keys, seen_file_keys):
        errors: list[RowError] = []
        is_duplicate = False

        code = str(row_dict.get("code", "") or "").strip().upper()
        name = str(row_dict.get("name", "") or "").strip()
        gstin = str(row_dict.get("gstin", "") or "").strip().upper()
        pan = str(row_dict.get("pan", "") or "").strip().upper()

        if not code:
            errors.append(RowError(row_number, "code", "", "Supplier Code is required.", "Provide a code like SUP-001."))
        if not name:
            errors.append(RowError(row_number, "name", "", "Supplier Name is required.", "Provide firm name."))

        if gstin:
            try:
                validate_gstin(gstin)
            except ValidationError as e:
                errors.append(RowError(row_number, "gstin", gstin, str(e.message if hasattr(e, "message") else e), "Provide a valid 15-character GSTIN."))

        if pan:
            try:
                validate_pan(pan)
            except ValidationError as e:
                errors.append(RowError(row_number, "pan", pan, str(e.message if hasattr(e, "message") else e), "Provide a valid 10-character PAN."))

        if code:
            if code in seen_file_keys:
                is_duplicate = True
                errors.append(RowError(row_number, "code", code, f"Duplicate code '{code}' in upload file.", "Ensure each supplier code is unique."))
            seen_file_keys.add(code)
            if code in existing_keys:
                is_duplicate = True

        return len(errors) == 0, errors, is_duplicate

    @classmethod
    def execute_import(cls, valid_rows, duplicate_policy, user=None):
        success_count = 0
        skipped_count = 0
        imported_pks = []

        with transaction.atomic():
            for row in valid_rows:
                code = str(row.get("code", "") or "").strip().upper()
                name = str(row.get("name", "") or "").strip()
                stype = str(row.get("supplier_type", "manufacturer") or "manufacturer").strip().lower()
                contact = str(row.get("contact_person", "") or "").strip()
                phone = str(row.get("phone", "") or "").strip()
                email = str(row.get("email", "") or "").strip()
                addr = str(row.get("address", "") or "").strip()
                city = str(row.get("city", "") or "").strip()
                state = str(row.get("state", "Tamil Nadu") or "Tamil Nadu").strip()
                pin = str(row.get("pin_code", "") or "").strip()
                gstin = str(row.get("gstin", "") or "").strip().upper()
                pan = str(row.get("pan", "") or "").strip().upper()
                terms = str(row.get("payment_terms", "Net 15") or "Net 15").strip()
                bname = str(row.get("bank_name", "") or "").strip()
                bacc = str(row.get("bank_acc_no", "") or "").strip()
                bifsc = str(row.get("bank_ifsc", "") or "").strip()
                is_active = str(row.get("is_active", "true")).lower() not in ("false", "0", "no", "f", "n")

                existing = Supplier.objects.filter(code=code).first()
                if existing:
                    if duplicate_policy == "skip":
                        skipped_count += 1
                        continue
                    elif duplicate_policy == "reject":
                        raise ValueError(f"Duplicate supplier code '{code}' under reject policy.")
                    elif duplicate_policy == "update":
                        existing.name = name
                        existing.supplier_type = stype
                        existing.contact_person = contact
                        existing.phone = phone
                        existing.email = email
                        existing.address = addr
                        existing.city = city
                        existing.state = state
                        existing.pin_code = pin
                        existing.gstin = gstin
                        existing.pan = pan
                        existing.payment_terms = terms
                        existing.bank_name = bname
                        existing.bank_acc_no = bacc
                        existing.bank_ifsc = bifsc
                        existing.is_active = is_active
                        existing.save()
                        success_count += 1
                        imported_pks.append(existing.pk)
                else:
                    s = Supplier.objects.create(
                        code=code,
                        name=name,
                        supplier_type=stype,
                        contact_person=contact,
                        phone=phone,
                        email=email,
                        address=addr,
                        city=city,
                        state=state,
                        pin_code=pin,
                        gstin=gstin,
                        pan=pan,
                        payment_terms=terms,
                        bank_name=bname,
                        bank_acc_no=bacc,
                        bank_ifsc=bifsc,
                        is_active=is_active,
                        created_by=user if user and user.is_authenticated else None,
                    )
                    success_count += 1
                    imported_pks.append(s.pk)

        return success_count, skipped_count, imported_pks

    @classmethod
    def rollback(cls, record_ids):
        with transaction.atomic():
            deleted_count, _ = Supplier.objects.filter(id__in=record_ids).delete()
            return deleted_count


class BOMImportCategory(BaseImportCategory):
    category_id = "recipes_bom"
    name = "Recipes & Bill of Materials (BOM)"
    module_group = "Master Data"
    description = (
        "40kg standard recipe formulations, ingredient ratios, and tolerance limits."
    )
    is_active = False
    phase = "Phase B1 Masters"


class OpeningStockImportCategory(BaseImportCategory):
    category_id = "opening_stock"
    name = "Opening Stock Balances"
    module_group = "Inventory"
    description = (
        "Initial warehouse stock valuation, quantities, and cost rates."
    )
    is_active = True
    phase = "Phase B2 Active"
    unique_fields: ClassVar[list[str]] = ["product_code", "warehouse_code", "batch_number"]

    fields: ClassVar[list[ImportField]] = [
        ImportField(name="product_code", label="Product Code", required=True, field_type="string", example_value="RM-RICE-01", aliases=["product_code", "product", "sku"]),
        ImportField(name="warehouse_code", label="Warehouse Code", required=True, field_type="string", example_value="WH-RAW", aliases=["warehouse_code", "warehouse", "wh"]),
        ImportField(name="location_code", label="Location Code", required=False, field_type="string", example_value="AISLE-A1", aliases=["location_code", "location", "bin"]),
        ImportField(name="batch_number", label="Batch Number", required=False, field_type="string", example_value="BATCH-2026-001", aliases=["batch_number", "batch", "lot"]),
        ImportField(name="quantity", label="Quantity", required=True, field_type="decimal", example_value="500.00", aliases=["quantity", "qty"]),
        ImportField(name="unit_cost", label="Unit Cost (INR)", required=True, field_type="decimal", example_value="42.50", aliases=["unit_cost", "rate", "cost"]),
        ImportField(name="manufacturing_date", label="Manufacturing Date", required=False, field_type="date", example_value="2026-01-10", aliases=["manufacturing_date", "mfg_date"]),
        ImportField(name="expiry_date", label="Expiry Date", required=False, field_type="date", example_value="2026-12-31", aliases=["expiry_date", "exp_date"]),
        ImportField(name="reference_number", label="Reference Number", required=False, field_type="string", example_value="OP-2026-01", aliases=["reference_number", "ref_no"]),
    ]

    @classmethod
    def validate_row(cls, row_dict, row_number, existing_keys, seen_file_keys):
        from apps.masters.models import Product
        from apps.inventory.models import Warehouse

        errors: list[RowError] = []
        is_duplicate = False

        prod_code = str(row_dict.get("product_code", "") or "").strip().upper()
        wh_code = str(row_dict.get("warehouse_code", "") or "").strip().upper()
        batch_no = str(row_dict.get("batch_number", "") or "").strip()
        raw_qty = row_dict.get("quantity")
        raw_cost = row_dict.get("unit_cost")

        if not prod_code:
            errors.append(RowError(row_number, "product_code", "", "Product code is required.", "Specify existing SKU."))
        elif not Product.objects.filter(code=prod_code).exists():
            errors.append(RowError(row_number, "product_code", prod_code, f"Product SKU '{prod_code}' not found.", "Register SKU in Masters first."))

        if not wh_code:
            errors.append(RowError(row_number, "warehouse_code", "", "Warehouse code is required.", "Specify warehouse code."))
        elif not Warehouse.objects.filter(code=wh_code).exists():
            errors.append(RowError(row_number, "warehouse_code", wh_code, f"Warehouse '{wh_code}' not found.", "Register Warehouse first."))

        try:
            qty = Decimal(str(raw_qty).replace(",", "").strip())
            if qty <= Decimal("0"):
                errors.append(RowError(row_number, "quantity", str(raw_qty), "Quantity must be strictly positive.", "Enter value > 0."))
        except Exception:
            errors.append(RowError(row_number, "quantity", str(raw_qty), "Invalid decimal quantity.", "Use format e.g. 100.50."))

        try:
            cost = Decimal(str(raw_cost).replace(",", "").strip())
            if cost < Decimal("0"):
                errors.append(RowError(row_number, "unit_cost", str(raw_cost), "Unit cost cannot be negative.", "Enter value >= 0."))
        except Exception:
            errors.append(RowError(row_number, "unit_cost", str(raw_cost), "Invalid unit cost rate.", "Use format e.g. 45.00."))

        key = (prod_code, wh_code, batch_no)
        if key in seen_file_keys:
            is_duplicate = True
            errors.append(RowError(row_number, "product_code", prod_code, f"Duplicate entry for {prod_code} in {wh_code}.", "Consolidate quantities."))
        seen_file_keys.add(key)

        return len(errors) == 0, errors, is_duplicate

    @classmethod
    def execute_import(cls, valid_rows, duplicate_policy, user=None):
        from apps.masters.models import Product
        from apps.inventory.models import Warehouse, StorageLocation, OpeningStockEntry
        from apps.inventory.services import execute_opening_stock

        success_count = 0
        skipped_count = 0
        imported_pks = []

        with transaction.atomic():
            for row in valid_rows:
                prod_code = str(row.get("product_code", "") or "").strip().upper()
                wh_code = str(row.get("warehouse_code", "") or "").strip().upper()
                loc_code = str(row.get("location_code", "") or "").strip().upper()
                batch_no = str(row.get("batch_number", "") or "").strip()
                qty = Decimal(str(row.get("quantity")).replace(",", "").strip())
                cost = Decimal(str(row.get("unit_cost")).replace(",", "").strip())
                ref_no = str(row.get("reference_number", "") or "").strip()
                mfg_date = row.get("manufacturing_date") or None
                exp_date = row.get("expiry_date") or None

                product = Product.objects.get(code=prod_code)
                warehouse = Warehouse.objects.get(code=wh_code)
                location = StorageLocation.objects.filter(warehouse=warehouse, code=loc_code).first() if loc_code else None

                entry = OpeningStockEntry.objects.create(
                    product=product,
                    warehouse=warehouse,
                    location=location,
                    batch_number=batch_no,
                    manufacturing_date=mfg_date,
                    expiry_date=exp_date,
                    quantity=qty,
                    unit_cost=cost,
                    reference_number=ref_no,
                    status="DRAFT",
                    created_by=user,
                )
                execute_opening_stock(entry, user)
                success_count += 1
                imported_pks.append(entry.pk)

        return success_count, skipped_count, imported_pks

    @classmethod
    def rollback(cls, record_ids):
        from apps.inventory.models import OpeningStockEntry
        with transaction.atomic():
            deleted_count, _ = OpeningStockEntry.objects.filter(id__in=record_ids).delete()
            return deleted_count


class StockMovementImportCategory(BaseImportCategory):
    category_id = "stock_movements"
    name = "Stock Movements"
    module_group = "Inventory"
    description = (
        "Historical stock transfers, warehouse receipts, and adjustments."
    )
    is_active = False
    phase = "Phase B2 Inventory"


class BatchInfoImportCategory(BaseImportCategory):
    category_id = "batch_info"
    name = "Batch & Lot Information"
    module_group = "Inventory"
    description = "Lot numbers, manufacturing dates, and QA clearance records."
    is_active = False
    phase = "Phase B2 Inventory"


class SalesOrderImportCategory(BaseImportCategory):
    category_id = "sales_orders"
    name = "Sales Orders & Line Items"
    module_group = "Sales"
    description = "Distributor sales bookings, HSN rates, and delivery dates."
    is_active = False
    phase = "Phase B4 Sales"


class ProductionBatchImportCategory(BaseImportCategory):
    category_id = "production_batches"
    name = "Production Batch Records"
    module_group = "Production"
    description = "Fryer shift logs, planned vs actual input/output, and scrap."
    is_active = False
    phase = "Phase B5 Production"


class OpeningBalanceImportCategory(BaseImportCategory):
    category_id = "opening_balances"
    name = "Ledger Opening Balances"
    module_group = "Accounts"
    description = "Customer and supplier accounts receivable/payable balances."
    is_active = False
    phase = "Phase B6 Accounts"


# ==============================================================================
# Global Registry
# ==============================================================================


class ImportRegistry:
    _registry: ClassVar[dict[str, type[BaseImportCategory]]] = {
        "users": UserImportCategory,
        "products": ProductImportCategory,
        "product_categories": ProductCategoryImportCategory,
        "customers": CustomerImportCategory,
        "suppliers": SupplierImportCategory,
        "uom": UOMImportCategory,
        "recipes_bom": BOMImportCategory,
        "opening_stock": OpeningStockImportCategory,
        "stock_movements": StockMovementImportCategory,
        "batch_info": BatchInfoImportCategory,
        "sales_orders": SalesOrderImportCategory,
        "production_batches": ProductionBatchImportCategory,
        "opening_balances": OpeningBalanceImportCategory,
    }

    @classmethod
    def get_category(cls, category_id: str) -> type[BaseImportCategory] | None:
        return cls._registry.get(category_id)

    @classmethod
    def get_all_categories(cls) -> list[type[BaseImportCategory]]:
        return list(cls._registry.values())

    @classmethod
    def get_active_categories(cls) -> list[type[BaseImportCategory]]:
        return [c for c in cls._registry.values() if c.is_active]

    @classmethod
    def get_upcoming_categories(cls) -> list[type[BaseImportCategory]]:
        return [c for c in cls._registry.values() if not c.is_active]
