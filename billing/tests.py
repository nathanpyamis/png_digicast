import json
import shutil
import tempfile
import uuid
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings

from inspections.models import ChecklistEntry, EquipmentUnit, InspectionReport
from inspections.tests import data_url

from . import documents
from .models import Invoice, Quotation

TMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class BillingTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.user = get_user_model().objects.create_user("clancy", password="pw", first_name="Clancy")
        self.client.login(username="clancy", password="pw")
        self.report = InspectionReport.objects.create(
            id=uuid.uuid4(), report_no="SRV-2026-TEST01", inspection_date="2026-12-19",
            vessel_or_site="MV Pacific Star", location_port="Lae", customer_name="John Kila",
            company="Pacific Shipping", contact_person="Chief Eng", phone_email="74001523 / ops@pacific.pg",
            mechanic=self.user,
        )
        EquipmentUnit.objects.create(report=self.report, unit_number=1, application="marine",
                                     engine_make_model="CAT C18", engine_serial_no="X1")
        ChecklistEntry.objects.create(report=self.report, section="4_engine", item_code="4.3",
                                      item_name="Coolant", rating="C", findings="Hose burst")

    def post_quote(self, lines, **extra):
        data = {"date": "2026-12-19", "company_name": "Pacific Shipping", "attention": "Chief Eng",
                "phone_email": "ops@pacific.pg", "project_vessel": "MV Pacific Star",
                "subject": "Genset service", "prepared_by": "Clancy", "status": "draft",
                "lines_json": json.dumps(lines), **extra}
        return self.client.post("/quotes/new/", data)

    def test_quote_numbering_totals_gst_and_valid_until(self):
        lines = [{"description": "Labour", "qty": "8", "unit": "hrs", "unit_price": "150"},
                 {"description": "Filters", "qty": "2", "unit": "ea", "unit_price": "85.50"},
                 {"description": "", "qty": "1", "unit": "", "unit_price": ""}]  # blank row ignored
        res = self.post_quote(lines, gst_applicable="on")
        q = Quotation.objects.get()
        self.assertRedirects(res, f"/share/quote/{q.pk}/")
        self.assertEqual(q.number, "SSQ-2026-0001")
        self.assertEqual(q.lines.count(), 2)
        self.assertEqual(q.subtotal, Decimal("1371.00"))
        self.assertEqual(q.gst, Decimal("137.10"))
        self.assertEqual(q.total, Decimal("1508.10"))
        self.assertEqual(str(q.valid_until), "2027-01-02")
        self.post_quote(lines)
        self.assertEqual(Quotation.objects.order_by("number").last().number, "SSQ-2026-0002")

    def test_quote_needs_a_line(self):
        res = self.post_quote([{"description": "", "qty": "1", "unit_price": "1"}])
        self.assertEqual(res.status_code, 200)
        self.assertEqual(Quotation.objects.count(), 0)

    def test_prefill_from_report_and_link(self):
        page = self.client.get(f"/quotes/new/?report={self.report.pk}")
        self.assertContains(page, "Pacific Shipping")
        self.assertContains(page, "Hose burst")  # critical finding becomes a quote line
        self.post_quote([{"description": "Labour", "qty": "1", "unit_price": "100"}], report_id=str(self.report.pk))
        self.assertEqual(Quotation.objects.get().report, self.report)

    def test_raise_invoice_from_quote(self):
        self.post_quote([{"description": "Labour", "qty": "2", "unit": "hrs", "unit_price": "100"}])
        q = Quotation.objects.get()
        res = self.client.post(f"/quote/{q.pk}/invoice/")
        inv = Invoice.objects.get()
        self.assertRedirects(res, f"/invoices/{inv.pk}/edit/")
        self.assertEqual(inv.number, "SSI-2026-0001")
        self.assertEqual(inv.total, Decimal("200.00"))
        self.assertEqual(inv.quotation, q)
        q.refresh_from_db()
        self.assertEqual(q.status, "accepted")
        # second click doesn't duplicate
        self.client.post(f"/quote/{q.pk}/invoice/")
        self.assertEqual(Invoice.objects.count(), 1)
        self.client.post(f"/invoices/{inv.pk}/status/", {"status": "paid"})
        inv.refresh_from_db()
        self.assertEqual(inv.status, "paid")
        self.assertIsNotNone(inv.paid_on)

    def test_pdfs_render_for_all_three_documents(self):
        self.post_quote([{"description": "Labour", "qty": "1", "unit_price": "100"}])
        q = Quotation.objects.get()
        inv = Invoice.from_quotation(q, self.user)
        for kind, pk in [("report", self.report.pk), ("quote", q.pk), ("invoice", inv.pk)]:
            res = self.client.get(f"/pdf/{kind}/{pk}/")
            self.assertEqual(res["Content-Type"], "application/pdf")
            self.assertTrue(res.content.startswith(b"%PDF"))
            self.assertEqual(self.client.get(f"/share/{kind}/{pk}/").status_code, 200)

    def test_preview_pages_and_reportlab_output(self):
        self.post_quote([{"description": "Labour", "qty": "1", "unit_price": "100"}], then="preview")
        q = Quotation.objects.get()
        inv = Invoice.from_quotation(q, self.user)
        for kind, pk in [("report", self.report.pk), ("quote", q.pk), ("invoice", inv.pk)]:
            page = self.client.get(f"/preview/{kind}/{pk}/")
            self.assertContains(page, f"/pdf/{kind}/{pk}/")
            self.assertContains(page, "pdf.min.mjs")
            pdf = self.client.get(f"/pdf/{kind}/{pk}/").content
            self.assertIn(b"ReportLab", pdf)
        self.assertEqual(self.client.get("/preview/quote/999/").status_code, 404)

    def test_save_and_preview_redirects_to_preview(self):
        res = self.post_quote([{"description": "Labour", "qty": "1", "unit_price": "100"}], then="preview")
        self.assertRedirects(res, f"/preview/quote/{Quotation.objects.get().pk}/")

    def test_public_link_works_logged_out_and_rejects_tampering(self):
        token = documents.share_token("report", self.report)
        self.client.logout()
        self.assertEqual(self.client.get(f"/p/{token}/")["Content-Type"], "application/pdf")
        self.assertEqual(self.client.get(f"/p/{token}x/").status_code, 404)
        self.assertEqual(self.client.get(f"/pdf/report/{self.report.pk}/").status_code, 302)  # private needs login

    def test_email_sends_pdf_attachment(self):
        self.post_quote([{"description": "Labour", "qty": "1", "unit_price": "100"}])
        q = Quotation.objects.get()
        self.client.post(f"/share/quote/{q.pk}/email/", {"to": "ops@pacific.pg"})
        self.assertEqual(len(mail.outbox), 1)
        msg = mail.outbox[0]
        self.assertIn(q.number, msg.subject)
        self.assertEqual(msg.attachments[0].mimetype, "application/pdf")
        q.refresh_from_db()
        self.assertEqual(q.status, "sent")
        self.client.post(f"/share/quote/{q.pk}/email/", {"to": "not-an-email"})
        self.assertEqual(len(mail.outbox), 1)

    def test_sign_report_later(self):
        res = self.client.post(f"/reports/{self.report.pk}/sign/", {"signature": data_url("white", "PNG", "png")})
        self.assertRedirects(res, f"/share/report/{self.report.pk}/")
        self.report.refresh_from_db()
        self.assertTrue(self.report.mechanic_signature)

    def test_other_users_see_everything_but_cannot_sign_or_overwrite(self):
        self.post_quote([{"description": "Labour", "qty": "1", "unit_price": "100"}])
        q = Quotation.objects.get()
        get_user_model().objects.create_user("tau", password="pw")
        self.client.login(username="tau", password="pw")
        self.assertContains(self.client.get("/reports/"), self.report.report_no)
        self.assertNotContains(self.client.get("/reports/?mine=1"), self.report.report_no)
        self.assertContains(self.client.get("/quotes/"), q.number)
        for url in [f"/share/report/{self.report.pk}/", f"/pdf/report/{self.report.pk}/",
                    f"/preview/report/{self.report.pk}/", f"/pdf/quote/{q.pk}/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.client.post(f"/reports/{self.report.pk}/sign/", {"signature": data_url("white", "PNG", "png")})
        self.report.refresh_from_db()
        self.assertFalse(self.report.mechanic_signature)

    def test_lists_and_bad_ids(self):
        for url in ["/reports/", "/quotes/", "/invoices/", "/quotes/?status=paid&q=x"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertEqual(self.client.get("/share/quote/abc/").status_code, 404)
        self.assertEqual(self.client.get("/share/nothing/1/").status_code, 404)
