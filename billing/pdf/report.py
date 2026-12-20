"""Inspection & Service Maintenance Report PDF, laid out like the paper form."""
import io

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import BaseDocTemplate, Frame, KeepTogether, PageTemplate, Spacer, Table, TableStyle

from .common import (AMBER, BOLD, CHARCOAL, FONT, INK, LINE, LINE_DARK, LOGO_PATH, PAGE_H, PAGE_W, Badge, CheckBox, P,
                     cover_image, esc, field_image, fit_image, numbered_canvas, style)

MARGIN = 10 * mm
BODY_W = PAGE_W - 2 * MARGIN
HEADER_H = 34 * mm
FOOTER_H = 10 * mm

S = {
    "brand": style("brand", 19, FONT, colors.white, 22),
    "sub": style("sub", 7.4, FONT, colors.HexColor("#d1d5db"), 9),
    "title": style("title", 10.5, BOLD, AMBER, 14),
    "title_sub": style("title_sub", 7, FONT, colors.HexColor("#e5e7eb"), 9),
    "sec": style("sec", 8.6, BOLD, INK, 10.5),
    "k": style("k", 8, BOLD, INK, 10),
    "v": style("v", 8, FONT, INK, 10),
    "th": style("th", 7.4, BOLD, colors.white, 9),
    "td": style("td", 8, FONT, INK, 10),
    "muted": style("muted", 8, FONT, colors.HexColor("#6b7280"), 10),
    "legend": style("legend", 7.2, BOLD, INK, 9),
    "cap": style("cap", 7, FONT, colors.HexColor("#4b5563"), 8.5),
    "body": style("body", 8, FONT, INK, 12),
}

JOB_TYPES = [("inspection", "Inspection"), ("scheduled", "Scheduled Service"),
             ("breakdown", "Breakdown"), ("commissioning", "Commissioning")]
SERVICE_TYPES = ["250H", "500H", "1000H", "2000H"]
STD_TASKS = ["Engine oil drained and replaced", "Oil filter(s) replaced", "Fuel filter(s) replaced",
             "Air filter cleaned / replaced", "Coolant checked / topped up / replaced"]
UNIT_FIELDS = [
    ("Application", "application"), ("Engine Make / Model", "engine_make_model"),
    ("Engine Serial No. (ESN)", "engine_serial_no"), ("Arrangement No.", "arrangement_no"),
    ("Alternator / Genset Model", "alternator_genset_model"), ("Genset Serial No.", "genset_serial_no"),
    ("Rating: kW / kVA / RPM", "rating_spec"), ("Engine Hours (SMU)", "engine_hours_smu"),
    ("Location Onboard", "location_onboard"), ("Last Service Date / Hours", "last_service_info"),
]

PAD = [("LEFTPADDING", (0, 0), (-1, -1), 1.8 * mm), ("RIGHTPADDING", (0, 0), (-1, -1), 1.8 * mm),
       ("TOPPADDING", (0, 0), (-1, -1), 1.4 * mm), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.4 * mm),
       ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]


def _header(c, r):
    top = PAGE_H
    c.setFillColor(CHARCOAL)
    c.rect(0, top - HEADER_H, PAGE_W, HEADER_H, stroke=0, fill=1)
    d = 22 * mm
    lx, ly = MARGIN, top - HEADER_H + (HEADER_H - d) / 2
    c.setFillColor(colors.white)
    c.circle(lx + d / 2, ly + d / 2, d / 2, stroke=0, fill=1)
    c.drawImage(str(LOGO_PATH), lx + .8 * mm, ly + .8 * mm, d - 1.6 * mm, d - 1.6 * mm, preserveAspectRatio=True, mask="auto")

    title_w = 62 * mm
    bx = lx + d + 5 * mm
    brand, sub = P("STEVEN &amp; SONS LTD", S["brand"]), P("Marine &amp; Power Generation Services | Port Moresby, PNG", S["sub"])
    bw = PAGE_W - MARGIN - title_w - 4 * mm - bx
    _, h1 = brand.wrap(bw, 30 * mm)
    _, h2 = sub.wrap(bw, 20 * mm)
    y = top - HEADER_H / 2 + (h1 + h2 + 1.5 * mm) / 2
    brand.drawOn(c, bx, y - h1)
    sub.drawOn(c, bx, y - h1 - 1.5 * mm - h2)

    t, ts = P("INSPECTION &amp; SERVICE<br/>MAINTENANCE REPORT", S["title"]), P("CAT-Style | Genset &amp; Marine Engine", S["title_sub"])
    tx = PAGE_W - MARGIN - title_w
    _, t1 = t.wrap(title_w, 30 * mm)
    _, t2 = ts.wrap(title_w, 10 * mm)
    y = top - HEADER_H / 2 + (t1 + t2 + 1.5 * mm) / 2
    t.drawOn(c, tx, y - t1)
    ts.drawOn(c, tx, y - t1 - 1.5 * mm - t2)


