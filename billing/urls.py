from django.urls import path

from . import views

urlpatterns = [
    path("reports/", views.report_list, name="report_list"),
    path("p/<str:token>/", views.public_pdf, name="public_pdf"),
    path("share/<str:kind>/<str:pk>/", views.doc_share, name="doc_share"),
    path("share/<str:kind>/<str:pk>/email/", views.doc_email, name="doc_email"),
    path("pdf/<str:kind>/<str:pk>/", views.doc_pdf, name="doc_pdf"),
    path("preview/<str:kind>/<str:pk>/", views.doc_preview, name="doc_preview"),
    path("quote/<int:pk>/invoice/", views.quote_to_invoice, name="quote_to_invoice"),
    path("reports/<uuid:pk>/sign/", views.sign_report, name="sign_report"),
]

for kind, plural in (("quote", "quotes"), ("invoice", "invoices")):
    urlpatterns += [
        path(f"{plural}/", views.doc_list, {"kind": kind}, name=f"{kind}_list"),
        path(f"{plural}/new/", views.doc_edit, {"kind": kind}, name=f"{kind}_new"),
        path(f"{plural}/<int:pk>/edit/", views.doc_edit, {"kind": kind}, name=f"{kind}_edit"),
        path(f"{plural}/<int:pk>/status/", views.set_status, {"kind": kind}, name=f"{kind}_status"),
    ]
