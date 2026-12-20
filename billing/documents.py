"""PDF rendering and share links for the three customer documents:
inspection reports, quotations and invoices."""
from django.core import signing
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.urls import reverse

from inspections.models import InspectionReport

from . import company
from .models import Invoice, Quotation

SHARE_SALT = "ss-document-share"
SHARE_MAX_AGE = 60 * 60 * 24 * 90  # public links work for 90 days

KINDS = {
    "report": {"model": InspectionReport, "label": "Inspection Report"},
    "quote": {"model": Quotation, "label": "Quotation"},
    "invoice": {"model": Invoice, "label": "Invoice"},
}


def get_document(kind, pk):
    if kind not in KINDS:
        raise Http404
    try:
        return get_object_or_404(KINDS[kind]["model"], pk=pk)
    except (ValueError, ValidationError):  # e.g. "abc" for a numeric id, bad UUID
        raise Http404


def doc_number(kind, doc):
    return doc.report_no if kind == "report" else doc.number


def doc_customer(kind, doc):
    return (doc.company or doc.customer_name) if kind == "report" else doc.company_name


def filename(kind, doc):
    return f"{KINDS[kind]['label'].replace(' ', '-')}-{doc_number(kind, doc)}.pdf"


def render_pdf(kind, doc):
    """PDF bytes for a document, drawn with ReportLab (billing/pdf/)."""
    if kind == "report":
        from .pdf.report import build as build_report
        return build_report(doc)
    from .pdf.billing import build as build_billing
    return build_billing(kind, doc)


def share_token(kind, doc):
    return signing.dumps({"k": kind, "p": str(doc.pk)}, salt=SHARE_SALT, compress=True)


def public_url(request, kind, doc):
    return request.build_absolute_uri(reverse("public_pdf", args=[share_token(kind, doc)]))


def load_share_token(token):
    data = signing.loads(token, salt=SHARE_SALT, max_age=SHARE_MAX_AGE)
    return data["k"], get_document(data["k"], data["p"])


def share_message(kind, doc, link):
    label = KINDS[kind]["label"]
    extra = ""
    if kind in ("quote", "invoice"):
        from .templatetags.money import kina
        extra = f" Total: {kina(doc.total)}."
    return (
        f"Dear {doc_customer(kind, doc) or 'Sir/Madam'},\n\n"
        f"Please find our {label} {doc_number(kind, doc)}.{extra}\n"
        f"View / download the PDF: {link}\n\n"
        f"Regards,\n{company.LEGAL_NAME} - {company.TAGLINE}\n{company.PHONE}"
    )


def email_document(request, kind, doc, to, cc_self=True):
    label = KINDS[kind]["label"]
    body = share_message(kind, doc, public_url(request, kind, doc))
    msg = EmailMessage(
        subject=f"{company.LEGAL_NAME} - {label} {doc_number(kind, doc)}",
        body=body,
        to=to,
        cc=[company.EMAILS[0]] if cc_self else [],
        reply_to=[company.EMAILS[0]],
    )
    msg.attach(filename(kind, doc), render_pdf(kind, doc), "application/pdf")
    msg.send()
