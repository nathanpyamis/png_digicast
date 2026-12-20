from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.db import IntegrityError, models, transaction
from django.utils import timezone

from inspections.models import InspectionReport

from . import company

CENT = Decimal("0.01")


def next_number(model, prefix):
    """SSQ-2026-0001 style numbers, sequential per year."""
    year = timezone.localdate().year
    start = f"{prefix}-{year}-"
    last = (
        model.objects.filter(number__startswith=start)
        .order_by("-number")
        .values_list("number", flat=True)
        .first()
    )
    n = int(last.rsplit("-", 1)[1]) + 1 if last else 1
    return f"{start}{n:04d}"


class BillingDocument(models.Model):
    """Shared fields for quotations and invoices (the "Bill To" block and totals)."""

    PREFIX = ""

    number = models.CharField(max_length=30, unique=True, blank=True)
    date = models.DateField(default=timezone.localdate)

    # Bill To
    company_name = models.CharField(max_length=150)
    attention = models.CharField(max_length=100, blank=True)
    phone_email = models.CharField(max_length=150, blank=True)
    project_vessel = models.CharField(max_length=150, blank=True)

    subject = models.CharField(max_length=200, default="Genset / Marine Engine Service & Maintenance")
    prepared_by = models.CharField(max_length=100, default=company.PREPARED_BY)
    gst_applicable = models.BooleanField(default=False)
    notes = models.TextField(blank=True)

    report = models.ForeignKey(InspectionReport, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["-date", "-number"]

    def __str__(self):
        return f"{self.number} - {self.company_name}"

    def save(self, *args, **kwargs):
        if self.number:
            return super().save(*args, **kwargs)
        # Two people creating at the same moment could pick the same number; retry.
        for _ in range(5):
            self.number = next_number(type(self), self.PREFIX)
            try:
                with transaction.atomic():
                    return super().save(*args, **kwargs)
            except IntegrityError:
                self.number = ""
        raise IntegrityError("Could not allocate a document number")

    @property
    def subtotal(self):
        return sum((line.amount for line in self.lines.all()), Decimal("0")).quantize(CENT)

    @property
    def gst(self):
        if not self.gst_applicable:
            return Decimal("0.00")
        return (self.subtotal * company.GST_RATE / 100).quantize(CENT, ROUND_HALF_UP)

    @property
    def total(self):
        return self.subtotal + self.gst

    @property
    def customer_email(self):
        for part in self.phone_email.replace(",", " ").replace("/", " ").split():
            if "@" in part:
                return part
        return ""

    @property
    def customer_phone(self):
        digits = "".join(ch for ch in self.phone_email.split("@")[0] if ch.isdigit() or ch == "+")
        return digits if len(digits) >= 7 else ""


class LineItem(models.Model):
    position = models.PositiveSmallIntegerField(default=0)
    description = models.CharField(max_length=300)
    qty = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    unit = models.CharField(max_length=20, blank=True)  # hrs, ea, L, lot
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        abstract = True
        ordering = ["position", "id"]

    @property
    def amount(self):
        return (self.qty * self.unit_price).quantize(CENT, ROUND_HALF_UP)


class Quotation(BillingDocument):
    PREFIX = "SSQ"
    STATUS = [("draft", "Draft"), ("sent", "Sent"), ("accepted", "Accepted"), ("declined", "Declined")]

    valid_until = models.DateField(blank=True, null=True)
    status = models.CharField(max_length=10, choices=STATUS, default="draft")

    class Meta(BillingDocument.Meta):
        pass

    def save(self, *args, **kwargs):
        if not self.valid_until:
            self.valid_until = self.date + timedelta(days=company.QUOTE_VALID_DAYS)
        return super().save(*args, **kwargs)


class QuotationLine(LineItem):
    quotation = models.ForeignKey(Quotation, related_name="lines", on_delete=models.CASCADE)


class Invoice(BillingDocument):
    PREFIX = "SSI"
    STATUS = [("unpaid", "Unpaid"), ("sent", "Sent"), ("paid", "Paid")]

    due_date = models.DateField(blank=True, null=True)
    quotation = models.ForeignKey(Quotation, null=True, blank=True, on_delete=models.SET_NULL, related_name="invoices")
    status = models.CharField(max_length=10, choices=STATUS, default="unpaid")
    paid_on = models.DateField(null=True, blank=True)

    class Meta(BillingDocument.Meta):
        pass

    def save(self, *args, **kwargs):
        if not self.due_date:
            self.due_date = self.date + timedelta(days=company.INVOICE_DUE_DAYS)
        return super().save(*args, **kwargs)

    @classmethod
    def from_quotation(cls, quote, user):
        with transaction.atomic():
            inv = cls.objects.create(
                quotation=quote, report=quote.report, created_by=user,
                company_name=quote.company_name, attention=quote.attention, phone_email=quote.phone_email,
                project_vessel=quote.project_vessel, subject=quote.subject, prepared_by=quote.prepared_by,
                gst_applicable=quote.gst_applicable, notes=quote.notes,
            )
            InvoiceLine.objects.bulk_create([
                InvoiceLine(invoice=inv, position=line.position, description=line.description,
                            qty=line.qty, unit=line.unit, unit_price=line.unit_price)
                for line in quote.lines.all()
            ])
        return inv


class InvoiceLine(LineItem):
    invoice = models.ForeignKey(Invoice, related_name="lines", on_delete=models.CASCADE)