def _footer_for(r):
    def footer(c, page, total):
        c.setStrokeColor(LINE_DARK)
        c.setLineWidth(.2 * mm)
        c.line(MARGIN, FOOTER_H - 2 * mm, PAGE_W - MARGIN, FOOTER_H - 2 * mm)
        c.setFillColor(colors.HexColor("#6b7280"))
        c.setFont(FONT, 6.8)
        c.drawString(MARGIN, FOOTER_H - 5.5 * mm, f"Steven & Sons Ltd · {r.report_no} · {r.vessel_or_site}")
        c.drawRightString(PAGE_W - MARGIN, FOOTER_H - 5.5 * mm, f"Page {page} of {total}")
    return footer


def _section_bar(title):
    t = Table([[P(title, S["sec"])]], colWidths=[BODY_W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), AMBER), ("BOX", (0, 0), (-1, -1), .3 * mm, CHARCOAL),
                           ("LEFTPADDING", (0, 0), (-1, -1), 2.5 * mm), ("TOPPADDING", (0, 0), (-1, -1), 1.4 * mm),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 1.4 * mm)]))
    return t


def _kv_table(rows):
    t = Table([[P(k, S["k"]), v if not isinstance(v, str) else P(v, S["v"])] for k, v in rows],
              colWidths=[45 * mm, BODY_W - 45 * mm])
    t.setStyle(TableStyle(PAD + [("LINEBELOW", (0, 0), (-1, -1), .2 * mm, LINE_DARK)]))
    return t


def _grid(header, rows, widths, empty=None, title=None):
    """Dark-header table. With a title, the gold section bar is the table's first row,
    so a long table can break across pages and repeat bar + header on the next page."""
    data = [[P(h, S["th"]) for h in header]]
    if title:
        data.insert(0, [P(title, S["sec"])] + [""] * (len(header) - 1))
    for row in rows:
        data.append([cell if not isinstance(cell, str) else P(cell, S["td"]) for cell in row])
    if not rows and empty:
        data.append([P(empty, S["muted"])] + [""] * (len(header) - 1))
    h = 1 if title else 0  # index of the dark header row
    t = Table(data, colWidths=widths, repeatRows=h + 1)
    st = PAD + [("BACKGROUND", (0, h), (-1, h), CHARCOAL), ("LINEBELOW", (0, h + 1), (-1, -1), .2 * mm, LINE),
                ("TOPPADDING", (0, h), (-1, h), 1.6 * mm), ("BOTTOMPADDING", (0, h), (-1, h), 1.6 * mm)]
    st += [("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f9fafb")) for i in range(h + 2, len(data), 2)]
    if title:
        st += [("SPAN", (0, 0), (-1, 0)), ("BACKGROUND", (0, 0), (-1, 0), AMBER),
               ("BOX", (0, 0), (-1, 0), .3 * mm, CHARCOAL), ("LEFTPADDING", (0, 0), (-1, 0), 2.5 * mm),
               ("LINEBELOW", (0, 0), (-1, 0), 1.5 * mm, colors.white)]  # white gap under the bar
    if not rows and empty:
        st.append(("SPAN", (0, h + 1), (-1, h + 1)))
    t.setStyle(TableStyle(st))
    return t


def _ticks(items):
    """Row of [box] label  [box] label ..."""
    cells, widths = [], []
    for checked, label in items:
        cells += [CheckBox(checked), P(label, S["v"])]
        widths += [5 * mm, None]
    return cells, widths


def _tick_row(items, total_w, label_ws):
    cells, widths = _ticks(items)
    widths = [w if w else label_ws.pop(0) for w in widths]
    t = Table([cells], colWidths=widths, hAlign="LEFT")
    t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 1 * mm),
                           ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return t


