import base64
import io
import shutil
import tempfile
import uuid

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient

from .models import InspectionReport, ReportPhoto

TMP_MEDIA = tempfile.mkdtemp()


def data_url(color="red", fmt="JPEG", mime="jpeg"):
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), color).save(buf, fmt)
    return f"data:image/{mime};base64," + base64.b64encode(buf.getvalue()).decode()


def payload(report_id=None, **extra):
    data = {
        "id": str(report_id or uuid.uuid4()),
        "report_no": "SRV-2026-A1B2C3",
        "inspection_date": "2026-12-11",
        "vessel_or_site": "MV Pacific Star",
        "location_port": "Lae Port",
        "job_type": "inspection",
        "customer_name": "Pacific Shipping",
        "units": [{"unit_number": 1, "application": "marine", "engine_make_model": "CAT 3508B",
                   "engine_serial_no": "ABC123", "engine_hours_smu": "12345.5"}],
        "checklist_items": [
            {"section": "4_engine", "item_code": "4.1", "item_name": "Engine Oil", "rating": "G", "findings": ""},
            {"section": "4_engine", "item_code": "4.2", "item_name": "Coolant", "rating": "A", "findings": "Hose cracked"},
        ],
        "readings": [], "fault_codes": [], "parts_used": [],
        "photos": [{"image": data_url("red"), "caption": "Oil filter"}],
        "client_signature": data_url("white", "PNG", "png"),
    }
    data.update(extra)
    return data


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class SyncTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def setUp(self):
        User = get_user_model()
        self.mech = User.objects.create_user("mech", password="pw")
        self.other = User.objects.create_user("other", password="pw")
        self.client = APIClient()
        self.client.force_authenticate(self.mech)

    def sync(self, data):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post("/api/reports/sync/", data, format="json")

    def test_create_report_with_children_photo_and_signature(self):
        res = self.sync(payload())
        self.assertEqual(res.status_code, 201, res.content)
        r = InspectionReport.objects.get()
        self.assertEqual(r.mechanic, self.mech)
        self.assertEqual(r.units.count(), 1)
        self.assertEqual(r.checklist_items.count(), 2)
        self.assertEqual(r.photos.count(), 1)
        self.assertTrue(r.client_signature.storage.exists(r.client_signature.name))

    def test_resync_same_id_replaces_children_and_deletes_old_photo_files(self):
        rid = uuid.uuid4()
        self.sync(payload(rid))
        old = ReportPhoto.objects.get()
        old_name, storage = old.image.name, old.image.storage
        old_sig = InspectionReport.objects.get().client_signature.name

        res = self.sync(payload(rid, photos=[{"image": data_url("blue"), "caption": "New"}],
                                checklist_items=[{"section": "4_engine", "item_code": "4.1",
                                                  "item_name": "Engine Oil", "rating": "C", "findings": "Low"}],
                                client_signature=data_url("gray", "PNG", "png")))
        self.assertEqual(res.status_code, 200, res.content)  # same report_no is fine on re-sync
        r = InspectionReport.objects.get()
        self.assertEqual(r.checklist_items.get().rating, "C")
        self.assertEqual(r.photos.get().caption, "New")
        self.assertFalse(storage.exists(old_name), "old photo file should be deleted")
        self.assertFalse(storage.exists(old_sig), "old signature file should be deleted")
        self.assertTrue(storage.exists(r.client_signature.name))

    def test_resync_without_signature_keeps_existing(self):
        rid = uuid.uuid4()
        self.sync(payload(rid))
        sig = InspectionReport.objects.get().client_signature.name
        self.sync(payload(rid, client_signature=None))
        self.assertEqual(InspectionReport.objects.get().client_signature.name, sig)

    def test_other_mechanic_cannot_overwrite(self):
        rid = uuid.uuid4()
        self.sync(payload(rid))
        self.client.force_authenticate(self.other)
        self.assertEqual(self.sync(payload(rid)).status_code, 403)

    def test_duplicate_report_no_on_new_report_rejected(self):
        self.sync(payload())
        res = self.sync(payload())  # new id, same number
        self.assertEqual(res.status_code, 400)
        self.assertIn("report_no", res.json())

    def test_bad_data_rolls_back(self):
        res = self.sync(payload(units=[{"unit_number": 1, "application": "submarine",
                                        "engine_make_model": "X", "engine_serial_no": "Y"}]))
        self.assertEqual(res.status_code, 400)
        self.assertEqual(InspectionReport.objects.count(), 0)

    def test_full_paper_form_two_units_faults_parts_service(self):
        res = self.sync(payload(
            units=[
                {"unit_number": 1, "application": "marine", "engine_make_model": "CAT 3508B", "engine_serial_no": "A1"},
                {"unit_number": 2, "application": "genset", "engine_make_model": "CAT C18", "engine_serial_no": "B2",
                 "rating_spec": "500 kVA / 1500 RPM", "last_service_info": "2026-06-01 / 11800h"},
            ],
            fault_codes=[{"code": "110-0", "source": "ECM", "description": "", "status": "logged"}],
            parts_used=[{"fluid_or_part": "Engine oil", "type_or_part_no": "", "qty": "120 L", "condition": ""}],
            readings=[{"parameter": "Engine Speed (RPM)", "at_idle": "700", "at_rated_load": "1800", "spec_status": "OK"}],
            service_interval="Other: 3000H top end",
            tasks_completed=["Oil filter(s) replaced", "Other: Replaced impeller"],
            company="Pacific Shipping Ltd", contact_person="Chief Eng.", address="Lae",
        ))
        self.assertEqual(res.status_code, 201, res.content)
        r = InspectionReport.objects.get()
        self.assertEqual(r.units.count(), 2)
        self.assertEqual(r.fault_codes.get().status, "logged")
        self.assertEqual(r.tasks_completed[1], "Other: Replaced impeller")

    def test_requires_login(self):
        self.client.force_authenticate(None)
        self.assertIn(self.sync(payload()).status_code, (401, 403))


class PageTests(TestCase):
    def test_form_requires_login_and_sw_served(self):
        self.assertEqual(self.client.get("/").status_code, 302)
        sw = self.client.get("/sw.js")
        self.assertEqual(sw["Content-Type"], "application/javascript")
        self.assertIn("/static/vendor/dexie.min.js", sw.content.decode())
        get_user_model().objects.create_user("m", password="pw")
        self.client.login(username="m", password="pw")
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn("csrftoken", page.cookies)
