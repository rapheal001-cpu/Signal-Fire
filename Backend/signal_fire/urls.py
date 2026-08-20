from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from signal_fire.utils import API_VERSION


urlpatterns = [
    path("admin/", admin.site.urls),
    path(f"{API_VERSION}accounts/", include("accounts.urls")),
    path(f"{API_VERSION}chats/", include("chats.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
