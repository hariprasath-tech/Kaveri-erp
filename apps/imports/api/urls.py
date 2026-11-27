"""
DRF URL routing for Import Jobs.
"""

from rest_framework.routers import DefaultRouter

from apps.imports.api.views import ImportJobViewSet

app_name = "imports_api"

router = DefaultRouter()
router.register(r"jobs", ImportJobViewSet, basename="import_job")

urlpatterns = router.urls
