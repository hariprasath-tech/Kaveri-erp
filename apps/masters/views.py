"""
Views for Kaveri Foods Master Data Management module.
Includes:
- Landing dashboard
- Product Category CRUD & tree view
- Unit of Measurement (UOM) & conversions
- Product Master listing, detail, and forms
- Customer Master listing, detail, and forms
- Supplier Master listing, detail, and forms
- Product Pricing management
- GST Tax Configuration
- Audit log viewer
- Excel and CSV exports with formula injection defense
"""

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from apps.masters.forms import (
    CustomerForm,
    GSTTaxConfigurationForm,
    ProductCategoryForm,
    ProductForm,
    ProductPriceForm,
    SupplierForm,
    UnitConversionForm,
    UnitForm,
)
from apps.masters.models import (
    Customer,
    GSTTaxConfiguration,
    MasterAuditLog,
    Product,
    ProductCategory,
    ProductPrice,
    Supplier,
    Unit,
    UnitConversion,
)
from apps.core.events import publish_erp_event
from apps.masters.permissions import (
    can_manage_master,
    can_view_master,
    can_view_sensitive_banking,
    require_master_manage,
    require_master_view,
)
from apps.masters.realtime import broadcast_master_event
from apps.masters.services import (
    export_queryset_to_csv,
    export_queryset_to_excel,
    log_master_event,
)

# ==============================================================================
# Master Data Dashboard
# ==============================================================================


@require_master_view("product")
def masters_dashboard_view(request):
    """Landing dashboard summarizing all master data metrics and shortcuts."""
    counts = {
        "products": Product.objects.count(),
        "active_products": Product.objects.filter(is_active=True).count(),
        "categories": ProductCategory.objects.count(),
        "units": Unit.objects.count(),
        "customers": Customer.objects.count(),
        "suppliers": Supplier.objects.count(),
        "pricing_rules": ProductPrice.objects.filter(is_active=True).count(),
        "tax_rules": GSTTaxConfiguration.objects.filter(is_active=True).count(),
    }
    recent_audits = MasterAuditLog.objects.select_related("user")[:8]
    recent_products = Product.objects.select_related("category", "base_uom").order_by("-created_at")[:5]

    context = {
        "active_nav": "masters",
        "counts": counts,
        "recent_audits": recent_audits,
        "recent_products": recent_products,
        "can_manage_products": can_manage_master(request.user, "product"),
        "can_manage_customers": can_manage_master(request.user, "customer"),
        "can_manage_suppliers": can_manage_master(request.user, "supplier"),
        "can_manage_pricing": can_manage_master(request.user, "pricing"),
        "can_manage_gst": can_manage_master(request.user, "gst"),
    }
    return render(request, "masters/dashboard.html", context)


# ==============================================================================
# Product Categories
# ==============================================================================


@require_master_view("category")
def category_list_view(request):
    search_q = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "all")

    qs = ProductCategory.objects.select_related("parent").annotate(product_count=Count("products"))
    if search_q:
        qs = qs.filter(Q(name__icontains=search_q) | Q(code__icontains=search_q))
    if status_filter == "active":
        qs = qs.filter(is_active=True)
    elif status_filter == "inactive":
        qs = qs.filter(is_active=False)

    context = {
        "active_nav": "masters",
        "categories": qs,
        "search_q": search_q,
        "status_filter": status_filter,
        "can_manage": can_manage_master(request.user, "category"),
    }
    return render(request, "masters/category_list.html", context)


@require_master_manage("category")
def category_create_view(request):
    if request.method == "POST":
        form = ProductCategoryForm(request.POST)
        if form.is_valid():
            cat = form.save(commit=False)
            cat.created_by = request.user
            cat.save()
            log_master_event(
                user=request.user,
                action="create",
                module="category",
                record_id=cat.pk,
                record_name=cat.name,
                changes={"code": cat.code, "name": cat.name},
                request=request,
            )
            publish_erp_event(
                module="category",
                action="create",
                record_id=cat.pk,
                extra={"code": cat.code, "name": cat.name},
            )
            messages.success(request, f"Category '{cat.name}' created successfully.")
            return redirect("masters:category_list")
    else:
        form = ProductCategoryForm()

    return render(request, "masters/category_form.html", {"form": form, "title": "Create Product Category", "active_nav": "masters"})


