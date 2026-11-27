from django.urls import path

from apps.users import views

app_name = "users"

urlpatterns = [
    path("", views.user_list, name="user_list"),
    path("new/", views.user_list, name="user_create"),
    path("roles/", views.role_permission_matrix, name="roles"),
    path("sessions/", views.active_sessions_view, name="sessions"),
    path("general/", views.system_general_settings, name="general"),
]