def _section(title, *flowables, keep=True):
    """Small sections stay on one page. Long tables (keep=False) may continue on the
    next page, with the header row repeated; the bar never sits alone at a page bottom."""
    bar = _section_bar(title)
    gap = Spacer(1, 1.5 * mm)
    if keep:
        return [KeepTogether([Spacer(1, 4.5 * mm), bar, gap, *flowables])]
    bar.keepWithNext = True
    gap.keepWithNext = True
    return [Spacer(1, 4.5 * mm), bar, gap, *flowables]


def build(r):
    units = {u.unit_number: u for u in r.units.all()}
    items = list(r.checklist_items.all())
    done = r.tasks_completed or []
    task_other = "; ".join(t.split(":", 1)[1].strip() for t in done if t.startswith("Other:"))
    service_other = r.service_interval.split(":", 1)[1].strip() if r.service_interval.startswith("Other:") else ""
    date = f"{r.inspection_date:%d / %m / %Y}"
    story = []

    job = _tick_row([(r.job_type == v, label) for v, label in JOB_TYPES], None, [20 * mm, 30 * mm, 20 * mm, 26 * mm])
    story += _section("1.&nbsp; JOB &amp; CUSTOMER INFORMATION", _kv_table([
        ("Report No.:", esc(r.report_no)), ("Date of Inspection:", date),
        ("Vessel / Site Name:", esc(r.vessel_or_site)), ("Location / Port:", esc(r.location_port)),
        ("Job Type:", job),
    ]))
    story += _section("2.&nbsp; CUSTOMER INFORMATION", _kv_table([
        ("Customer Name:", esc(r.customer_name)), ("Company:", esc(r.company)),
        ("Contact Person:", esc(r.contact_person)), ("Phone / Email:", esc(r.phone_email)),
        ("Address:", esc(r.address)),
    ]))

    def uval(u, attr):
        if not u:
            return ""
        v = u.get_application_display() if attr == "application" else getattr(u, attr)
        return esc(v) if v is not None else ""

    w3 = (BODY_W - 52 * mm) / 2
    story += _section(
        "3.&nbsp; EQUIPMENT IDENTIFICATION",
        _grid(["FIELD", "UNIT 1", "UNIT 2"], [[label, uval(units.get(1), a), uval(units.get(2), a)] for label, a in UNIT_FIELDS],
              [52 * mm, w3, w3]),
        Spacer(1, 1.5 * mm),
        P("&nbsp;Condition Rating: G = Good &nbsp;|&nbsp; F = Fair - Monitor &nbsp;|&nbsp; A = Attention Required "
          "&nbsp;|&nbsp; C = Critical &nbsp;|&nbsp; N/A", S["legend"]),
    )

    for title, section_id in (("4.&nbsp; INSPECTION CHECKLIST - ENGINE", "4_engine"),
                              ("5.&nbsp; MARINE GEAR / GENSET SPECIFIC", "5_marine_genset")):
        rows = [[esc(c.item_code), esc(c.item_name), Badge(c.rating), esc(c.findings)] for c in items if c.section == section_id]
        story += [Spacer(1, 4.5 * mm), _grid(["NO.", "INSPECTION ITEM", "RATING", "FINDINGS / COMMENTS"], rows,
                                             [11 * mm, BODY_W - 11 * mm - 16 * mm - 66 * mm, 16 * mm, 66 * mm], title=title)]

    story += _section("6.&nbsp; OPERATIONAL TEST RESULTS", _grid(
        ["PARAMETER", "AT IDLE", "AT RATED LOAD", "SPEC / STATUS"],
        [[esc(x.parameter), esc(x.at_idle), esc(x.at_rated_load), esc(x.spec_status)] for x in r.readings.all()],
        [BODY_W - 96 * mm, 30 * mm, 30 * mm, 36 * mm]))

    story += _section("ACTIVE FAULT CODES FOUND &nbsp;(SPN / FMI)", _grid(
        ["CODE", "DESCRIPTION", "SOURCE", "ACTIVE / LOGGED"],
        [[esc(f.code), esc(f.description), esc(f.source), f.get_status_display()] for f in r.fault_codes.all()],
        [28 * mm, BODY_W - 86 * mm, 32 * mm, 26 * mm], empty="No fault codes found."))

    service = Table([[P("<b>Service Type:</b>", S["v"]),
                      _tick_row([(r.service_interval == s, s) for s in SERVICE_TYPES] +
                                [(bool(service_other), "Other: " + esc(service_other))], None,
                                [11 * mm, 11 * mm, 13 * mm, 13 * mm, 70 * mm])]],
                    colWidths=[24 * mm, BODY_W - 24 * mm], hAlign="LEFT")
    service.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                 ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm)]))
    tasks = [_tick_row([(t in done, t)], None, [BODY_W - 6 * mm]) for t in STD_TASKS]
    tasks.append(_tick_row([(bool(task_other), "Other: " + esc(task_other))], None, [BODY_W - 6 * mm]))
    task_list = []
    for t in tasks:
        task_list += [t, Spacer(1, 1.1 * mm)]
    story += _section("7.&nbsp; SERVICE / MAINTENANCE PERFORMED", service, *task_list)

    story += _section("FLUIDS &amp; PARTS USED", _grid(
        ["FLUID / PART", "TYPE / PART NO.", "QTY", "CONDITION"],
        [[esc(p.fluid_or_part), esc(p.type_or_part_no), esc(p.qty), esc(p.condition)] for p in r.parts_used.all()],
        [(BODY_W - 62 * mm) / 2, (BODY_W - 62 * mm) / 2, 22 * mm, 40 * mm], empty="None recorded."))

    if r.mechanic_notes:
        notes = Table([[P(esc(r.mechanic_notes), S["body"])]], colWidths=[BODY_W])
        notes.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 1.5 * mm)]))
        story += _section("MECHANIC NOTES &amp; RECOMMENDATIONS", notes)

    photos = [(field_image(p.image), p.caption) for p in r.photos.all()]
    photos = [(d, cap) for d, cap in photos if d]
    if photos:
        pw, ph = 58 * mm, 42 * mm
        cells = []
        for i, (data, cap) in enumerate(photos, 1):
            cells.append([cover_image(data, pw, ph), Spacer(1, .6 * mm), P(f"{i}. {esc(cap)}", S["cap"])])
        rows = [cells[i:i + 3] + [""] * (3 - len(cells[i:i + 3])) for i in range(0, len(cells), 3)]
        grid = Table(rows, colWidths=[BODY_W / 3] * 3, hAlign="LEFT")
        grid.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                  ("BOTTOMPADDING", (0, 0), (-1, -1), 3 * mm)]))
        story += _section("INSPECTION PHOTOS", grid, keep=len(rows) == 1)

    mech = r.mechanic
    sw = (BODY_W - 8 * mm) / 2

    def sign_box(title, image_file, name):
        data = field_image(image_file)
        if data:
            sig = fit_image(data, sw - 6 * mm, 20 * mm)
        else:
            sig = Table([[""]], colWidths=[sw - 6 * mm], rowHeights=[20 * mm])
            sig.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), .3 * mm, colors.HexColor("#374151"))]))
        return [P(f"<b>{title}</b>", S["v"]), Spacer(1, 1 * mm), sig, Spacer(1, 1 * mm),
                P(f"Name: {esc(name)}", S["v"]), P(f"Date: {date}", S["muted"])]

    signs = Table([[sign_box("Mechanic / Technician", r.mechanic_signature, mech.get_full_name() or mech.username), "",
                    sign_box("Client / Chief Engineer", r.client_signature, r.client_signed_name)]],
                  colWidths=[sw, 8 * mm, sw])
    signs.setStyle(TableStyle([("BOX", (0, 0), (0, 0), .3 * mm, LINE_DARK), ("BOX", (2, 0), (2, 0), .3 * mm, LINE_DARK),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 2.5 * mm),
                               ("TOPPADDING", (0, 0), (-1, -1), 2.5 * mm), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5 * mm)]))
    story += _section("SIGN-OFF", signs)

    buf = io.BytesIO()
    doc = BaseDocTemplate(buf, pagesize=(PAGE_W, PAGE_H), title=f"Inspection Report {r.report_no}",
                          author="Steven & Sons Ltd", subject=r.vessel_or_site)
    first = Frame(MARGIN, FOOTER_H + 2 * mm, BODY_W, PAGE_H - HEADER_H - 1 * mm - FOOTER_H - 2 * mm,
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    later = Frame(MARGIN, FOOTER_H + 2 * mm, BODY_W, PAGE_H - 6 * mm - FOOTER_H - 2 * mm,
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([
        PageTemplate(id="First", frames=[first], onPage=lambda c, d: _header(c, r), autoNextPageTemplate="Later"),
        PageTemplate(id="Later", frames=[later]),
    ])
    doc.build(story, canvasmaker=numbered_canvas(_footer_for(r)))
    return buf.getvalue()
