import json
from urllib.parse import quote as urlquote

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from inspections.models import InspectionReport

from . import documents
from .forms import InvoiceForm, QuotationForm, parse_lines
from .models import Invoice, InvoiceLine, Quotation, QuotationLine

DOC = {
    "quote": {"model": Quotation, "line": QuotationLine, "fk": "quotation", "form": QuotationForm,
              "list": "quote_list", "title": "Quotation", "plural": "Quotations"},
    "invoice": {"model": Invoice, "line": InvoiceLine, "fk": "invoice", "form": InvoiceForm,
                "list": "invoice_list", "title": "Invoice", "plural": "Invoices"},
}


def _search(qs, q, fields):
    if not q:
        return qs
    cond = Q()
    for f in fields:
        cond |= Q(**{f"{f}__icontains": q})
    return qs.filter(cond)


@login_required
def report_list(request):
    # Everyone in the company sees every report; "Mine" narrows it to your own.
    qs = InspectionReport.objects.select_related("mechanic")
    mine = request.GET.get("mine") == "1"
    if mine:
        qs = qs.filter(mechanic=request.user)
    q = request.GET.get("q", "").strip()
    qs = _search(qs, q, ["report_no", "vessel_or_site", "customer_name", "company",
                         "mechanic__username", "mechanic__first_name", "mechanic__last_name"])
    return render(request, "billing/report_list.html", {"reports": qs[:200], "q": q, "mine": mine, "nav": "reports"})


@login_required
def doc_list(request, kind):
    cfg = DOC[kind]
    qs = cfg["model"].objects.prefetch_related("lines").select_related("created_by")
    q = request.GET.get("q", "").strip()
    qs = _search(qs, q, ["number", "company_name", "project_vessel", "attention"])
    status = request.GET.get("status", "")
    if status:
        qs = qs.filter(status=status)
    return render(request, "billing/doc_list.html", {
        "kind": kind, "cfg": cfg, "docs": qs[:200], "q": q, "status": status,
        "statuses": cfg["model"].STATUS, "nav": kind,
    })


def _prefill_from_report(report):
    """Start a quotation from an inspection: customer details plus a line per finding needing work."""
    units = list(report.units.all())
    engine = units[0].engine_make_model if units else ""
    initial = {
        "company_name": report.company or report.customer_name,
        "attention": report.contact_person or report.customer_name,
        "phone_email": report.phone_email,
        "project_vessel": report.vessel_or_site,
        "subject": f"{engine} Service & Repairs - {report.vessel_or_site}".strip(" -") if engine else
                   "Genset / Marine Engine Service & Maintenance",
    }
    lines = [{"description": f"{engine} - Labour & Diagnostic (Report {report.report_no})".strip(" -"),
              "qty": "1", "unit": "lot", "unit_price": ""}]
    for c in report.checklist_items.filter(rating__in=["A", "C"]):
        text = f"{c.item_code} {c.item_name}" + (f": {c.findings}" if c.findings else "")
        lines.append({"description": f"Repair - {text}", "qty": "1", "unit": "lot", "unit_price": ""})
    for p in report.parts_used.all():
        desc = " - ".join(x for x in [p.fluid_or_part, p.type_or_part_no] if x)
        lines.append({"description": f"{desc} ({p.qty})" if p.qty else desc, "qty": "1", "unit": "ea", "unit_price": ""})
    return initial, lines


