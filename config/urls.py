from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

admin.site.site_header = "Steven & Sons Ltd - Inspections"

urlpatterns = [
    path("favicon.ico", RedirectView.as_view(url="/static/icons/icon-192.png")),
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("billing.urls")),
    path("", include("inspections.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
