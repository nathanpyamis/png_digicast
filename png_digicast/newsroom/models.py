import re
from urllib.parse import quote, urlparse

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from .utils import convert_field_to_webp, is_image_name, youtube_video_id


def unique_slugify(instance, value, slug_field="slug", max_length=220):
    """Create a slug from ``value`` that is unique for the instance's model."""
    base = slugify(value)[:max_length].strip("-") or "item"
    slug = base
    model = instance.__class__
    counter = 2
    while model.objects.filter(**{slug_field: slug}).exclude(pk=instance.pk).exists():
        suffix = f"-{counter}"
        slug = f"{base[: max_length - len(suffix)]}{suffix}"
        counter += 1
    return slug


# ---------------------------------------------------------------------------
# Category
# ---------------------------------------------------------------------------
class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    description = models.CharField(
        max_length=240, blank=True, help_text="Short line shown at the top of the category archive."
    )
    display_order = models.PositiveSmallIntegerField(default=10, help_text="Lower numbers appear first.")
    show_in_nav = models.BooleanField(default=True)

    class Meta:
        ordering = ["display_order", "name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.name, max_length=100)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("newsroom:category", kwargs={"slug": self.slug})


# ---------------------------------------------------------------------------
# PNG regions & provinces
# ---------------------------------------------------------------------------
class Region(models.TextChoices):
    MOMASE = "MOMASE", "Momase Region"
    HIGHLANDS = "HIGHLANDS", "Highlands Region"
    SOUTHERN = "SOUTHERN", "Southern Region"
    ISLANDS = "ISLANDS", "New Guinea Islands Region"


class Province(models.TextChoices):
    # Momase
    MOROBE = "MOROBE", "Morobe"
    MADANG = "MADANG", "Madang"
    EAST_SEPIK = "EAST_SEPIK", "East Sepik"
    SANDAUN = "SANDAUN", "Sandaun (West Sepik)"
    # Highlands
    EASTERN_HIGHLANDS = "EASTERN_HIGHLANDS", "Eastern Highlands"
    SIMBU = "SIMBU", "Simbu (Chimbu)"
    JIWAKA = "JIWAKA", "Jiwaka"
    WESTERN_HIGHLANDS = "WESTERN_HIGHLANDS", "Western Highlands"
    ENGA = "ENGA", "Enga"
    SOUTHERN_HIGHLANDS = "SOUTHERN_HIGHLANDS", "Southern Highlands"
    HELA = "HELA", "Hela"
    # Southern
    NCD = "NCD", "National Capital District"
    CENTRAL = "CENTRAL", "Central"
    GULF = "GULF", "Gulf"
    WESTERN = "WESTERN", "Western (Fly)"
    MILNE_BAY = "MILNE_BAY", "Milne Bay"
    ORO = "ORO", "Oro (Northern)"
    # New Guinea Islands
    MANUS = "MANUS", "Manus"
    NEW_IRELAND = "NEW_IRELAND", "New Ireland"
    EAST_NEW_BRITAIN = "EAST_NEW_BRITAIN", "East New Britain"
    WEST_NEW_BRITAIN = "WEST_NEW_BRITAIN", "West New Britain"
    BOUGAINVILLE = "BOUGAINVILLE", "Bougainville (AROB)"


PROVINCE_REGION = {
    **dict.fromkeys(["MOROBE", "MADANG", "EAST_SEPIK", "SANDAUN"], Region.MOMASE),
    **dict.fromkeys(
        ["EASTERN_HIGHLANDS", "SIMBU", "JIWAKA", "WESTERN_HIGHLANDS", "ENGA", "SOUTHERN_HIGHLANDS", "HELA"],
        Region.HIGHLANDS,
    ),
    **dict.fromkeys(["NCD", "CENTRAL", "GULF", "WESTERN", "MILNE_BAY", "ORO"], Region.SOUTHERN),
    **dict.fromkeys(
        ["MANUS", "NEW_IRELAND", "EAST_NEW_BRITAIN", "WEST_NEW_BRITAIN", "BOUGAINVILLE"], Region.ISLANDS
    ),
}


def provinces_in(region):
    return [(value, label) for value, label in Province.choices if PROVINCE_REGION[value] == region]


# ---------------------------------------------------------------------------
# Article
# ---------------------------------------------------------------------------
class ArticleQuerySet(models.QuerySet):
    def published(self):
        return self.filter(is_published=True, published_at__lte=timezone.now())


class Article(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    kicker = models.CharField(
        max_length=60, blank=True, help_text="Small label above the headline, e.g. “Breaking • Lae City”."
    )
    summary = models.TextField(max_length=400, help_text="Excerpt shown on the homepage and in archives.")
    body = models.TextField(
        help_text="Article body as HTML (paragraphs, <h2>, <blockquote>, lists). Staff-only field."
    )
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="articles")
    author_name = models.CharField(max_length=120, default="Digicast News Desk")
    province = models.CharField(
        max_length=24, choices=Province.choices, blank=True, db_index=True,
        help_text="Where the story happened. Sets the region automatically.",
    )
    region = models.CharField(
        max_length=12, choices=Region.choices, blank=True, db_index=True,
        help_text="Filled in from the province. Set it directly only for region-wide stories.",
    )

    featured_image = models.ImageField(
        upload_to="articles/%Y/%m/",
        blank=True,
        width_field="image_width",
        height_field="image_height",
        help_text="Any JPG/PNG is converted to compressed WebP automatically.",
    )
    image_width = models.PositiveIntegerField(null=True, blank=True, editable=False)
    image_height = models.PositiveIntegerField(null=True, blank=True, editable=False)
    image_caption = models.CharField(max_length=240, blank=True)

    is_breaking = models.BooleanField(default=False)
    is_featured_lead = models.BooleanField(
        default=False, help_text="Shows in the large lead column on the homepage (newest wins)."
    )
    is_sponsored = models.BooleanField(default=False)
    sponsor_name = models.CharField(max_length=120, blank=True)

    read_time_minutes = models.PositiveSmallIntegerField(
        default=0,
        blank=True,
        help_text="Leave at 0 to calculate automatically from the body length.",
    )
    published_at = models.DateTimeField(default=timezone.now, db_index=True)
    is_published = models.BooleanField(default=True, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ArticleQuerySet.as_manager()

    class Meta:
        ordering = ["-published_at"]
        indexes = [models.Index(fields=["is_published", "-published_at"], name="article_published_idx")]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.title)
        if not self.read_time_minutes:
            words = len(re.sub(r"<[^>]+>", " ", self.body or "").split())
            self.read_time_minutes = max(1, round(words / 200))
        if self.province:
            self.region = PROVINCE_REGION[self.province]
        if self.is_sponsored and not self.sponsor_name:
            self.sponsor_name = "Digicast Partner"
        convert_field_to_webp(self, "featured_image", settings.WEBP_MAX_WIDTH_ARTICLE)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("newsroom:article_detail", kwargs={"slug": self.slug})

    @property
    def display_kicker(self):
        if self.kicker:
            return self.kicker
        if self.is_sponsored:
            return "Sponsored Feature"
        if self.is_breaking:
            return f"Breaking • {self.category.name}"
        return self.category.name


# ---------------------------------------------------------------------------
# Live broadcasting
# ---------------------------------------------------------------------------
class LiveBroadcast(models.Model):
    title = models.CharField(max_length=200)
    youtube_or_facebook_embed_url = models.URLField(
        max_length=500,
        blank=True,
        help_text="Paste a normal YouTube/Facebook video or live link — it is converted to an embed automatically.",
    )
    use_channel_live = models.BooleanField(
        "Use our YouTube channel's live stream",
        default=False,
        help_text=(
            "Leave the link empty and tick this to show whatever is live on the Digicast YouTube channel "
            "(needs YOUTUBE_CHANNEL_ID in settings)."
        ),
    )
    is_live_now = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Turns on the red pulsing LIVE COVERAGE badge across the whole site.",
    )
    sponsor_name = models.CharField(max_length=120, blank=True)
    sponsor_link = models.URLField(blank=True)
    scheduled_time = models.DateTimeField(null=True, blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_live_now", "-scheduled_time", "-created_at"]

    def __str__(self):
        return f"{'● LIVE — ' if self.is_live_now else ''}{self.title}"

    def get_absolute_url(self):
        return reverse("newsroom:live_hub")

    @property
    def embed_src(self):
        """Return an iframe-safe embed URL for YouTube, Facebook or the channel's live stream."""
        url = (self.youtube_or_facebook_embed_url or "").strip()
        if not url:
            channel_id = getattr(settings, "YOUTUBE_CHANNEL_ID", "")
            if self.use_channel_live and channel_id:
                return (
                    f"https://www.youtube.com/embed/live_stream?channel={quote(channel_id)}"
                    "&rel=0&modestbranding=1&playsinline=1"
                )
            return ""

        video_id = youtube_video_id(url)
        if video_id:
            return f"https://www.youtube-nocookie.com/embed/{video_id}?rel=0&modestbranding=1&playsinline=1"

        parsed = urlparse(url)
        host = parsed.netloc.lower().split(":")[0]
        for prefix in ("www.", "m.", "web."):
            host = host.removeprefix(prefix)
        if host.endswith("facebook.com") or host == "fb.watch":
            if parsed.path.startswith("/plugins/video.php"):
                return url
            return (
                "https://www.facebook.com/plugins/video.php?href="
                f"{quote(url, safe='')}&show_text=false&width=1280"
            )
        return ""

    @property
    def is_facebook(self):
        return "facebook.com/plugins" in self.embed_src


class LiveUpdate(models.Model):
    broadcast = models.ForeignKey(LiveBroadcast, on_delete=models.CASCADE, related_name="updates")
    timestamp_label = models.CharField(
        max_length=60, blank=True, help_text="e.g. “10:45 AM • Field Uplink”. Leave blank to use the posting time."
    )
    headline = models.CharField(max_length=160)
    content = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.headline

    def save(self, *args, **kwargs):
        if not self.timestamp_label:
            local = timezone.localtime(self.created_at or timezone.now())
            self.timestamp_label = local.strftime("%I:%M %p").lstrip("0") + " • Live Desk"
        super().save(*args, **kwargs)


# ---------------------------------------------------------------------------
# Advertising
# ---------------------------------------------------------------------------
class AdBannerQuerySet(models.QuerySet):
    def running(self, placement=None):
        today = timezone.localdate()
        qs = self.filter(is_active=True, start_date__lte=today).filter(
            Q(end_date__isnull=True) | Q(end_date__gte=today)
        )
        if placement:
            qs = qs.filter(placement=placement)
        return qs


class AdBanner(models.Model):
    class Placement(models.TextChoices):
        LEADERBOARD = "LEADERBOARD_728x90", "Leaderboard (728 × 90)"
        SIDEBAR = "SIDEBAR_300x250", "Sidebar (300 × 250)"
        IN_ARTICLE = "IN_ARTICLE", "In-article"

    client_name = models.CharField(max_length=120)
    placement = models.CharField(max_length=24, choices=Placement.choices, db_index=True)
    banner_image = models.ImageField(
        upload_to="banners/%Y/%m/", blank=True, help_text="Converted to compressed WebP automatically."
    )
    fallback_headline = models.CharField(
        max_length=120, blank=True, help_text="Shown as a text ad when no banner image is uploaded."
    )
    fallback_subtext = models.CharField(max_length=240, blank=True)
    target_url = models.URLField(blank=True)
    start_date = models.DateField(default=timezone.localdate)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    clicks_count = models.PositiveIntegerField(default=0, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = AdBannerQuerySet.as_manager()

    class Meta:
        ordering = ["placement", "-start_date"]

    def __str__(self):
        return f"{self.client_name} — {self.get_placement_display()}"

    def save(self, *args, **kwargs):
        convert_field_to_webp(self, "banner_image", settings.WEBP_MAX_WIDTH_BANNER)
        super().save(*args, **kwargs)

    @property
    def click_url(self):
        if not self.target_url:
            return ""
        return reverse("newsroom:ad_click", kwargs={"pk": self.pk})


# ---------------------------------------------------------------------------
# Leads & tips
# ---------------------------------------------------------------------------
class ServiceInquiry(models.Model):
    class Location(models.TextChoices):
        LAE_CITY = "LAE_CITY", "Lae City"
        MARKHAM = "MARKHAM", "Markham"
        HUON_GULF = "HUON_GULF", "Huon Gulf"
        BULOLO = "BULOLO", "Bulolo"
        NAWAE = "NAWAE", "Nawae"
        FINSCHHAFEN = "FINSCHHAFEN", "Finschhafen"
        KABWUM = "KABWUM", "Kabwum"
        MENYAMYA = "MENYAMYA", "Menyamya"
        TEWAI_SIASSI = "TEWAI_SIASSI", "Tewai-Siassi"
        OTHER_MOROBE = "OTHER_MOROBE", "Other Morobe"
        OUTSIDE_MOROBE = "OUTSIDE_MOROBE", "Outside Morobe"

    class ServiceType(models.TextChoices):
        STARLINK_WIFI = "STARLINK_WIFI", "Starlink & Enterprise Wi-Fi"
        SOLAR_BACKUP = "SOLAR_BACKUP", "Solar Power & Lithium Backup"
        CCTV_NETWORK = "CCTV_NETWORK", "CCTV & Networking"
        LIVE_EVENT_COVERAGE = "LIVE_EVENT_COVERAGE", "Live Event Coverage"
        WEB_DEV = "WEB_DEV", "Web Development"
        ADVERTISING = "ADVERTISING", "Advertising & Sponsorship"

    class Status(models.TextChoices):
        NEW = "NEW", "New"
        CONTACTED = "CONTACTED", "Contacted"
        QUOTED = "QUOTED", "Quoted"
        CLOSED = "CLOSED", "Closed"

    full_name = models.CharField(max_length=120)
    organization_or_school = models.CharField("Organisation / school", max_length=160, blank=True)
    location = models.CharField(max_length=20, choices=Location.choices, default=Location.LAE_CITY)
    service_type = models.CharField(max_length=24, choices=ServiceType.choices, db_index=True)
    phone_or_whatsapp = models.CharField("Phone / WhatsApp", max_length=40)
    email = models.EmailField(blank=True)
    project_details = models.TextField()
    source_page = models.CharField(max_length=40, blank=True, editable=False)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NEW, db_index=True)
    internal_notes = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-submitted_at"]
        verbose_name = "service inquiry"
        verbose_name_plural = "service inquiries"

    def __str__(self):
        return f"{self.full_name} — {self.get_service_type_display()}"


def tip_upload_path(instance, filename):
    return f"tips/{timezone.now():%Y/%m}/{filename}"


class NewsTip(models.Model):
    sender_name = models.CharField(max_length=120, blank=True, help_text="Blank for anonymous tips.")
    contact_info = models.CharField(max_length=160, blank=True)
    location = models.CharField(max_length=120, blank=True)
    headline = models.CharField(max_length=200)
    details = models.TextField()
    attachment = models.FileField(upload_to=tip_upload_path, blank=True)
    is_reviewed = models.BooleanField(default=False, db_index=True)
    submitted_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return self.headline

    def save(self, *args, **kwargs):
        if self.attachment and is_image_name(self.attachment.name):
            convert_field_to_webp(self, "attachment", settings.WEBP_MAX_WIDTH_ARTICLE)
        super().save(*args, **kwargs)

    @property
    def is_anonymous(self):
        return not self.sender_name


# ---------------------------------------------------------------------------
# YouTube videos (thumbnails & playback served by YouTube, not this server)
# ---------------------------------------------------------------------------
class YouTubeVideoQuerySet(models.QuerySet):
    def published(self):
        return self.filter(is_published=True)


class YouTubeVideo(models.Model):
    class Source(models.TextChoices):
        CHANNEL_SYNC = "CHANNEL_SYNC", "Synced from channel"
        MANUAL = "MANUAL", "Added by hand"

    youtube_url = models.URLField(
        "YouTube link",
        max_length=300,
        blank=True,
        help_text="Paste any YouTube link (watch, youtu.be, shorts or live) to add a video by hand.",
    )
    video_id = models.CharField(max_length=11, unique=True, blank=True)
    title = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="videos"
    )
    published_at = models.DateTimeField(default=timezone.now, db_index=True)
    is_published = models.BooleanField(default=True, db_index=True)
    is_featured = models.BooleanField(default=False, help_text="Pin to the top of the Videos page.")
    is_short = models.BooleanField(default=False)
    source = models.CharField(max_length=14, choices=Source.choices, default=Source.MANUAL, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = YouTubeVideoQuerySet.as_manager()

    class Meta:
        ordering = ["-is_featured", "-published_at"]
        verbose_name = "YouTube video"

    def __str__(self):
        return self.title or self.video_id

    def clean(self):
        from django.core.exceptions import ValidationError

        if not self.video_id:
            self.video_id = youtube_video_id(self.youtube_url)
        if not self.video_id:
            raise ValidationError({"youtube_url": "Paste a valid YouTube video link."})

    def save(self, *args, **kwargs):
        if not self.video_id:
            self.video_id = youtube_video_id(self.youtube_url)
        if self.video_id and not self.youtube_url:
            self.youtube_url = self.watch_url
        if "/shorts/" in (self.youtube_url or ""):
            self.is_short = True
        if not self.title:
            self.title = "PNG Digicast Media video"
        super().save(*args, **kwargs)

    @property
    def watch_url(self):
        return f"https://www.youtube.com/watch?v={self.video_id}"

    @property
    def thumbnail_url(self):
        """320 × 180 thumbnail (~10–15 KB) from YouTube's image servers."""
        return f"https://i.ytimg.com/vi/{self.video_id}/mqdefault.jpg"

    @property
    def thumbnail_large_url(self):
        """480 × 360 thumbnail; cropped to 16:9 with CSS object-fit."""
        return f"https://i.ytimg.com/vi/{self.video_id}/hqdefault.jpg"

    @property
    def embed_url(self):
        return f"https://www.youtube-nocookie.com/embed/{self.video_id}?autoplay=1&rel=0&modestbranding=1&playsinline=1"
