"""Quotation and invoice PDF, laid out like the Steven & Sons quotation template."""
import io

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import BaseDocTemplate, Frame, KeepTogether, PageTemplate, Spacer, Table, TableStyle

from billing import company
from billing.templatetags.money import kina, qty

from .common import (BOLD, CREAM, CREAM_BORDER, FONT, GOLD, GOLD_LIGHT, INK, LINE, LOGO_PATH, MUTED, NAVY,
                     PAGE_H, PAGE_W, RIGHT, SLATE_BG, SLATE_BORDER, STRIPE, P, esc, numbered_canvas, style)

MARGIN = 12 * mm
BODY_W = PAGE_W - 2 * MARGIN
HEADER_H = 45 * mm
STRIP_H = 2.2 * mm
FOOTER_H = 9 * mm

S = {
    "brand": style("brand", 21, BOLD, colors.white, 24),
    "tag": style("tag", 11, FONT, GOLD_LIGHT, 13),
    "sub": style("sub", 7.4, FONT, colors.HexColor("#e5e7eb"), 9.5),
    "contact": style("contact", 7.4, FONT, colors.HexColor("#e5e7eb"), 11),
    "brands": style("brands", 7.4, FONT, GOLD_LIGHT, 10),
    "title": style("title", 18, BOLD, NAVY, 21),
    "h3": style("h3", 9.6, BOLD, NAVY, 12),
    "body": style("body", 8.6, FONT, INK, 11.5),
    "k": style("k", 8.6, FONT, INK, 12),
    "muted": style("muted", 7.2, FONT, MUTED, 9),
    "subject": style("subject", 9.6, BOLD, NAVY, 12),
    "th": style("th", 8, BOLD, colors.white, 10),
    "th_r": style("th_r", 8, BOLD, colors.white, 10, RIGHT),
    "td": style("td", 8.6, FONT, INK, 11),
    "td_r": style("td_r", 8.6, FONT, INK, 11, RIGHT),
    "td_c": style("td_c", 8.6, FONT, INK, 11, 1),
    "tot": style("tot", 8.6, FONT, INK, 11),
    "tot_r": style("tot_r", 8.6, FONT, INK, 11, RIGHT),
    "grand": style("grand", 11, BOLD, colors.white, 13),
    "grand_r": style("grand_r", 11, BOLD, colors.white, 13, RIGHT),
    "section": style("section", 9.6, BOLD, NAVY, 12),
    "term": style("term", 8.6, FONT, INK, 13.3, leftIndent=5 * mm, bulletIndent=1 * mm),
    "foot": style("foot", 6.8, FONT, colors.HexColor("#e5e7eb"), 8),
    "foot_r": style("foot_r", 6.8, FONT, colors.HexColor("#e5e7eb"), 8, RIGHT),
    "stamp": style("stamp", 20, BOLD, colors.HexColor("#059669"), 22),
}


def _header(c, doc_obj, kind):
    top = PAGE_H
    c.setFillColor(NAVY)
    c.rect(0, top - HEADER_H, PAGE_W, HEADER_H, stroke=0, fill=1)
    c.setFillColor(GOLD)
    c.rect(0, top - HEADER_H - STRIP_H, PAGE_W, STRIP_H, stroke=0, fill=1)

    # logo on a white square
    box, pad = 33 * mm, 2 * mm
    lx, ly = MARGIN, top - HEADER_H + (HEADER_H - box) / 2
    c.setFillColor(colors.white)
    c.rect(lx, ly, box, box, stroke=0, fill=1)
    c.drawImage(str(LOGO_PATH), lx + pad, ly + pad, box - 2 * pad, box - 2 * pad, preserveAspectRatio=True, mask="auto")

    # brand block
    contact_w = 64 * mm
    bx = lx + box + 6 * mm
    bw = PAGE_W - MARGIN - contact_w - 4 * mm - bx
    y = top - HEADER_H / 2 + 11 * mm
    for text, st, gap in ((company.NAME, S["brand"], 1.5 * mm), (company.TAGLINE, S["tag"], 2.5 * mm),
                          (company.SUBLINE, S["sub"], 0)):
        para = P(esc(text), st)
        _, h = para.wrap(bw, 50 * mm)
        y -= h
        para.drawOn(c, bx, y)
        y -= gap

    # contact block
    lines = [esc(x) for x in company.POSTAL_ADDRESS] + [esc(company.PHONE)]
    for i, e in enumerate(company.EMAILS):
        lines.append(("E: " if i == 0 else "&nbsp;&nbsp;&nbsp;&nbsp;") + esc(e))
    contact = P("<br/>".join(lines), S["contact"])
    brands = P(esc(company.BRANDS), S["brands"])
    cx = PAGE_W - MARGIN - contact_w
    _, ch = contact.wrap(contact_w, 80 * mm)
    _, bh = brands.wrap(contact_w, 20 * mm)
    total = ch + 1.5 * mm + bh
    cy = top - (HEADER_H - total) / 2 - ch
    contact.drawOn(c, cx, cy)
    brands.drawOn(c, cx, cy - 1.5 * mm - bh)



