"""Image helpers: convert uploads to compressed WebP for low-bandwidth readers."""
import re
from io import BytesIO
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp"}


def is_image_name(name):
    return Path(name or "").suffix.lower() in IMAGE_EXTENSIONS


def needs_webp_conversion(field_file):
    """True for a freshly uploaded file, or any stored image that is not yet WebP."""
    if not field_file:
        return False
    newly_uploaded = not getattr(field_file, "_committed", True)
    not_webp = not field_file.name.lower().endswith(".webp")
    return is_image_name(field_file.name) and (newly_uploaded or not_webp)


def compress_to_webp(field_file, max_width, quality=None):
    """
    Return a ContentFile with the image resized to ``max_width`` and encoded as
    WebP, or None if the file is not a readable image.
    """
    quality = quality or settings.WEBP_QUALITY
    try:
        field_file.open("rb")
        field_file.seek(0)
        image = Image.open(field_file)
        image = ImageOps.exif_transpose(image)
    except (UnidentifiedImageError, OSError, ValueError):
        return None

    has_alpha = image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info)
    image = image.convert("RGBA" if has_alpha else "RGB")

    if image.width > max_width:
        ratio = max_width / float(image.width)
        image = image.resize((max_width, max(1, int(image.height * ratio))), Image.LANCZOS)

    buffer = BytesIO()
    image.save(buffer, format="WEBP", quality=quality, method=6)
    stem = Path(field_file.name).stem[:80] or "image"
    return ContentFile(buffer.getvalue(), name=f"{stem}.webp")


def convert_field_to_webp(instance, field_name, max_width):
    """Convert ``instance.<field_name>`` to WebP in place (without saving the model)."""
    field_file = getattr(instance, field_name)
    if not needs_webp_conversion(field_file):
        return
    old_name = field_file.name if getattr(field_file, "_committed", False) else None
    webp = compress_to_webp(field_file, max_width=max_width)
    if webp is None:
        return
    field_file.save(webp.name, webp, save=False)
    if old_name and old_name != field_file.name:
        storage = field_file.storage
        if storage.exists(old_name):
            storage.delete(old_name)


YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def youtube_video_id(url_or_id):
    """Return the 11-character video ID from any YouTube link (or a bare ID), else ''."""
    value = (url_or_id or "").strip()
    if YOUTUBE_ID_RE.match(value):
        return value
    parsed = urlparse(value)
    host = parsed.netloc.lower().split(":")[0]
    for prefix in ("www.", "m.", "music."):
        host = host.removeprefix(prefix)
    video_id = ""
    if host == "youtu.be":
        video_id = parsed.path.lstrip("/").split("/")[0]
    elif host.endswith("youtube.com") or host.endswith("youtube-nocookie.com"):
        parts = [p for p in parsed.path.split("/") if p]
        if parsed.path.startswith("/watch"):
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        elif len(parts) > 1 and parts[0] in {"embed", "live", "shorts", "v"}:
            video_id = parts[1]
    return video_id if YOUTUBE_ID_RE.match(video_id or "") else ""


def whatsapp_link(number, message=""):
    from urllib.parse import quote

    digits = "".join(ch for ch in str(number) if ch.isdigit())
    url = f"https://wa.me/{digits}"
    if message:
        url += f"?text={quote(message)}"
    return url
