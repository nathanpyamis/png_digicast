"""Remove image files from storage when their database rows go away.

Django never deletes files on its own, so without this every re-sync of a
report (which replaces its photos) would leave orphaned files in MEDIA_ROOT.
"""
from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import InspectionReport, ReportPhoto


def _delete_file_after_commit(field_file):
    if not field_file or not field_file.name:
        return
    storage, name = field_file.storage, field_file.name
    # Only delete once the DB change is committed, so a rolled-back sync keeps its files.
    transaction.on_commit(lambda: storage.delete(name))


@receiver(post_delete, sender=ReportPhoto)
def delete_photo_file(sender, instance, **kwargs):
    _delete_file_after_commit(instance.image)


@receiver(post_delete, sender=InspectionReport)
def delete_signature_file(sender, instance, **kwargs):
    _delete_file_after_commit(instance.client_signature)
    _delete_file_after_commit(instance.mechanic_signature)