def _stamp(c, doc_obj, kind):
    """Drawn after the page content so it sits on top, like a rubber stamp."""
    if kind == "invoice" and doc_obj.status == "paid":
        top = PAGE_H
        c.saveState()
        c.translate(PAGE_W - 58 * mm, top - 58 * mm)
        c.rotate(6)
        c.setFillAlpha(0.85)
        c.setStrokeAlpha(0.85)
        label = "PAID" + (f" {doc_obj.paid_on:%d/%m/%Y}" if doc_obj.paid_on else "")
        c.setFont(BOLD, 20)
        w = c.stringWidth(label, BOLD, 20)
        green = colors.HexColor("#059669")
        c.setStrokeColor(green)
        c.setFillColor(green)
        c.setLineWidth(1 * mm)
        c.rect(-w / 2 - 5 * mm, -3 * mm, w + 10 * mm, 11 * mm, stroke=1, fill=0)
        c.drawCentredString(0, 0, label)
        c.restoreState()


def _footer(c, page, total):
    c.setFillColor(NAVY)
    c.rect(0, 0, PAGE_W, FOOTER_H, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#e5e7eb"))
    c.setFont(FONT, 6.8)
    c.drawString(MARGIN, 3.4 * mm, company.FOOTER)
    c.drawRightString(PAGE_W - MARGIN, 3.4 * mm, f"Page {page} of {total}")


def _box(rows, width, bg, border):
    t = Table([[r] for r in rows], colWidths=[width])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.3 * mm, border),
        ("LEFTPADDING", (0, 0), (-1, -1), 3.5 * mm), ("RIGHTPADDING", (0, 0), (-1, -1), 3.5 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 0.4 * mm), ("BOTTOMPADDING", (0, 0), (-1, -1), 0.4 * mm),
        ("TOPPADDING", (0, 0), (-1, 0), 3 * mm), ("BOTTOMPADDING", (0, -1), (-1, -1), 3 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 1.6 * mm),
    ]))
    return t


def _kv(label, value):
    return P(f'<font color="#4b5563">{label}</font> {value}', S["k"])


