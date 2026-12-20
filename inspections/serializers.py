import base64
import binascii
import uuid

from django.core.files.base import ContentFile
from django.db import transaction
from rest_framework import serializers

from .models import (
    ChecklistEntry,
    EquipmentUnit,
    FaultCode,
    FluidPartUsed,
    InspectionReport,
    OperationalReading,
    ReportPhoto,
)


class Base64ImageField(serializers.ImageField):
    """Accepts a data URL (data:image/jpeg;base64,...) from the offline client."""

    def to_internal_value(self, data):
        if isinstance(data, str) and data.startswith("data:image"):
            try:
                fmt, imgstr = data.split(";base64,")
                ext = fmt.split("/")[-1].replace("jpeg", "jpg")
                data = ContentFile(base64.b64decode(imgstr), name=f"{uuid.uuid4()}.{ext}")
            except (ValueError, binascii.Error):
                raise serializers.ValidationError("Invalid base64 image.")
        return super().to_internal_value(data)


class EquipmentUnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = EquipmentUnit
        exclude = ["id", "report"]


class ChecklistEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = ChecklistEntry
        exclude = ["id", "report"]


class OperationalReadingSerializer(serializers.ModelSerializer):
    class Meta:
        model = OperationalReading
        exclude = ["id", "report"]


class FaultCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = FaultCode
        exclude = ["id", "report"]


class FluidPartUsedSerializer(serializers.ModelSerializer):
    class Meta:
        model = FluidPartUsed
        exclude = ["id", "report"]


class ReportPhotoSerializer(serializers.ModelSerializer):
    image = Base64ImageField()

    class Meta:
        model = ReportPhoto
        fields = ["image", "caption"]


class InspectionReportSyncSerializer(serializers.ModelSerializer):
    # The client generates the UUID offline, so it must be writable
    # (the model field is editable=False, which DRF would make read-only).
    id = serializers.UUIDField()
    client_signature = Base64ImageField(required=False, allow_null=True)
    mechanic_signature = Base64ImageField(required=False, allow_null=True)
    units = EquipmentUnitSerializer(many=True)
    checklist_items = ChecklistEntrySerializer(many=True)
    readings = OperationalReadingSerializer(many=True, required=False)
    fault_codes = FaultCodeSerializer(many=True, required=False)
    parts_used = FluidPartUsedSerializer(many=True, required=False)
    photos = ReportPhotoSerializer(many=True, required=False)

    CHILDREN = {
        "units": EquipmentUnit,
        "checklist_items": ChecklistEntry,
        "readings": OperationalReading,
        "fault_codes": FaultCode,
        "parts_used": FluidPartUsed,
    }

    class Meta:
        model = InspectionReport
        exclude = ["mechanic", "created_at", "updated_at"]

    @transaction.atomic
    def create(self, validated_data):
        return self._save(InspectionReport(mechanic=self.context["request"].user), validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        validated_data.pop("id", None)
        return self._save(instance, validated_data)

    def _save(self, report, validated_data):
        children = {name: validated_data.pop(name, []) for name in self.CHILDREN}
        photos = validated_data.pop("photos", [])

        # A re-sync without a signature keeps the existing one; a new one replaces it.
        signatures = {}
        for field in ("client_signature", "mechanic_signature"):
            new_sig = validated_data.pop(field, None)
            old_sig = getattr(report, field)
            signatures[field] = (new_sig, old_sig.name if old_sig else None)

        for attr, value in validated_data.items():
            setattr(report, attr, value)
        for field, (new_sig, _) in signatures.items():
            if new_sig:
                setattr(report, field, new_sig)
        report.save()

        for field, (new_sig, old_name) in signatures.items():
            if new_sig and old_name:
                storage = getattr(report, field).storage
                transaction.on_commit(lambda s=storage, n=old_name: s.delete(n))

        # Replace child records cleanly on sync. The client always sends the full report.
        for name, model in self.CHILDREN.items():
            getattr(report, name).all().delete()
            model.objects.bulk_create([model(report=report, **row) for row in children[name]])

        # Photos: delete one by one (not queryset .delete()) so the post_delete
        # signal removes the old image files from storage too.
        for old_photo in report.photos.all():
            old_photo.delete()
        for photo in photos:
            ReportPhoto.objects.create(report=report, **photo)

        return report
