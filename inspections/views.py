from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.generic import TemplateView
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import InspectionReport
from .serializers import InspectionReportSyncSerializer


@method_decorator(ensure_csrf_cookie, name="dispatch")
class ReportFormView(LoginRequiredMixin, TemplateView):
    template_name = "inspections/report_form.html"
    extra_context = {"nav": "new"}


class ServiceWorkerView(TemplateView):
    template_name = "inspections/sw.js"
    content_type = "application/javascript"


class ReportSyncAPIView(APIView):
    """Create-or-replace a report by its client-generated UUID.

    The phone may send the same report more than once (retry after a dropped
    connection, or an edit). Same id -> update, so retries are safe.
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        report_id = request.data.get("id")
        instance = InspectionReport.objects.filter(pk=report_id).first() if report_id else None
        if instance and instance.mechanic_id != request.user.id and not request.user.is_staff:
            return Response({"detail": "This report belongs to another mechanic."}, status=status.HTTP_403_FORBIDDEN)

        serializer = InspectionReportSyncSerializer(instance, data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        report = serializer.save()
        return Response(
            {"id": str(report.id), "report_no": report.report_no},
            status=status.HTTP_200_OK if instance else status.HTTP_201_CREATED,
        )
