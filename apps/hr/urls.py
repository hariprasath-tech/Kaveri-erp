from django.urls import path

from apps.hr import views

app_name = "hr"

urlpatterns = [
    path("", views.hr_dashboard, name="dashboard"),
    path("employees/", views.employee_list, name="employee_list"),
    path("employees/new/", views.employee_list, name="employee_create"),
    path("attendance/", views.attendance_register, name="attendance"),
    path("payroll/", views.payroll_list, name="payroll_list"),
    path("shifts/", views.shift_roster, name="shifts"),
    path("labor/", views.contract_labor_list, name="labor_list"),
    path("muster/", views.contract_labor_list, name="muster_alias"),
]