@require_master_manage("category")
def category_edit_view(request, pk):
    cat = get_object_or_404(ProductCategory, pk=pk)
    if request.method == "POST":
        form = ProductCategoryForm(request.POST, instance=cat)
        if form.is_valid():
            cat = form.save()
            log_master_event(
                user=request.user,
                action="update",
                module="category",
                record_id=cat.pk,
                record_name=cat.name,
                changes={"code": cat.code, "name": cat.name, "is_active": cat.is_active},
                request=request,
            )
            publish_erp_event(
                module="category",
                action="update",
                record_id=cat.pk,
                extra={"code": cat.code, "name": cat.name, "is_active": cat.is_active},
            )
            messages.success(request, f"Category '{cat.name}' updated successfully.")
            return redirect("masters:category_list")
    else:
        form = ProductCategoryForm(instance=cat)

    return render(request, "masters/category_form.html", {"form": form, "title": f"Edit Category: {cat.name}", "active_nav": "masters"})


@require_master_manage("category")
def category_toggle_active_view(request, pk):
    cat = get_object_or_404(ProductCategory, pk=pk)
    if request.method == "POST":
        cat.is_active = not cat.is_active
        cat.save()
        status_text = "activated" if cat.is_active else "deactivated"
        act = "update" if cat.is_active else "deactivate"
        log_master_event(
            user=request.user,
            action=act,
            module="category",
            record_id=cat.pk,
            record_name=cat.name,
            changes={"is_active": cat.is_active},
            request=request,
        )
        publish_erp_event(
            module="category",
            action=act,
            record_id=cat.pk,
            extra={"is_active": cat.is_active, "code": cat.code, "name": cat.name},
        )
        messages.success(request, f"Category '{cat.name}' has been {status_text}.")
    return redirect("masters:category_list")


# ==============================================================================
# Unit of Measurement (UOM) & Conversions
# ==============================================================================


@require_master_view("uom")
def uom_list_view(request):
    units = Unit.objects.all().order_by("measurement_type", "code")
    conversions = UnitConversion.objects.select_related("from_unit", "to_unit").order_by("from_unit__code")
    context = {
        "active_nav": "masters",
        "units": units,
        "conversions": conversions,
        "can_manage": can_manage_master(request.user, "uom"),
    }
    return render(request, "masters/uom_list.html", context)


@require_master_manage("uom")
def uom_create_view(request):
    if request.method == "POST":
        form = UnitForm(request.POST)
        if form.is_valid():
            unit = form.save(commit=False)
            unit.created_by = request.user
            unit.save()
            log_master_event(
                user=request.user,
                action="create",
                module="uom",
                record_id=unit.pk,
                record_name=unit.name,
                changes={"code": unit.code, "type": unit.measurement_type},
                request=request,
            )
            publish_erp_event(
                module="uom",
                action="create",
                record_id=unit.pk,
                extra={"code": unit.code, "name": unit.name, "type": unit.measurement_type},
            )
            messages.success(request, f"Unit '{unit.code}' created successfully.")
            return redirect("masters:uom_list")
    else:
        form = UnitForm()

    return render(request, "masters/uom_form.html", {"form": form, "title": "Create Unit of Measurement", "active_nav": "masters"})


@require_master_manage("uom")
def uom_edit_view(request, pk):
    unit = get_object_or_404(Unit, pk=pk)
    if request.method == "POST":
        form = UnitForm(request.POST, instance=unit)
        if form.is_valid():
            unit = form.save()
            log_master_event(
                user=request.user,
                action="update",
                module="uom",
                record_id=unit.pk,
                record_name=unit.name,
                changes={"code": unit.code, "precision": unit.decimal_precision, "is_active": unit.is_active},
                request=request,
            )
            publish_erp_event(
                module="uom",
                action="update",
                record_id=unit.pk,
                extra={"code": unit.code, "name": unit.name, "is_active": unit.is_active},
            )
            messages.success(request, f"Unit '{unit.code}' updated successfully.")
            return redirect("masters:uom_list")
    else:
        form = UnitForm(instance=unit)

    return render(request, "masters/uom_form.html", {"form": form, "title": f"Edit Unit: {unit.code}", "active_nav": "masters"})


@require_master_manage("uom")
def uom_conversion_create_view(request):
    if request.method == "POST":
        form = UnitConversionForm(request.POST)
        if form.is_valid():
            conv = form.save()
            log_master_event(
                user=request.user,
                action="create",
                module="uom",
                record_id=conv.pk,
                record_name=str(conv),
                changes={"from": conv.from_unit.code, "to": conv.to_unit.code, "factor": str(conv.conversion_factor)},
                request=request,
            )
            publish_erp_event(
                module="uom",
                action="create",
                record_id=conv.pk,
                extra={"type": "conversion", "from": conv.from_unit.code, "to": conv.to_unit.code},
            )
            messages.success(request, f"Conversion rule '{conv}' added successfully.")
            return redirect("masters:uom_list")
    else:
        form = UnitConversionForm()

    return render(request, "masters/conversion_form.html", {"form": form, "title": "Add Unit Conversion Rule", "active_nav": "masters"})


