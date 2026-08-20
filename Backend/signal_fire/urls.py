from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from signal_fire.utils import API_VERSION


urlpatterns = [
    path("admin/", admin.site.urls),
    path(f"{API_VERSION}accounts/", include("accounts.urls")),
    path(f"{API_VERSION}chats/", include("chats.urls")),
    path(f"{API_VERSION}schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        f"{API_VERSION}schema/swagger-ui/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path(
        f"{API_VERSION}schema/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
]

# Only serve media files through Django in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
