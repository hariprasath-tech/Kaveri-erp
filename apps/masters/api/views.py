"""
DRF ViewSets for Master Data endpoints.
Integrates with permission controls, audit logging, zero-float Decimal formatting, and real-time WebSocket event dispatch.
"""

from decimal import Decimal

from django.db.models import Count, Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.events import publish_erp_event
from apps.masters.api.permissions import HasMasterPermission
from apps.masters.api.serializers import (
    CustomerDetailSerializer,
    CustomerListSerializer,
    CustomerWriteSerializer,
    GSTTaxConfigurationSerializer,
    GSTTaxConfigurationWriteSerializer,
    ProductCategorySerializer,
    ProductCategoryWriteSerializer,
    ProductDetailSerializer,
    ProductListSerializer,
    ProductPriceDetailSerializer,
    ProductPriceListSerializer,
    ProductPriceWriteSerializer,
    ProductWriteSerializer,
    SupplierDetailSerializer,
    SupplierListSerializer,
    SupplierWriteSerializer,
    UnitSerializer,
    UnitWriteSerializer,
)
from apps.masters.models import (
    Customer,
    GSTTaxConfiguration,
    Product,
    ProductCategory,
    ProductPrice,
    Supplier,
    Unit,
)
from apps.masters.services import log_master_event

# ==============================================================================
# Product ViewSet
# ==============================================================================


class ProductViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Product Master.
    Enforces role permissions, audit trails, and real-time WebSocket event dispatch.
    """

    module_name = "product"
    permission_classes = (IsAuthenticated, HasMasterPermission)
    queryset = Product.objects.select_related("category", "base_uom", "created_by").order_by("code")

    def get_serializer_class(self):
        if self.action == "list":
            return ProductListSerializer
        if self.action == "retrieve":
            return ProductDetailSerializer
        return ProductWriteSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params

        search_q = params.get("q", "").strip()
        if search_q:
            qs = qs.filter(
                Q(name__icontains=search_q)
                | Q(code__icontains=search_q)
                | Q(barcode__icontains=search_q)
                | Q(hsn_code__icontains=search_q)
            )

        cat_id = params.get("category")
        if cat_id:
            qs = qs.filter(category_id=cat_id)

        ptype = params.get("type")
        if ptype:
            qs = qs.filter(product_type=ptype)

        status_param = params.get("status", "all").lower()
        if status_param == "active":
            qs = qs.filter(is_active=True)
        elif status_param == "inactive":
            qs = qs.filter(is_active=False)

        return qs

    def perform_create(self, serializer):
        prod = serializer.save(created_by=self.request.user)
        log_master_event(
            user=self.request.user,
            action="create",
            module="product",
            record_id=prod.pk,
            record_name=prod.name,
            changes={"code": prod.code, "name": prod.name, "source": "api"},
            request=self.request,
        )
        publish_erp_event(
            module="product",
            action="create",
            record_id=prod.pk,
            record_version=prod.updated_at.isoformat(),
            extra={"code": prod.code, "name": prod.name},
        )

    def perform_update(self, serializer):
        prod = serializer.save()
        log_master_event(
            user=self.request.user,
            action="update",
            module="product",
            record_id=prod.pk,
            record_name=prod.name,
            changes={"code": prod.code, "source": "api"},
            request=self.request,
        )
        publish_erp_event(
            module="product",
            action="update",
            record_id=prod.pk,
            record_version=prod.updated_at.isoformat(),
            extra={"code": prod.code, "name": prod.name},
        )

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save()
        log_master_event(
            user=self.request.user,
            action="deactivate",
            module="product",
            record_id=instance.pk,
            record_name=instance.name,
            changes={"is_active": False, "source": "api"},
            request=self.request,
        )
        publish_erp_event(
            module="product",
            action="deactivate",
            record_id=instance.pk,
            record_version=instance.updated_at.isoformat(),
            extra={"is_active": False, "code": instance.code},
        )

    @action(detail=True, methods=["post"], url_path="toggle-active")
    def toggle_active(self, request, pk=None):
        prod = self.get_object()
        prod.is_active = not prod.is_active
        prod.save()
        act = "update" if prod.is_active else "deactivate"
        log_master_event(
            user=request.user,
            action=act,
            module="product",
            record_id=prod.pk,
            record_name=prod.name,
            changes={"is_active": prod.is_active, "source": "api_toggle"},
            request=request,
        )
        publish_erp_event(
            module="product",
            action=act,
            record_id=prod.pk,
            record_version=prod.updated_at.isoformat(),
            extra={"is_active": prod.is_active, "code": prod.code},
        )
        serializer = ProductDetailSerializer(prod)
        return Response(serializer.data, status=status.HTTP_200_OK)


# ==============================================================================
# Category ViewSet
# ==============================================================================


class ProductCategoryViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Product Categories.
    """

    module_name = "category"
    permission_classes = (IsAuthenticated, HasMasterPermission)
    queryset = ProductCategory.objects.select_related("parent").order_by("code")

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return ProductCategoryWriteSerializer
        return ProductCategorySerializer

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        search_q = params.get("q", "").strip()
        if search_q:
            qs = qs.filter(Q(name__icontains=search_q) | Q(code__icontains=search_q))
        status_param = params.get("status", "all").lower()
        if status_param == "active":
            qs = qs.filter(is_active=True)
        elif status_param == "inactive":
            qs = qs.filter(is_active=False)
        return qs

    def perform_create(self, serializer):
        cat = serializer.save(created_by=self.request.user)
        log_master_event(
            user=self.request.user,
            action="create",
            module="category",
            record_id=cat.pk,
            record_name=cat.name,
            changes={"code": cat.code, "source": "api"},
            request=self.request,
        )
        publish_erp_event(
            module="category",
            action="create",
            record_id=cat.pk,
            extra={"code": cat.code, "name": cat.name},
        )

    def perform_update(self, serializer):
        cat = serializer.save()
        log_master_event(
            user=self.request.user,
            action="update",
            module="category",
            record_id=cat.pk,
            record_name=cat.name,
            changes={"code": cat.code, "source": "api"},
            request=self.request,
        )
        publish_erp_event(
            module="category",
            action="update",
            record_id=cat.pk,
            extra={"code": cat.code, "name": cat.name, "is_active": cat.is_active},
        )

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save()
        publish_erp_event(
            module="category",
            action="deactivate",
            record_id=instance.pk,
            extra={"is_active": False, "code": instance.code},
        )


