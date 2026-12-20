from django.contrib import admin

from .models import (
    ChecklistEntry,
    EquipmentUnit,
    FaultCode,
    FluidPartUsed,
    InspectionReport,
    OperationalReading,
    ReportPhoto,
)


class UnitInline(admin.StackedInline):
    model = EquipmentUnit
    extra = 0


class ChecklistInline(admin.TabularInline):
    model = ChecklistEntry
    extra = 0


class ReadingInline(admin.TabularInline):
    model = OperationalReading
    extra = 0


class FaultInline(admin.TabularInline):
    model = FaultCode
    extra = 0


class PartInline(admin.TabularInline):
    model = FluidPartUsed
    extra = 0


class PhotoInline(admin.TabularInline):
    model = ReportPhoto
    extra = 0


@admin.register(InspectionReport)
class InspectionReportAdmin(admin.ModelAdmin):
    list_display = ["report_no", "inspection_date", "vessel_or_site", "customer_name", "job_type", "mechanic"]
    list_filter = ["job_type", "inspection_date", "mechanic"]
    search_fields = ["report_no", "vessel_or_site", "customer_name"]
    inlines = [UnitInline, ChecklistInline, ReadingInline, FaultInline, PartInline, PhotoInline]