# ==============================================================================
# Product Master
# ==============================================================================


@require_master_view("product")
def product_list_view(request):
    search_q = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "")
    ptype = request.GET.get("type", "")
    status_filter = request.GET.get("status", "all")

    qs = Product.objects.select_related("category", "base_uom").order_by("code")

    if search_q:
        qs = qs.filter(
            Q(name__icontains=search_q)
            | Q(code__icontains=search_q)
            | Q(barcode__icontains=search_q)
            | Q(hsn_code__icontains=search_q)
        )
    if category_id:
        qs = qs.filter(category_id=category_id)
    if ptype:
        qs = qs.filter(product_type=ptype)
    if status_filter == "active":
        qs = qs.filter(is_active=True)
    elif status_filter == "inactive":
        qs = qs.filter(is_active=False)

    paginator = Paginator(qs, 15)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    categories = ProductCategory.objects.filter(is_active=True)
    product_types = Product.PRODUCT_TYPES

    context = {
        "active_nav": "masters",
        "page_obj": page_obj,
        "categories": categories,
        "product_types": product_types,
        "search_q": search_q,
        "category_id": category_id,
        "selected_type": ptype,
        "status_filter": status_filter,
        "total_count": paginator.count,
        "can_manage": can_manage_master(request.user, "product"),
    }
    return render(request, "masters/product_list.html", context)


@require_master_view("product")
def product_detail_view(request, pk):
    product = get_object_or_404(Product.objects.select_related("category", "base_uom", "created_by"), pk=pk)
    prices = product.prices.select_related("customer").order_by("-effective_from")
    audits = MasterAuditLog.objects.filter(module="product", record_id=str(product.pk)).select_related("user")[:6]

    context = {
        "active_nav": "masters",
        "product": product,
        "prices": prices,
        "audits": audits,
        "can_manage": can_manage_master(request.user, "product"),
    }
    return render(request, "masters/product_detail.html", context)


@require_master_manage("product")
def product_create_view(request):
    if request.method == "POST":
        form = ProductForm(request.POST)
        if form.is_valid():
            prod = form.save(commit=False)
            prod.created_by = request.user
            prod.save()
            log_master_event(
                user=request.user,
                action="create",
                module="product",
                record_id=prod.pk,
                record_name=prod.name,
                changes={"code": prod.code, "name": prod.name, "type": prod.product_type},
                request=request,
            )
            broadcast_master_event(
                module="product",
                action="create",
                record_id=prod.pk,
                record_version=prod.updated_at.isoformat(),
            )
            messages.success(request, f"Product '{prod.name}' [{prod.code}] created successfully.")
            return redirect("masters:product_detail", pk=prod.pk)
    else:
        form = ProductForm()

    return render(request, "masters/product_form.html", {"form": form, "title": "Create Product SKU", "active_nav": "masters"})


@require_master_manage("product")
def product_edit_view(request, pk):
    prod = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, instance=prod)
        if form.is_valid():
            prod = form.save()
            log_master_event(
                user=request.user,
                action="update",
                module="product",
                record_id=prod.pk,
                record_name=prod.name,
                changes={"code": prod.code, "cost": str(prod.standard_cost), "price": str(prod.standard_price)},
                request=request,
            )
            broadcast_master_event(
                module="product",
                action="update",
                record_id=prod.pk,
                record_version=prod.updated_at.isoformat(),
            )
            messages.success(request, f"Product '{prod.name}' updated successfully.")
            return redirect("masters:product_detail", pk=prod.pk)
    else:
        form = ProductForm(instance=prod)

    return render(request, "masters/product_form.html", {"form": form, "title": f"Edit Product: {prod.code}", "active_nav": "masters"})