# ==============================================================================
# Unit of Measurement ViewSet
# ==============================================================================


class UnitViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Unit of Measurement (UOM).
    """

    module_name = "uom"
    permission_classes = (IsAuthenticated, HasMasterPermission)
    queryset = Unit.objects.all().order_by("code")

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return UnitWriteSerializer
        return UnitSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        search_q = params.get("q", "").strip()
        if search_q:
            qs = qs.filter(Q(name__icontains=search_q) | Q(code__icontains=search_q) | Q(symbol__icontains=search_q))
        status_param = params.get("status", "all").lower()
        if status_param == "active":
            qs = qs.filter(is_active=True)
        elif status_param == "inactive":
            qs = qs.filter(is_active=False)
        return qs

    def perform_create(self, serializer):
        unit = serializer.save(created_by=self.request.user)
        log_master_event(
            user=self.request.user,
            action="create",
            module="uom",
            record_id=unit.pk,
            record_name=unit.name,
            changes={"code": unit.code, "source": "api"},
            request=self.request,
        )
        publish_erp_event(
            module="uom",
            action="create",
            record_id=unit.pk,
            extra={"code": unit.code, "name": unit.name},
        )

    def perform_update(self, serializer):
        unit = serializer.save()
        log_master_event(
            user=self.request.user,
            action="update",
            module="uom",
            record_id=unit.pk,
            record_name=unit.name,
            changes={"code": unit.code, "source": "api"},
            request=self.request,
        )
        publish_erp_event(
            module="uom",
            action="update",
            record_id=unit.pk,
            extra={"code": unit.code, "name": unit.name, "is_active": unit.is_active},
        )


# ==============================================================================
# Customer ViewSet
# ==============================================================================


class CustomerViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Customer Master.
    """

    module_name = "customer"
    permission_classes = (IsAuthenticated, HasMasterPermission)
    queryset = Customer.objects.all().order_by("name")

    def get_serializer_class(self):
        if self.action == "list":
            return CustomerListSerializer
        if self.action == "retrieve":
            return CustomerDetailSerializer
        return CustomerWriteSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        search_q = params.get("q", "").strip()
        if search_q:
            qs = qs.filter(
                Q(name__icontains=search_q)
                | Q(code__icontains=search_q)
                | Q(phone__icontains=search_q)
                | Q(gstin__icontains=search_q)
                | Q(city__icontains=search_q)
            )
        cust_type = params.get("type")
        if cust_type:
            qs = qs.filter(customer_type=cust_type)
        status_param = params.get("status", "all").lower()
        if status_param == "active":
            qs = qs.filter(is_active=True)
        elif status_param == "inactive":
            qs = qs.filter(is_active=False)
        return qs

    def perform_create(self, serializer):
        cust = serializer.save(created_by=self.request.user)
        log_master_event(
            user=self.request.user,
            action="create",
            module="customer",
            record_id=cust.pk,
            record_name=cust.name,
            changes={"code": cust.code, "name": cust.name, "source": "api"},
            request=self.request,
        )
        publish_erp_event(
            module="customer",
            action="create",
            record_id=cust.pk,
            record_version=cust.updated_at.isoformat(),
            extra={"code": cust.code, "name": cust.name},
        )

    def perform_update(self, serializer):
        cust = serializer.save()
        log_master_event(
            user=self.request.user,
            action="update",
            module="customer",
            record_id=cust.pk,
            record_name=cust.name,
            changes={"code": cust.code, "source": "api"},
            request=self.request,
        )
        publish_erp_event(
            module="customer",
            action="update",
            record_id=cust.pk,
            record_version=cust.updated_at.isoformat(),
            extra={"code": cust.code, "name": cust.name, "is_active": cust.is_active},
        )

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save()
        publish_erp_event(
            module="customer",
            action="deactivate",
            record_id=instance.pk,
            record_version=instance.updated_at.isoformat(),
            extra={"is_active": False, "code": instance.code},
        )


