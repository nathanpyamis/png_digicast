import json
from decimal import Decimal, InvalidOperation

from django import forms

from .models import Invoice, Quotation

HEADER_FIELDS = ["date", "company_name", "attention", "phone_email", "project_vessel",
                 "subject", "prepared_by", "gst_applicable", "notes"]
DATE = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


class StyledForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            if not isinstance(f.widget, forms.CheckboxInput):
                f.widget.attrs.setdefault("class", "fld")


class QuotationForm(StyledForm):
    class Meta:
        model = Quotation
        fields = HEADER_FIELDS[:1] + ["valid_until"] + HEADER_FIELDS[1:] + ["status"]
        widgets = {"date": DATE, "valid_until": DATE, "notes": forms.Textarea(attrs={"rows": 3})}
        help_texts = {"valid_until": "Leave empty for 14 days from the date."}


class InvoiceForm(StyledForm):
    class Meta:
        model = Invoice
        fields = HEADER_FIELDS[:1] + ["due_date"] + HEADER_FIELDS[1:] + ["status", "paid_on"]
        widgets = {"date": DATE, "due_date": DATE, "paid_on": DATE, "notes": forms.Textarea(attrs={"rows": 3})}
        help_texts = {"due_date": "Leave empty for 14 days from the date."}


def parse_lines(raw):
    """Lines come from the Alpine editor as JSON. Returns (lines, error)."""
    try:
        rows = json.loads(raw or "[]")
    except json.JSONDecodeError:
        return [], "Line items could not be read."
    lines = []
    for i, row in enumerate(rows, start=1):
        desc = str(row.get("description", "")).strip()
        if not desc:
            continue
        try:
            qty = Decimal(str(row.get("qty") or "0"))
            price = Decimal(str(row.get("unit_price") or "0"))
        except InvalidOperation:
            return [], f"Line {i}: quantity and unit price must be numbers."
        if qty < 0 or price < 0:
            return [], f"Line {i}: quantity and unit price can't be negative."
        lines.append({"description": desc[:300], "qty": qty, "unit": str(row.get("unit", ""))[:20],
                      "unit_price": price})
    if not lines:
        return [], "Add at least one line item."
    return lines, None
