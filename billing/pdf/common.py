"""Shared ReportLab pieces: fonts, colours, styles, page numbering and small drawings."""
import io
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import Flowable, Image, Paragraph

FONT_DIR = Path(__file__).parent / "fonts"
pdfmetrics.registerFont(TTFont("DejaVu", str(FONT_DIR / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu", boldItalic="DejaVu-Bold")
FONT, BOLD = "DejaVu", "DejaVu-Bold"

PAGE_W, PAGE_H = 210 * mm, 297 * mm
LOGO_PATH = Path(__file__).parent / "logo.jpg"  # JPEG keeps every PDF small

# Quotation / invoice palette (from the Steven & Sons template)
NAVY = colors.HexColor("#0d2347")
GOLD = colors.HexColor("#c9a24a")
GOLD_LIGHT = colors.HexColor("#d6b25e")
CREAM = colors.HexColor("#fdf6dc")
CREAM_BORDER = colors.HexColor("#ead9a0")
# Inspection report palette (from the paper form)
CHARCOAL = colors.HexColor("#1c1f24")
AMBER = colors.HexColor("#f2b51f")

INK = colors.HexColor("#1f2937")
GREY = colors.HexColor("#4b5563")
MUTED = colors.HexColor("#9ca3af")
LINE = colors.HexColor("#e5e7eb")
LINE_DARK = colors.HexColor("#d1d5db")
STRIPE = colors.HexColor("#f3f4f6")
SLATE_BG = colors.HexColor("#f8fafc")
SLATE_BORDER = colors.HexColor("#cbd5e1")

RATING_COLORS = {
    "G": (colors.HexColor("#059669"), colors.white),
    "F": (colors.HexColor("#facc15"), colors.HexColor("#111111")),
    "A": (colors.HexColor("#f97316"), colors.HexColor("#111111")),
    "C": (colors.HexColor("#dc2626"), colors.white),
    "NA": (colors.HexColor("#e5e7eb"), colors.HexColor("#374151")),
}


def style(name, size=8.6, font=FONT, color=INK, leading=None, align=TA_LEFT, **kw):
    return ParagraphStyle(name, fontName=font, fontSize=size, textColor=color,
                          leading=leading or size * 1.3, alignment=align, **kw)


def P(text, st):
    return Paragraph(text, st)


def esc(value):
    """Escape user text for ReportLab paragraphs (they use a small XML markup)."""
    if value is None:
        return ""
    return (str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace("\n", "<br/>"))


RIGHT = TA_RIGHT


class NumberedCanvas(rl_canvas.Canvas):
    """Canvas that knows the page count, for "Page x of y"."""

    footer = None  # callable(canvas, page_no, page_count), set per document

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved = []

    def showPage(self):
        self._saved.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved)
        for state in self._saved:
            self.__dict__.update(state)
            if self.footer:
                type(self).footer(self, self._pageNumber, total)
            super().showPage()
        super().save()


def numbered_canvas(footer):
    return type("Canvas", (NumberedCanvas,), {"footer": staticmethod(footer)})


class CheckBox(Flowable):
    """Square tick box like the paper form."""

    def __init__(self, checked, size=3.4 * mm, color=CHARCOAL):
        super().__init__()
        self.checked, self.size, self.color = checked, size, color
        self.width = self.height = size

    def draw(self):
        c, s = self.canv, self.size
        c.setStrokeColor(self.color)
        c.setLineWidth(0.3 * mm)
        c.rect(0, 0, s, s)
        if self.checked:
            c.setLineWidth(0.45 * mm)
            c.lines([(s * .2, s * .52, s * .42, s * .25), (s * .42, s * .25, s * .82, s * .8)])


class Badge(Flowable):
    """Coloured G / F / A / C / N/A rating chip."""

    def __init__(self, rating):
        super().__init__()
        self.rating = rating if rating in RATING_COLORS else "NA"
        self.width, self.height = 9 * mm, 4.2 * mm

    def draw(self):
        bg, fg = RATING_COLORS[self.rating]
        c = self.canv
        c.setFillColor(bg)
        c.roundRect(0, 0, self.width, self.height, 1 * mm, stroke=0, fill=1)
        c.setFillColor(fg)
        c.setFont(BOLD, 7.2)
        c.drawCentredString(self.width / 2, 1.25 * mm, "N/A" if self.rating == "NA" else self.rating)


def field_image(field_file):
    """Open an ImageField's file (local disk or S3/R2) as bytes, or None."""
    if not field_file:
        return None
    try:
        field_file.open("rb")
        data = field_file.read()
        field_file.close()
        return data
    except (FileNotFoundError, OSError, ValueError):
        return None


def fit_image(data, max_w, max_h):
    """Image flowable scaled to fit inside max_w x max_h, keeping its shape."""
    reader = ImageReader(io.BytesIO(data))
    iw, ih = reader.getSize()
    scale = min(max_w / iw, max_h / ih)
    img = Image(io.BytesIO(data), width=iw * scale, height=ih * scale)
    img.hAlign = "LEFT"
    return img


def cover_image(data, w, h):
    """Image cropped to fill exactly w x h (like CSS object-fit: cover)."""
    im = PILImage.open(io.BytesIO(data))
    im = im.convert("RGB")
    target = w / h
    iw, ih = im.size
    if iw / ih > target:
        nw = int(ih * target)
        im = im.crop(((iw - nw) // 2, 0, (iw - nw) // 2 + nw, ih))
    else:
        nh = int(iw / target)
        im = im.crop((0, (ih - nh) // 2, iw, (ih - nh) // 2 + nh))
    im.thumbnail((int(w / mm * 12), int(h / mm * 12)))  # ~300 dpi, keeps the PDF small
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82)
    buf.seek(0)
    return Image(buf, width=w, height=h)
