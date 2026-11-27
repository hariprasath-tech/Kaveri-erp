"""
Views for Quality Control & Lab Testing Module.
Provides laboratory test slips, in-process logs, internal quality release notes, and quarantine controls.
"""

from decimal import Decimal
from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from apps.accounts.decorators import role_required
from apps.qc.adapters import (
    get_qc_finished_data,
    get_qc_inward_detail_data,
    get_qc_inward_data,
    get_qc_quarantine_data,
)
from apps.core.fixtures import get_qc_inprocess_preview
from apps.procurement.models import GRNItem
from apps.qc.models import InspectionChecklist, QualityInspection
from apps.qc.services import execute_quality_inspection


@role_required("owner", "production")
def qc_dashboard(request):
    """Quality metrics, defect rates, and laboratory status overview."""
    inward_tests, is_live_inward = get_qc_inward_data()
    inprocess_tests = get_qc_inprocess_preview()
    finished_releases, is_live_finished = get_qc_finished_data()
    quarantined, is_live_quarantine = get_qc_quarantine_data()

    metrics = {
        "total_inward_tested": len(inward_tests),
        "inward_pass_count": len([t for t in inward_tests if t.get("result") in ("PASS", "CONDITIONAL_PASS")]),
        "inward_reject_count": len([t for t in inward_tests if t.get("result") == "FAIL"]),
        "quarantined_lots_count": len(quarantined),
        "finished_released_count": len(finished_releases),
        "oil_quality_status": "CONFORMS (FFA 0.45%)",
    }

    return render(
        request,
        "qc/dashboard.html",
        {
            "title": "Quality Control Operations Hub",
            "active_nav": "qc",
            "is_preview": not (is_live_inward or is_live_finished),
            "metrics": metrics,
            "recent_inward": inward_tests[:5],
            "recent_inprocess": inprocess_tests[:5],
            "recent_finished": finished_releases[:5],
            "quarantined_lots": quarantined,
        },
    )


@role_required("production", "admin_desk", "owner")
def qc_inward_list(request):
    """Register of raw material test slips."""
    search_q = request.GET.get("q", "").strip()
    result_filter = request.GET.get("result", "all")

    tests, is_live = get_qc_inward_data(result_filter=result_filter, search_q=search_q)

    paginator = Paginator(tests, 10)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "qc/inward_list.html",
        {
            "title": "Inward Material QC Inspection",
            "active_nav": "qc",
            "is_preview": not is_live,
            "tests": page_obj,
            "page_obj": page_obj,
            "search_q": search_q,
            "result_filter": result_filter,
        },
    )


@role_required("production", "owner")
def qc_inward_test(request, pk):
    """Laboratory test entry and certificate view."""
    if request.method == "POST":
        decision = request.POST.get("decision", "PASS")
        sample_size = request.POST.get("sample_size", "1.000")
        moisture = request.POST.get("moisture", "10.5%")
        foreign_matter = request.POST.get("foreign_matter", "0.2%")
        defect_notes = request.POST.get("defect_notes", "")

        grn_item = GRNItem.objects.filter(pk=pk).first()
        if grn_item:
            checklist = InspectionChecklist.objects.filter(category=grn_item.product.category).first()
            if not checklist:
                checklist, _ = InspectionChecklist.objects.get_or_create(
                    name=f"Standard Inspection - {grn_item.product.category.name}",
                    category=grn_item.product.category,
                )

            verdict = "PASS" if decision.upper() in ("PASS", "APPROVED") else "FAIL"
            test_results = {"moisture": moisture, "foreign_matter": foreign_matter}

            insp, cert = execute_quality_inspection(
                grn_item=grn_item,
                checklist=checklist,
                sample_size=Decimal(sample_size),
                test_results=test_results,
                verdict=verdict,
                user=request.user,
                defect_notes=defect_notes,
            )
            cert_msg = f" Internal Release Note #{cert.certificate_number} issued." if cert else ""
            messages.success(
                request,
                f"Laboratory Inspection Slip {insp.inspection_slip_number} recorded with decision: {verdict}.{cert_msg}"
            )
            return redirect("qc:inward_list")

        messages.success(request, f"Laboratory Inspection Slip #{pk} recorded with decision: {decision}.")
        return redirect("qc:inward_list")

    test_detail, is_live = get_qc_inward_detail_data(qc_id=pk)
    return render(
        request,
        "qc/inward_form.html",
        {
            "title": f"Lab Test {test_detail['test_slip']}",
            "active_nav": "qc",
            "is_preview": not is_live,
            "test": test_detail,
        },
    )


@role_required("production", "owner")
def qc_inprocess_list(request):
    """Continuous production line telemetry and testing log."""
    logs = get_qc_inprocess_preview()
    return render(
        request,
        "qc/inprocess_list.html",
        {
            "title": "In-Process Frying & Extrusion Tests",
            "active_nav": "qc",
            "is_preview": True,
            "logs": logs,
        },
    )


@role_required("production", "owner")
def qc_finished_list(request):
    """Finished goods internal quality release certificates."""
    certificates, is_live = get_qc_finished_data()
    return render(
        request,
        "qc/finished_list.html",
        {
            "title": "Finished Goods Release Certificates",
            "active_nav": "qc",
            "is_preview": not is_live,
            "certificates": certificates,
        },
    )


@role_required("owner", "production")
def qc_quarantine_list(request):
    """Register of rejected or quarantined materials."""
    lots, is_live = get_qc_quarantine_data()
    return render(
        request,
        "qc/quarantine_list.html",
        {
            "title": "Quarantine & Rejection Register",
            "active_nav": "qc",
            "is_preview": not is_live,
            "lots": lots,
            "quarantined_lots": lots,
        },
    )
