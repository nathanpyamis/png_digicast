import uuid
from django.conf import settings
from django.db import models


class InspectionReport(models.Model):
    JOB_TYPES = [
        ("inspection", "Inspection"),
        ("scheduled", "Scheduled Service"),
        ("breakdown", "Breakdown"),
        ("commissioning", "Commissioning"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    report_no = models.CharField(max_length=30, unique=True)  # e.g., SRV-2026-001
    inspection_date = models.DateField()
    vessel_or_site = models.CharField(max_length=150)
    location_port = models.CharField(max_length=100)
    job_type = models.CharField(max_length=20, choices=JOB_TYPES, default="inspection")

    # Section 2: Customer Details
    customer_name = models.CharField(max_length=150)
    company = models.CharField(max_length=150, blank=True)
    contact_person = models.CharField(max_length=100, blank=True)
    phone_email = models.CharField(max_length=100, blank=True)
    address = models.TextField(blank=True)

    # Section 7: Service Summary & Sign-Off
    service_interval = models.CharField(max_length=60, blank=True)  # 250H, 500H, 1000H, 2000H or "Other: ..."
    tasks_completed = models.JSONField(default=list, blank=True)
    mechanic_notes = models.TextField(blank=True)
    client_signature = models.ImageField(upload_to="signatures/", null=True, blank=True)
    client_signed_name = models.CharField(max_length=100, blank=True)
    mechanic_signature = models.ImageField(upload_to="signatures/", null=True, blank=True)

    mechanic = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-inspection_date", "-created_at"]

    def __str__(self):
        return f"{self.report_no} - {self.vessel_or_site}"


class EquipmentUnit(models.Model):
    report = models.ForeignKey(InspectionReport, related_name="units", on_delete=models.CASCADE)
    unit_number = models.PositiveSmallIntegerField()  # 1 or 2
    application = models.CharField(max_length=20, choices=[("marine", "Marine"), ("genset", "Genset")])
    engine_make_model = models.CharField(max_length=100)
    engine_serial_no = models.CharField(max_length=100)
    arrangement_no = models.CharField(max_length=100, blank=True)
    alternator_genset_model = models.CharField(max_length=100, blank=True)
    genset_serial_no = models.CharField(max_length=100, blank=True)
    rating_spec = models.CharField(max_length=100, blank=True)
    engine_hours_smu = models.DecimalField(max_digits=10, decimal_places=1, null=True, blank=True)
    location_onboard = models.CharField(max_length=100, blank=True)
    last_service_info = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"Unit {self.unit_number}: {self.engine_make_model}"


class ChecklistEntry(models.Model):
    RATINGS = [
        ("G", "Good"),
        ("F", "Fair"),
        ("A", "Attention Required"),
        ("C", "Critical"),
        ("NA", "N/A"),
    ]
    report = models.ForeignKey(InspectionReport, related_name="checklist_items", on_delete=models.CASCADE)
    section = models.CharField(max_length=20)  # "4_engine" or "5_marine_genset"
    item_code = models.CharField(max_length=10)
    item_name = models.CharField(max_length=150)
    rating = models.CharField(max_length=5, choices=RATINGS, default="NA")
    findings = models.TextField(blank=True)


class OperationalReading(models.Model):
    report = models.ForeignKey(InspectionReport, related_name="readings", on_delete=models.CASCADE)
    parameter = models.CharField(max_length=100)
    at_idle = models.CharField(max_length=50, blank=True)
    at_rated_load = models.CharField(max_length=50, blank=True)
    spec_status = models.CharField(max_length=100, blank=True)


class FaultCode(models.Model):
    report = models.ForeignKey(InspectionReport, related_name="fault_codes", on_delete=models.CASCADE)
    code = models.CharField(max_length=50)
    description = models.CharField(max_length=200, blank=True)
    source = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=[("active", "Active"), ("logged", "Logged")], default="active")


class FluidPartUsed(models.Model):
    report = models.ForeignKey(InspectionReport, related_name="parts_used", on_delete=models.CASCADE)
    fluid_or_part = models.CharField(max_length=100)
    type_or_part_no = models.CharField(max_length=100, blank=True)
    qty = models.CharField(max_length=30, blank=True)
    condition = models.CharField(max_length=100, blank=True)


class ReportPhoto(models.Model):
    report = models.ForeignKey(InspectionReport, related_name="photos", on_delete=models.CASCADE)
    image = models.ImageField(upload_to="report_photos/")
    caption = models.CharField(max_length=150, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