@login_required
def doc_edit(request, kind, pk=None):
    cfg = DOC[kind]
    doc = get_object_or_404(cfg["model"], pk=pk) if pk else None
    report = None
    if not doc and request.GET.get("report"):
        report = get_object_or_404(InspectionReport, pk=request.GET["report"])

    if request.method == "POST":
        form = cfg["form"](request.POST, instance=doc)
        lines, line_error = parse_lines(request.POST.get("lines_json"))
        if form.is_valid() and not line_error:
            with transaction.atomic():
                obj = form.save(commit=False)
                if not obj.pk:
                    obj.created_by = request.user
                    if request.POST.get("report_id"):
                        obj.report = InspectionReport.objects.filter(pk=request.POST["report_id"]).first()
                obj.save()
                cfg["line"].objects.filter(**{cfg["fk"]: obj}).delete()
                cfg["line"].objects.bulk_create([
                    cfg["line"](**{cfg["fk"]: obj}, position=i, **line) for i, line in enumerate(lines)
                ])
            messages.success(request, f"{cfg['title']} {obj.number} saved.")
            if request.POST.get("then") == "preview":
                return redirect("doc_preview", kind=kind, pk=obj.pk)
            return redirect("doc_share", kind=kind, pk=obj.pk)
        if line_error:
            messages.error(request, line_error)
        lines_initial = json.loads(request.POST.get("lines_json") or "[]")
    else:
        if doc:
            form = cfg["form"](instance=doc)
            lines_initial = [{"description": li.description, "qty": str(li.qty.normalize()), "unit": li.unit,
                              "unit_price": str(li.unit_price)} for li in doc.lines.all()]
        elif report:
            initial, lines_initial = _prefill_from_report(report)
            form = cfg["form"](initial=initial)
        else:
            form = cfg["form"]()
            lines_initial = [{"description": "", "qty": "1", "unit": "", "unit_price": ""}]

    return render(request, "billing/doc_form.html", {
        "kind": kind, "cfg": cfg, "doc": doc, "form": form, "report": report or (doc.report if doc else None),
        "lines_json": json.dumps(lines_initial), "nav": kind,
    })


@login_required
def doc_share(request, kind, pk):
    doc = documents.get_document(kind, pk)
    link = documents.public_url(request, kind, doc)
    message = documents.share_message(kind, doc, link)
    email_to = doc.customer_email if kind != "report" else _first_email(doc.phone_email)
    phone = doc.customer_phone if kind != "report" else ""
    wa_phone = _wa_number(phone)
    return render(request, "billing/share.html", {
        "kind": kind, "doc": doc, "label": documents.KINDS[kind]["label"],
        "number": documents.doc_number(kind, doc), "customer": documents.doc_customer(kind, doc),
        "pdf_url": reverse("doc_pdf", args=[kind, doc.pk]), "filename": documents.filename(kind, doc),
        "public_link": link, "message": message, "email_to": email_to,
        "whatsapp_url": f"https://wa.me/{wa_phone}?text={urlquote(message)}",
        "nav": "reports" if kind == "report" else kind,
    })


def _first_email(text):
    for part in (text or "").replace(",", " ").replace("/", " ").split():
        if "@" in part:
            return part
    return ""


def _wa_number(phone):
    """PNG mobiles are 8 digits (7xxxxxxx); WhatsApp wants the country code 675."""
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) == 8 and digits.startswith("7"):
        return "675" + digits
    return digits


@login_required
def doc_pdf(request, kind, pk):
    doc = documents.get_document(kind, pk)
    return _pdf_response(kind, doc, download=bool(request.GET.get("download")))


def public_pdf(request, token):
    """Link sent to the customer by WhatsApp or email. Signed, so it can't be guessed."""
    try:
        kind, doc = documents.load_share_token(token)
    except signing.BadSignature:
        raise Http404("This link is invalid or has expired.")
    return _pdf_response(kind, doc, download=False)


def _pdf_response(kind, doc, download):
    resp = HttpResponse(documents.render_pdf(kind, doc), content_type="application/pdf")
    disp = "attachment" if download else "inline"
    resp["Content-Disposition"] = f'{disp}; filename="{documents.filename(kind, doc)}"'
    return resp