@require_master_manage("product")
def product_toggle_active_view(request, pk):
    prod = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        prod.is_active = not prod.is_active
        prod.save()
        status_text = "activated" if prod.is_active else "deactivated"
        log_master_event(
            user=request.user,
            action="deactivate" if not prod.is_active else "update",
            module="product",
            record_id=prod.pk,
            record_name=prod.name,
            changes={"is_active": prod.is_active},
            request=request,
        )
        broadcast_master_event(
            module="product",
            action="update" if prod.is_active else "deactivate",
            record_id=prod.pk,
            record_version=prod.updated_at.isoformat(),
        )
        messages.success(request, f"Product '{prod.name}' has been {status_text}.")
    return redirect("masters:product_detail", pk=prod.pk)


# ==============================================================================
# Customer Master
# ==============================================================================


@require_master_view("customer")
def customer_list_view(request):
    search_q = request.GET.get("q", "").strip()
    cust_type = request.GET.get("type", "")
    price_tier = request.GET.get("tier", "")
    status_filter = request.GET.get("status", "all")

    qs = Customer.objects.all().order_by("name")
    if search_q:
        qs = qs.filter(
            Q(name__icontains=search_q)
            | Q(code__icontains=search_q)
            | Q(phone__icontains=search_q)
            | Q(gstin__icontains=search_q)
            | Q(city__icontains=search_q)
        )
    if cust_type:
        qs = qs.filter(customer_type=cust_type)
    if price_tier:
        qs = qs.filter(price_tier=price_tier)
    if status_filter == "active":
        qs = qs.filter(is_active=True)
    elif status_filter == "inactive":
        qs = qs.filter(is_active=False)

    paginator = Paginator(qs, 15)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "active_nav": "masters",
        "page_obj": page_obj,
        "customer_types": Customer.CUSTOMER_TYPES,
        "price_tiers": Customer.PRICE_TIERS,
        "search_q": search_q,
        "selected_type": cust_type,
        "selected_tier": price_tier,
        "status_filter": status_filter,
        "total_count": paginator.count,
        "can_manage": can_manage_master(request.user, "customer"),
    }
    return render(request, "masters/customer_list.html", context)


@require_master_view("customer")
def customer_detail_view(request, pk):
    if pk == 0:
        from apps.core.fixtures import get_customer_preview_detail
        customer = get_customer_preview_detail()
        prices = []
        audits = []
        is_preview = True
    else:
        customer = get_object_or_404(Customer, pk=pk)
        prices = customer.custom_prices.select_related("product").order_by("-effective_from")
        audits = MasterAuditLog.objects.filter(module="customer", record_id=str(customer.pk)).select_related("user")[:6]
        is_preview = False

    context = {
        "active_nav": "masters",
        "customer": customer,
        "prices": prices,
        "audits": audits,
        "is_preview": is_preview,
        "can_manage": can_manage_master(request.user, "customer"),
    }
    return render(request, "masters/customer_detail.html", context)


@require_master_manage("customer")
def customer_create_view(request):
    if request.method == "POST":
        form = CustomerForm(request.POST)
        if form.is_valid():
            cust = form.save(commit=False)
            cust.created_by = request.user
            cust.save()
            log_master_event(
                user=request.user,
                action="create",
                module="customer",
                record_id=cust.pk,
                record_name=cust.name,
                changes={"code": cust.code, "name": cust.name, "gstin": cust.gstin},
                request=request,
            )
            publish_erp_event(
                module="customer",
                action="create",
                record_id=cust.pk,
                record_version=cust.updated_at.isoformat(),
                extra={"code": cust.code, "name": cust.name, "type": cust.customer_type},
            )
            messages.success(request, f"Customer '{cust.name}' created successfully.")
            return redirect("masters:customer_detail", pk=cust.pk)
    else:
        form = CustomerForm()

    return render(request, "masters/customer_form.html", {"form": form, "title": "Create Customer Record", "active_nav": "masters"})


@require_master_manage("customer")
def customer_edit_view(request, pk):
    cust = get_object_or_404(Customer, pk=pk)
    if request.method == "POST":
        form = CustomerForm(request.POST, instance=cust)
        if form.is_valid():
            cust = form.save()
            log_master_event(
                user=request.user,
                action="update",
                module="customer",
                record_id=cust.pk,
                record_name=cust.name,
                changes={"code": cust.code, "credit_limit": str(cust.credit_limit), "price_tier": cust.price_tier},
                request=request,
            )
            publish_erp_event(
                module="customer",
                action="update",
                record_id=cust.pk,
                record_version=cust.updated_at.isoformat(),
                extra={"code": cust.code, "name": cust.name, "is_active": cust.is_active},
            )
            messages.success(request, f"Customer '{cust.name}' updated successfully.")
            return redirect("masters:customer_detail", pk=cust.pk)
    else:
        form = CustomerForm(instance=cust)

    return render(request, "masters/customer_form.html", {"form": form, "title": f"Edit Customer: {cust.name}", "active_nav": "masters"})


