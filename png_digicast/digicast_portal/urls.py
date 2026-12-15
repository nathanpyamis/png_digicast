from django.conf import settings
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path, re_path
from django.views.static import serve as media_serve

from newsroom.sitemaps import sitemaps
from newsroom.views import robots_txt

admin.site.site_header = "PNG Digicast Media — Newsroom"
admin.site.site_title = "Digicast Newsroom"
admin.site.index_title = "Editorial, Live Desk & ICT Bookings"

urlpatterns = [
    path("newsroom-admin/", admin.site.urls),
    path("robots.txt", robots_txt, name="robots_txt"),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="django.contrib.sitemaps.views.sitemap"),
    path("", include("newsroom.urls")),
]

if settings.SERVE_MEDIA:
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", media_serve, {"document_root": settings.MEDIA_ROOT}),
    ]

handler404 = "newsroom.views.page_not_found"