def build(kind, doc_obj):
    is_quote = kind == "quote"
    word = "Quotation" if is_quote else "Invoice"
    lines = list(doc_obj.lines.all())
    story = []

    story += [P("QUOTATION" if is_quote else "INVOICE", S["title"]), Spacer(1, 1 * mm)]
    rule = Table([[""]], colWidths=[34 * mm], rowHeights=[0.9 * mm], hAlign="LEFT")
    rule.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), GOLD)]))
    story += [rule, Spacer(1, 4 * mm)]

    # Bill To | document number boxes
    half = (BODY_W - 6 * mm) / 2
    bill = _box([
        P("Bill To:", S["h3"]),
        _kv("Company Name:", f"<b>{esc(doc_obj.company_name)}</b>"),
        _kv("Attention:", esc(doc_obj.attention)),
        _kv("Phone / Email:", esc(doc_obj.phone_email)),
        _kv("Project / Vessel:", esc(doc_obj.project_vessel)),
    ], half, SLATE_BG, SLATE_BORDER)
    info = [P(f"{word} No: {esc(doc_obj.number)}", S["h3"]), _kv("Date:", f"{doc_obj.date:%d / %m / %Y}")]
    if is_quote:
        info.append(_kv("Valid Until:", f"{doc_obj.valid_until:%d / %m / %Y} ({company.QUOTE_VALID_DAYS} Days)"))
    else:
        info.append(_kv("Due Date:", f"{doc_obj.due_date:%d / %m / %Y}"))
        if doc_obj.quotation:
            info.append(_kv("Quotation Ref:", esc(doc_obj.quotation.number)))
    if doc_obj.report:
        info.append(_kv("Inspection Report:", esc(doc_obj.report.report_no)))
    info.append(_kv("Prepared By:", esc(doc_obj.prepared_by)))
    info.append(P("Contact: " + esc(company.PHONE.replace("Ph: ", "")), S["muted"]))
    numbox = _box(info, half, CREAM, CREAM_BORDER)
    boxes = Table([[bill, "", numbox]], colWidths=[half, 6 * mm, half])
    boxes.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    story += [boxes, Spacer(1, 4 * mm)]

    story.append(P(f"Subject: {word} for {esc(doc_obj.subject)}", S["subject"]))
    story.append(Spacer(1, 1 * mm))
    story.append(P("Dear Sir/Madam, Thank you for your inquiry. We are pleased to submit our quotation below:"
                   if is_quote else "Dear Sir/Madam, Please find below our invoice for the work carried out:", S["body"]))
    story.append(Spacer(1, 3 * mm))

    # Line items
    widths = [10 * mm, None, 14 * mm, 14 * mm, 27 * mm, 30 * mm]
    widths[1] = BODY_W - sum(w for w in widths if w)
    data = [[P("No.", S["th"]), P("Description of Work / Materials / Labour", S["th"]), P("Qty", S["th"]),
             P("Unit", S["th"]), P("Unit Price", S["th_r"]), P(f"Amount ({company.CURRENCY})", S["th_r"])]]
    for i, li in enumerate(lines, 1):
        data.append([P(str(i), S["td"]), P(esc(li.description), S["td"]), P(qty(li.qty), S["td_c"]),
                     P(esc(li.unit), S["td_c"]), P(kina(li.unit_price), S["td_r"]), P(kina(li.amount), S["td_r"])])
    for i in range(len(lines) + 1, max(7, len(lines) + 1)):  # a few blank rows, like the paper template
        data.append([P(str(i), S["td"]), "", "", "", "", ""])
    items = Table(data, colWidths=widths, repeatRows=1)
    st = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 1.7 * mm), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.7 * mm),
        ("TOPPADDING", (0, 0), (-1, 0), 2.2 * mm), ("BOTTOMPADDING", (0, 0), (-1, 0), 2.2 * mm),
        ("LEFTPADDING", (0, 0), (-1, -1), 2 * mm), ("RIGHTPADDING", (0, 0), (-1, -1), 2 * mm),
        ("LEFTPADDING", (0, 0), (0, -1), 1.6 * mm), ("RIGHTPADDING", (0, 0), (0, -1), 0.5 * mm),
        ("LINEBELOW", (0, 1), (-1, -1), 0.2 * mm, LINE),
    ]
    st += [("BACKGROUND", (0, r), (-1, r), STRIPE) for r in range(2, len(data), 2)]
    st += [("ROWHEIGHT", (0, r), (-1, r), 7 * mm) for r in range(len(lines) + 1, len(data))]
    items.setStyle(TableStyle(st))
    story += [items, Spacer(1, 2 * mm)]

    # Totals
    gst_label = f"GST {company.GST_RATE}%" + ("" if doc_obj.gst_applicable else " (not applicable)") + ":"
    totals = Table([
        [P(f"Sub Total ({company.CURRENCY}):", S["tot"]), P(kina(doc_obj.subtotal), S["tot_r"])],
        [P(gst_label, S["tot"]), P(kina(doc_obj.gst), S["tot_r"])],
        [P("TOTAL AMOUNT:", S["grand"]), P(kina(doc_obj.total), S["grand_r"])],
    ], colWidths=[50 * mm, 32 * mm], hAlign="RIGHT")
    totals.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, 1), 0.2 * mm, LINE),
        ("BACKGROUND", (0, 2), (-1, 2), NAVY),
        ("TOPPADDING", (0, 0), (-1, -1), 2 * mm), ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm),
        ("LEFTPADDING", (0, 0), (-1, -1), 2.5 * mm), ("RIGHTPADDING", (0, 0), (-1, -1), 2.5 * mm),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(totals)

    if doc_obj.notes:
        story += [Spacer(1, 4.5 * mm), P("Notes:", S["section"]), Spacer(1, 1.2 * mm), P(esc(doc_obj.notes), S["body"])]

    terms = company.QUOTE_TERMS if is_quote else company.INVOICE_TERMS
    block = [Spacer(1, 4.5 * mm), P("Terms &amp; Conditions:", S["section"]), Spacer(1, 1.2 * mm)]
    for i, t in enumerate(terms, 1):
        block.append(P(f'<bullet>{i}.</bullet>{esc(t)}', S["term"]))
    story += block

    if not is_quote:
        bank = company.BANK_DETAILS or "BSP account details will be provided."
        bt = Table([[P(f"<b>Payment details:</b> {esc(bank)}", S["body"])]], colWidths=[BODY_W])
        bt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fffbeb")),
            ("BOX", (0, 0), (-1, -1), 0.3 * mm, GOLD, None, (2, 1.5)),
            ("TOPPADDING", (0, 0), (-1, -1), 3 * mm), ("BOTTOMPADDING", (0, 0), (-1, -1), 3 * mm),
            ("LEFTPADDING", (0, 0), (-1, -1), 3 * mm),
        ]))
        story += [Spacer(1, 2 * mm), bt]

    # Sign-off
    half_s = (BODY_W - 10 * mm) / 2
    line = Table([[""]], colWidths=[half_s], rowHeights=[9 * mm])
    line.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.3 * mm, colors.HexColor("#374151"))]))
    prepared = [P("Prepared By:", S["section"]), line, Spacer(1, 1 * mm), P(f"<b>{esc(company.SIGNATORY)}</b>", S["body"]),
                P(esc(f"{company.LEGAL_NAME} | {company.PHONE.replace('Ph: ', '')} | E: {company.EMAILS[0]}"), S["muted"])]
    accepted = [P("Accepted By Client:" if is_quote else "Received By Client:", S["section"]), Spacer(1, 1.5 * mm),
                P("Name: " + "_" * 40, S["body"]), Spacer(1, 3 * mm),
                P(f"Signature: {'_' * 22} &nbsp; Date: ____/____/{doc_obj.date:%Y}", S["body"]), Spacer(1, 2 * mm),
                P("Company Stamp:", S["muted"])]
    signs = Table([[prepared, "", accepted]], colWidths=[half_s, 10 * mm, half_s])
    signs.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    story += [Spacer(1, 3 * mm), KeepTogether(signs)]

    buf = io.BytesIO()
    doc = BaseDocTemplate(buf, pagesize=(PAGE_W, PAGE_H), title=f"{word} {doc_obj.number}",
                          author=company.LEGAL_NAME, subject=doc_obj.subject)
    first = Frame(MARGIN, FOOTER_H + 4 * mm, BODY_W, PAGE_H - HEADER_H - STRIP_H - 6 * mm - FOOTER_H - 4 * mm,
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="first")
    later = Frame(MARGIN, FOOTER_H + 4 * mm, BODY_W, PAGE_H - 12 * mm - FOOTER_H - 4 * mm,
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="later")
    doc.addPageTemplates([
        PageTemplate(id="First", frames=[first], onPage=lambda c, d: _header(c, doc_obj, kind),
                     onPageEnd=lambda c, d: _stamp(c, doc_obj, kind), autoNextPageTemplate="Later"),
        PageTemplate(id="Later", frames=[later]),
    ])
    doc.build(story, canvasmaker=numbered_canvas(_footer))
    return buf.getvalue()