@require_master_manage("customer")
def customer_toggle_active_view(request, pk):
    cust = get_object_or_404(Customer, pk=pk)
    if request.method == "POST":
        cust.is_active = not cust.is_active
        cust.save()
        status_text = "activated" if cust.is_active else "deactivated"
        act = "update" if cust.is_active else "deactivate"
        log_master_event(
            user=request.user,
            action=act,
            module="customer",
            record_id=cust.pk,
            record_name=cust.name,
            changes={"is_active": cust.is_active},
            request=request,
        )
        publish_erp_event(
            module="customer",
            action=act,
            record_id=cust.pk,
            record_version=cust.updated_at.isoformat(),
            extra={"code": cust.code, "name": cust.name, "is_active": cust.is_active},
        )
        messages.success(request, f"Customer '{cust.name}' has been {status_text}.")
    return redirect("masters:customer_detail", pk=cust.pk)


# ==============================================================================
# Supplier Master
# ==============================================================================


@require_master_view("supplier")
def supplier_list_view(request):
    search_q = request.GET.get("q", "").strip()
    sup_type = request.GET.get("type", "")
    status_filter = request.GET.get("status", "all")

    qs = Supplier.objects.all().order_by("name")
    if search_q:
        qs = qs.filter(
            Q(name__icontains=search_q)
            | Q(code__icontains=search_q)
            | Q(phone__icontains=search_q)
            | Q(gstin__icontains=search_q)
            | Q(pan__icontains=search_q)
            | Q(city__icontains=search_q)
        )
    if sup_type:
        qs = qs.filter(supplier_type=sup_type)
    if status_filter == "active":
        qs = qs.filter(is_active=True)
    elif status_filter == "inactive":
        qs = qs.filter(is_active=False)

    paginator = Paginator(qs, 15)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "active_nav": "masters",
        "page_obj": page_obj,
        "supplier_types": Supplier.SUPPLIER_TYPES,
        "search_q": search_q,
        "selected_type": sup_type,
        "status_filter": status_filter,
        "total_count": paginator.count,
        "can_manage": can_manage_master(request.user, "supplier"),
    }
    return render(request, "masters/supplier_list.html", context)


@require_master_view("supplier")
def supplier_detail_view(request, pk):
    if pk == 0:
        from apps.core.fixtures import get_supplier_preview_detail
        supplier = get_supplier_preview_detail()
        audits = []
        is_preview = True
    else:
        supplier = get_object_or_404(Supplier, pk=pk)
        audits = MasterAuditLog.objects.filter(module="supplier", record_id=str(supplier.pk)).select_related("user")[:6]
        is_preview = False

    context = {
        "active_nav": "masters",
        "supplier": supplier,
        "audits": audits,
        "is_preview": is_preview,
        "can_manage": can_manage_master(request.user, "supplier"),
        "can_view_banking": can_view_sensitive_banking(request.user),
    }
    return render(request, "masters/supplier_detail.html", context)


@require_master_manage("supplier")
def supplier_create_view(request):
    if request.method == "POST":
        form = SupplierForm(request.POST)
        if form.is_valid():
            sup = form.save(commit=False)
            sup.created_by = request.user
            sup.save()
            log_master_event(
                user=request.user,
                action="create",
                module="supplier",
                record_id=sup.pk,
                record_name=sup.name,
                changes={"code": sup.code, "name": sup.name, "gstin": sup.gstin},
                request=request,
            )
            publish_erp_event(
                module="supplier",
                action="create",
                record_id=sup.pk,
                record_version=sup.updated_at.isoformat(),
                extra={"code": sup.code, "name": sup.name, "type": sup.supplier_type},
            )
            messages.success(request, f"Supplier '{sup.name}' created successfully.")
            return redirect("masters:supplier_detail", pk=sup.pk)
    else:
        form = SupplierForm()

    return render(request, "masters/supplier_form.html", {"form": form, "title": "Create Supplier Master", "active_nav": "masters"})