# ==============================================================================
# Supplier ViewSet
# ==============================================================================


class SupplierViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Supplier Master.
    Enforces masking of sensitive banking fields unless authorized.
    """

    module_name = "supplier"
    permission_classes = (IsAuthenticated, HasMasterPermission)
    queryset = Supplier.objects.all().order_by("name")

    def get_serializer_class(self):
        if self.action == "list":
            return SupplierListSerializer
        if self.action == "retrieve":
            return SupplierDetailSerializer
        return SupplierWriteSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        search_q = params.get("q", "").strip()
        if search_q:
            qs = qs.filter(
                Q(name__icontains=search_q)
                | Q(code__icontains=search_q)
                | Q(phone__icontains=search_q)
                | Q(gstin__icontains=search_q)
                | Q(city__icontains=search_q)
            )
        sup_type = params.get("type")
        if sup_type:
            qs = qs.filter(supplier_type=sup_type)
        status_param = params.get("status", "all").lower()
        if status_param == "active":
            qs = qs.filter(is_active=True)
        elif status_param == "inactive":
            qs = qs.filter(is_active=False)
        return qs

    def perform_create(self, serializer):
        sup = serializer.save(created_by=self.request.user)
        log_master_event(
            user=self.request.user,
            action="create",
            module="supplier",
            record_id=sup.pk,
            record_name=sup.name,
            changes={"code": sup.code, "source": "api"},
            request=self.request,
        )
        publish_erp_event(
            module="supplier",
            action="create",
            record_id=sup.pk,
            record_version=sup.updated_at.isoformat(),
            extra={"code": sup.code, "name": sup.name},
        )

    def perform_update(self, serializer):
        sup = serializer.save()
        log_master_event(
            user=self.request.user,
            action="update",
            module="supplier",
            record_id=sup.pk,
            record_name=sup.name,
            changes={"code": sup.code, "source": "api"},
            request=self.request,
        )
        publish_erp_event(
            module="supplier",
            action="update",
            record_id=sup.pk,
            record_version=sup.updated_at.isoformat(),
            extra={"code": sup.code, "name": sup.name, "is_active": sup.is_active},
        )

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save()
        publish_erp_event(
            module="supplier",
            action="deactivate",
            record_id=instance.pk,
            record_version=instance.updated_at.isoformat(),
            extra={"is_active": False, "code": instance.code},
        )


# ==============================================================================
# Pricing ViewSet
# ==============================================================================


class ProductPriceViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Product Pricing rules.
    """

    module_name = "pricing"
    permission_classes = (IsAuthenticated, HasMasterPermission)
    queryset = ProductPrice.objects.select_related("product", "customer").order_by("-effective_from", "product__code")

    def get_serializer_class(self):
        if self.action == "list":
            return ProductPriceListSerializer
        if self.action == "retrieve":
            return ProductPriceDetailSerializer
        return ProductPriceWriteSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        search_q = params.get("q", "").strip()
        if search_q:
            qs = qs.filter(
                Q(product__name__icontains=search_q)
                | Q(product__code__icontains=search_q)
                | Q(customer__name__icontains=search_q)
            )
        ptype = params.get("type")
        if ptype:
            qs = qs.filter(price_type=ptype)
        status_param = params.get("status", "all").lower()
        if status_param == "active":
            qs = qs.filter(is_active=True)
        elif status_param == "inactive":
            qs = qs.filter(is_active=False)
        return qs

    def perform_create(self, serializer):
        price = serializer.save(created_by=self.request.user)
        log_master_event(
            user=self.request.user,
            action="pricing_change",
            module="pricing",
            record_id=price.pk,
            record_name=str(price),
            changes={"product": price.product.code, "rate": str(price.rate), "source": "api"},
            request=self.request,
        )
        publish_erp_event(
            module="pricing",
            action="create",
            record_id=price.pk,
            extra={"product": price.product.code, "rate": str(price.rate)},
        )

    def perform_update(self, serializer):
        price = serializer.save()
        log_master_event(
            user=self.request.user,
            action="pricing_change",
            module="pricing",
            record_id=price.pk,
            record_name=str(price),
            changes={"rate": str(price.rate), "source": "api"},
            request=self.request,
        )
        publish_erp_event(
            module="pricing",
            action="update",
            record_id=price.pk,
            extra={"product": price.product.code, "rate": str(price.rate), "is_active": price.is_active},
        )


