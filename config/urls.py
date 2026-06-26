"""URL routing for the Root Finding Algorithms Visualizer."""

from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def healthcheck(_request):
    """Liveness probe used by Railway after each deploy."""
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("health", healthcheck),
    path("api/", include("api.urls")),
]
