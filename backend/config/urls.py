from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("assistant.urls")),
    path("api/", include("community.urls")),
    path("api/", include("trails.urls")),
    # Only on a laptop. Online, the website serves these files itself.
    *static("/photos/", document_root=settings.PHOTOS_DIR / "public"),
]