# ==============================================================================
# GST Tax Configuration ViewSet
# ==============================================================================


class GSTTaxConfigurationViewSet(viewsets.ModelViewSet):
    """
    CRUD API for GST Tax rates and HSN rules.
    """

    module_name = "gst"
    permission_classes = (IsAuthenticated, HasMasterPermission)
    queryset = GSTTaxConfiguration.objects.all().order_by("-effective_from", "hsn_code")

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return GSTTaxConfigurationWriteSerializer
        return GSTTaxConfigurationSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        hsn = params.get("hsn", "").strip()
        if hsn:
            qs = qs.filter(hsn_code__icontains=hsn)
        status_param = params.get("status", "all").lower()
        if status_param == "active":
            qs = qs.filter(is_active=True)
        elif status_param == "inactive":
            qs = qs.filter(is_active=False)
        return qs

    def perform_create(self, serializer):
        gst = serializer.save(created_by=self.request.user)
        log_master_event(
            user=self.request.user,
            action="tax_change",
            module="gst",
            record_id=gst.pk,
            record_name=str(gst),
            changes={"hsn": gst.hsn_code, "rate": str(gst.gst_rate), "source": "api"},
            request=self.request,
        )
        publish_erp_event(
            module="gst",
            action="create",
            record_id=gst.pk,
            extra={"hsn": gst.hsn_code, "rate": str(gst.gst_rate)},
        )

    def perform_update(self, serializer):
        gst = serializer.save()
        log_master_event(
            user=self.request.user,
            action="tax_change",
            module="gst",
            record_id=gst.pk,
            record_name=str(gst),
            changes={"hsn": gst.hsn_code, "rate": str(gst.gst_rate), "source": "api"},
            request=self.request,
        )
        publish_erp_event(
            module="gst",
            action="update",
            record_id=gst.pk,
            extra={"hsn": gst.hsn_code, "rate": str(gst.gst_rate), "is_active": gst.is_active},
        )


# ==============================================================================
# Dashboard Metrics API
# ==============================================================================


class DashboardMetricsAPIView(APIView):
    """
    Returns live master data counts for real-time dashboard cards.
    """

    permission_classes = (IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        data = {
            "products": Product.objects.count(),
            "active_products": Product.objects.filter(is_active=True).count(),
            "categories": ProductCategory.objects.count(),
            "units": Unit.objects.count(),
            "customers": Customer.objects.count(),
            "suppliers": Supplier.objects.count(),
            "pricing_rules": ProductPrice.objects.filter(is_active=True).count(),
            "tax_rules": GSTTaxConfiguration.objects.filter(is_active=True).count(),
        }
        return Response(data, status=status.HTTP_200_OK)