@require_master_manage("supplier")
def supplier_edit_view(request, pk):
    sup = get_object_or_404(Supplier, pk=pk)
    if request.method == "POST":
        form = SupplierForm(request.POST, instance=sup)
        if form.is_valid():
            sup = form.save()
            log_master_event(
                user=request.user,
                action="update",
                module="supplier",
                record_id=sup.pk,
                record_name=sup.name,
                changes={"code": sup.code, "payment_terms": sup.payment_terms},
                request=request,
            )
            publish_erp_event(
                module="supplier",
                action="update",
                record_id=sup.pk,
                record_version=sup.updated_at.isoformat(),
                extra={"code": sup.code, "name": sup.name, "is_active": sup.is_active},
            )
            messages.success(request, f"Supplier '{sup.name}' updated successfully.")
            return redirect("masters:supplier_detail", pk=sup.pk)
    else:
        form = SupplierForm(instance=sup)

    return render(request, "masters/supplier_form.html", {"form": form, "title": f"Edit Supplier: {sup.name}", "active_nav": "masters"})


@require_master_manage("supplier")
def supplier_toggle_active_view(request, pk):
    sup = get_object_or_404(Supplier, pk=pk)
    if request.method == "POST":
        sup.is_active = not sup.is_active
        sup.save()
        status_text = "activated" if sup.is_active else "deactivated"
        act = "update" if sup.is_active else "deactivate"
        log_master_event(
            user=request.user,
            action=act,
            module="supplier",
            record_id=sup.pk,
            record_name=sup.name,
            changes={"is_active": sup.is_active},
            request=request,
        )
        publish_erp_event(
            module="supplier",
            action=act,
            record_id=sup.pk,
            record_version=sup.updated_at.isoformat(),
            extra={"code": sup.code, "name": sup.name, "is_active": sup.is_active},
        )
        messages.success(request, f"Supplier '{sup.name}' has been {status_text}.")
    return redirect("masters:supplier_detail", pk=sup.pk)


# ==============================================================================
# Product Pricing
# ==============================================================================


@require_master_view("pricing")
def pricing_list_view(request):
    search_q = request.GET.get("q", "").strip()
    price_type = request.GET.get("type", "")
    status_filter = request.GET.get("status", "all")

    qs = ProductPrice.objects.select_related("product", "customer").order_by("-effective_from", "product__code")
    if search_q:
        qs = qs.filter(
            Q(product__name__icontains=search_q)
            | Q(product__code__icontains=search_q)
            | Q(customer__name__icontains=search_q)
        )
    if price_type:
        qs = qs.filter(price_type=price_type)
    if status_filter == "active":
        qs = qs.filter(is_active=True)
    elif status_filter == "inactive":
        qs = qs.filter(is_active=False)

    paginator = Paginator(qs, 20)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "active_nav": "masters",
        "page_obj": page_obj,
        "price_types": ProductPrice.PRICE_TYPES,
        "search_q": search_q,
        "selected_type": price_type,
        "status_filter": status_filter,
        "total_count": paginator.count,
        "can_manage": can_manage_master(request.user, "pricing"),
    }
    return render(request, "masters/pricing_list.html", context)


@require_master_manage("pricing")
def pricing_create_view(request):
    if request.method == "POST":
        form = ProductPriceForm(request.POST)
        if form.is_valid():
            price = form.save(commit=False)
            price.created_by = request.user
            price.save()
            log_master_event(
                user=request.user,
                action="pricing_change",
                module="pricing",
                record_id=price.pk,
                record_name=str(price),
                changes={"product": price.product.code, "rate": str(price.rate), "type": price.price_type},
                request=request,
            )
            publish_erp_event(
                module="pricing",
                action="create",
                record_id=price.pk,
                extra={"product": price.product.code, "rate": str(price.rate), "type": price.price_type},
            )
            messages.success(request, f"Pricing rule for '{price.product.code}' saved successfully.")
            return redirect("masters:pricing_list")
    else:
        form = ProductPriceForm()

    return render(request, "masters/pricing_form.html", {"form": form, "title": "Configure Product Pricing Rule", "active_nav": "masters"})


@require_master_manage("pricing")
def pricing_edit_view(request, pk):
    price = get_object_or_404(ProductPrice, pk=pk)
    if request.method == "POST":
        form = ProductPriceForm(request.POST, instance=price)
        if form.is_valid():
            price = form.save()
            log_master_event(
                user=request.user,
                action="pricing_change",
                module="pricing",
                record_id=price.pk,
                record_name=str(price),
                changes={"rate": str(price.rate), "effective_to": str(price.effective_to)},
                request=request,
            )
            publish_erp_event(
                module="pricing",
                action="update",
                record_id=price.pk,
                extra={"product": price.product.code, "rate": str(price.rate), "is_active": price.is_active},
            )
            messages.success(request, f"Pricing rule for '{price.product.code}' updated successfully.")
            return redirect("masters:pricing_list")
    else:
        form = ProductPriceForm(instance=price)

    return render(request, "masters/pricing_form.html", {"form": form, "title": f"Edit Pricing Rule: {price.product.code}", "active_nav": "masters"})