@login_required
@require_POST
def doc_email(request, kind, pk):
    doc = documents.get_document(kind, pk)
    backend = settings.MAILERS.get("default", {}).get("BACKEND", "")
    if not settings.DEBUG and backend.endswith("console.EmailBackend"):  # production without Gmail set up
        messages.error(request, "Email isn't set up on the server yet (EMAIL_HOST_USER / EMAIL_HOST_PASSWORD). "
                                "Use Share PDF instead for now.")
        return redirect("doc_share", kind=kind, pk=pk)
    to = [a.strip() for a in request.POST.get("to", "").replace(";", ",").split(",") if a.strip()]
    try:
        if not to:
            raise ValidationError("empty")
        for addr in to:
            validate_email(addr)
    except ValidationError:
        messages.error(request, "Enter a valid email address.")
        return redirect("doc_share", kind=kind, pk=pk)
    try:
        documents.email_document(request, kind, doc, to)
    except Exception as exc:  # SMTP down, bad password...
        messages.error(request, f"Email could not be sent: {exc}")
        return redirect("doc_share", kind=kind, pk=pk)
    if kind in DOC and doc.status in ("draft", "unpaid"):
        doc.status = "sent"
        doc.save(update_fields=["status", "updated_at"])
    messages.success(request, f"Emailed to {', '.join(to)} with the PDF attached.")
    return redirect("doc_share", kind=kind, pk=pk)


@login_required
@require_POST
def quote_to_invoice(request, pk):
    quote = get_object_or_404(Quotation, pk=pk)
    existing = quote.invoices.first()
    if existing and not request.POST.get("again"):
        messages.info(request, f"Invoice {existing.number} already exists for this quotation.")
        return redirect("doc_share", kind="invoice", pk=existing.pk)
    inv = Invoice.from_quotation(quote, request.user)
    if quote.status in ("draft", "sent"):
        quote.status = "accepted"
        quote.save(update_fields=["status", "updated_at"])
    messages.success(request, f"Invoice {inv.number} created from {quote.number}. Check the amounts, then share it.")
    return redirect("invoice_edit", pk=inv.pk)


@login_required
@require_POST
def set_status(request, kind, pk):
    cfg = DOC[kind]
    doc = get_object_or_404(cfg["model"], pk=pk)
    status = request.POST.get("status")
    if status not in dict(cfg["model"].STATUS):
        raise Http404
    doc.status = status
    if kind == "invoice":
        doc.paid_on = timezone.localdate() if status == "paid" else None
    doc.save()
    messages.success(request, f"{doc.number} marked {doc.get_status_display().lower()}.")
    return redirect("doc_share", kind=kind, pk=pk)


@login_required
@require_POST
def sign_report(request, pk):
    """Mechanic signs a synced report from the share screen, before sending it."""
    from inspections.serializers import Base64ImageField

    report = documents.get_document("report", pk)
    # Anyone can view a report, but only the mechanic who did it (or a supervisor) signs it.
    if not request.user.is_staff and report.mechanic_id != request.user.id:
        messages.error(request, "Only the mechanic who did this inspection can sign it.")
        return redirect("doc_share", kind="report", pk=pk)
    try:
        image = Base64ImageField().to_internal_value(request.POST.get("signature", ""))
    except Exception:
        messages.error(request, "Signature could not be read. Please sign again.")
        return redirect("doc_share", kind="report", pk=pk)
    old = report.mechanic_signature.name if report.mechanic_signature else None
    report.mechanic_signature = image
    report.save(update_fields=["mechanic_signature", "updated_at"])
    if old:
        report.mechanic_signature.storage.delete(old)
    messages.success(request, "Report signed. The PDF now includes your signature.")
    return redirect("doc_share", kind="report", pk=pk)


@login_required
def doc_preview(request, kind, pk):
    """Full-screen in-app PDF viewer (PDF.js), so phones can see the PDF without downloading it."""
    doc = documents.get_document(kind, pk)
    return render(request, "billing/preview.html", {
        "kind": kind, "doc": doc, "label": documents.KINDS[kind]["label"],
        "number": documents.doc_number(kind, doc),
        "pdf_url": reverse("doc_pdf", args=[kind, doc.pk]),
        "share_url": reverse("doc_share", args=[kind, doc.pk]),
        "edit_url": reverse(f"{kind}_edit", args=[doc.pk]) if kind in DOC else "",
    })
