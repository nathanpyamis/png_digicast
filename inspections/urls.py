from django.urls import path

from .views import ReportFormView, ReportSyncAPIView, ServiceWorkerView

urlpatterns = [
    path("", ReportFormView.as_view(), name="report_form"),
    path("sw.js", ServiceWorkerView.as_view(), name="service_worker"),
    path("api/reports/sync/", ReportSyncAPIView.as_view(), name="api_report_sync"),
]