# ==============================================================================
# GST Tax Configuration
# ==============================================================================


@require_master_view("gst")
def gst_list_view(request):
    tax_configs = GSTTaxConfiguration.objects.all().order_by("-effective_from", "hsn_code")
    context = {
        "active_nav": "masters",
        "tax_configs": tax_configs,
        "can_manage": can_manage_master(request.user, "gst"),
    }
    return render(request, "masters/gst_list.html", context)


@require_master_manage("gst")
def gst_create_view(request):
    if request.method == "POST":
        form = GSTTaxConfigurationForm(request.POST)
        if form.is_valid():
            gst = form.save(commit=False)
            gst.created_by = request.user
            gst.save()
            log_master_event(
                user=request.user,
                action="tax_change",
                module="gst",
                record_id=gst.pk,
                record_name=str(gst),
                changes={"hsn": gst.hsn_code, "rate": str(gst.gst_rate)},
                request=request,
            )
            publish_erp_event(
                module="gst",
                action="create",
                record_id=gst.pk,
                extra={"hsn": gst.hsn_code, "rate": str(gst.gst_rate)},
            )
            messages.success(request, f"GST Tax rule for HSN '{gst.hsn_code}' created successfully.")
            return redirect("masters:gst_list")
    else:
        form = GSTTaxConfigurationForm()

    return render(request, "masters/gst_form.html", {"form": form, "title": "Create GST Tax Configuration", "active_nav": "masters"})


@require_master_manage("gst")
def gst_edit_view(request, pk):
    gst = get_object_or_404(GSTTaxConfiguration, pk=pk)
    if request.method == "POST":
        form = GSTTaxConfigurationForm(request.POST, instance=gst)
        if form.is_valid():
            gst = form.save()
            log_master_event(
                user=request.user,
                action="tax_change",
                module="gst",
                record_id=gst.pk,
                record_name=str(gst),
                changes={"hsn": gst.hsn_code, "rate": str(gst.gst_rate), "effective_to": str(gst.effective_to)},
                request=request,
            )
            publish_erp_event(
                module="gst",
                action="update",
                record_id=gst.pk,
                extra={"hsn": gst.hsn_code, "rate": str(gst.gst_rate), "is_active": gst.is_active},
            )
            messages.success(request, f"GST Tax rule for HSN '{gst.hsn_code}' updated successfully.")
            return redirect("masters:gst_list")
    else:
        form = GSTTaxConfigurationForm(instance=gst)

    return render(request, "masters/gst_form.html", {"form": form, "title": f"Edit GST Tax Rule: {gst.hsn_code}", "active_nav": "masters"})


# ==============================================================================
# Master Audit Log Viewer
# ==============================================================================


@require_master_view("audit")
def audit_log_list_view(request):
    module_filter = request.GET.get("module", "")
    action_filter = request.GET.get("action", "")
    search_q = request.GET.get("q", "").strip()

    qs = MasterAuditLog.objects.select_related("user").order_by("-created_at")
    if module_filter:
        qs = qs.filter(module=module_filter)
    if action_filter:
        qs = qs.filter(action=action_filter)
    if search_q:
        qs = qs.filter(
            Q(record_id__icontains=search_q)
            | Q(record_name__icontains=search_q)
            | Q(user__username__icontains=search_q)
        )

    paginator = Paginator(qs, 25)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "active_nav": "masters",
        "page_obj": page_obj,
        "modules": MasterAuditLog.MODULE_CHOICES,
        "actions": MasterAuditLog.ACTION_CHOICES,
        "selected_module": module_filter,
        "selected_action": action_filter,
        "search_q": search_q,
        "total_count": paginator.count,
    }
    return render(request, "masters/audit_list.html", context)


# ==============================================================================
# Excel and CSV Export View
# ==============================================================================


