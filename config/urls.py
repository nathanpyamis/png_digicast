from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve
from django.views.generic import RedirectView

admin.site.site_header = "Steven & Sons Ltd - Inspections"

urlpatterns = [
    path("favicon.ico", RedirectView.as_view(url="/static/icons/icon-192.png")),
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("billing.urls")),
    path("", include("inspections.urls")),
]

# Photos and signatures from the disk, only for signed-in staff (also in production;
# customers get them inside the PDF). Not used when files are stored on R2.
urlpatterns += [
    re_path(r"^media/(?P<path>.*)$", login_required(serve), {"document_root": settings.MEDIA_ROOT}),
]