def master_export_view(request, module: str, fmt: str):
    """
    Exports filtered or complete master records into XLSX or CSV.
    Enforces master view permissions and sanitizes text against formula injection.
    """
    if not can_view_master(request.user, module):
        messages.error(request, f"You do not have permission to export {module} records.")
        return redirect("masters:dashboard")

    if fmt not in ["xlsx", "csv"]:
        raise Http404("Unsupported export format.")

    rows = []
    headers = []
    title = ""

    if module == "products":
        title = "Products Master"
        headers = ["SKU Code", "Product Name", "Category", "Type", "Base UOM", "HSN Code", "GST %", "Min Stock", "Reorder Level", "Std Cost (₹)", "Std Price (₹)", "Barcode", "Active Status"]
        qs = Product.objects.select_related("category", "base_uom").order_by("code")
        for p in qs:
            rows.append([
                p.code,
                p.name,
                p.category.name,
                p.get_product_type_display(),
                p.base_uom.code,
                p.hsn_code,
                p.gst_percentage,
                p.min_stock_level,
                p.reorder_level,
                p.standard_cost,
                p.standard_price,
                p.barcode,
                "Active" if p.is_active else "Inactive",
            ])

    elif module == "categories":
        title = "Product Categories"
        headers = ["Category Code", "Category Name", "Parent Category", "Description", "Active Status"]
        qs = ProductCategory.objects.select_related("parent").order_by("code")
        for c in qs:
            rows.append([
                c.code,
                c.name,
                c.parent.name if c.parent else "",
                c.description,
                "Active" if c.is_active else "Inactive",
            ])

    elif module == "uom":
        title = "Units of Measurement"
        headers = ["Unit Code", "Unit Name", "Symbol", "Measurement Type", "Decimal Precision", "Active Status"]
        qs = Unit.objects.all().order_by("code")
        for u in qs:
            rows.append([
                u.code,
                u.name,
                u.symbol,
                u.get_measurement_type_display(),
                u.decimal_precision,
                "Active" if u.is_active else "Inactive",
            ])

    elif module == "customers":
        title = "Customer Master"
        headers = ["Customer Code", "Customer Name", "Type", "Contact Person", "Phone", "Email", "City", "State", "PIN Code", "GSTIN", "State Code", "Credit Limit (₹)", "Payment Terms", "Price Tier", "Active Status"]
        qs = Customer.objects.all().order_by("code")
        for c in qs:
            rows.append([
                c.code,
                c.name,
                c.get_customer_type_display(),
                c.contact_person,
                c.phone,
                c.email,
                c.city,
                c.state,
                c.pin_code,
                c.gstin,
                c.state_code,
                c.credit_limit,
                c.payment_terms,
                c.get_price_tier_display(),
                "Active" if c.is_active else "Inactive",
            ])

    elif module == "suppliers":
        title = "Supplier Master"
        headers = ["Supplier Code", "Supplier Name", "Type", "Contact Person", "Phone", "Email", "City", "State", "PIN Code", "GSTIN", "PAN", "Payment Terms", "Active Status"]
        qs = Supplier.objects.all().order_by("code")
        for s in qs:
            rows.append([
                s.code,
                s.name,
                s.get_supplier_type_display(),
                s.contact_person,
                s.phone,
                s.email,
                s.city,
                s.state,
                s.pin_code,
                s.gstin,
                s.pan,
                s.payment_terms,
                "Active" if s.is_active else "Inactive",
            ])

    elif module == "pricing":
        title = "Product Pricing Rules"
        headers = ["Product SKU", "Product Name", "Price Type", "Customer", "Price Tier", "Rate (₹)", "Effective From", "Effective To", "Active Status"]
        qs = ProductPrice.objects.select_related("product", "customer").order_by("-effective_from", "product__code")
        for pr in qs:
            rows.append([
                pr.product.code,
                pr.product.name,
                pr.get_price_type_display(),
                pr.customer.name if pr.customer else "",
                pr.get_price_tier_display() if pr.price_tier else "",
                pr.rate,
                str(pr.effective_from),
                str(pr.effective_to) if pr.effective_to else "Open",
                "Active" if pr.is_active else "Inactive",
            ])
    else:
        raise Http404("Unknown module for export.")

    # Audit the export event
    log_master_event(
        user=request.user,
        action="export",
        module=module.rstrip("s"),
        record_id=fmt,
        record_name=f"{title} ({len(rows)} records)",
        changes={"format": fmt, "count": len(rows)},
        request=request,
    )

    if fmt == "xlsx":
        content = export_queryset_to_excel(title, headers, rows, user=request.user)
        response = HttpResponse(
            content,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = f'attachment; filename="kaveri_{module}_export.xlsx"'
        return response
    else:
        csv_data = export_queryset_to_csv(headers, rows)
        response = HttpResponse(csv_data, content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="kaveri_{module}_export.csv"'
        return response
