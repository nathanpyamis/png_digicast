from django.conf import settings
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

from .models import AdBanner, Article, Category, LiveBroadcast, Region

TECH_BLOG_SLUG = "tech-ict-blog"

SECTION_BY_URL_NAME = {
    "home": "home",
    "regional": "regional",
    "regional_list": "regional",
    "live_hub": "live",
    "videos": "videos",
    "advertise": "advertise",
    "about": "about",
    "services": "about",
    "contact": "about",
    "search": "search",
    "account": "account",
}


def _active_category_slug(request):
    """On an article page, highlight the article's category in the nav."""
    match = getattr(request, "resolver_match", None)
    if not match:
        return ""
    if match.url_name == "category":
        return match.kwargs.get("slug", "")
    if match.url_name == "article_detail":
        return (
            Article.objects.filter(slug=match.kwargs.get("slug"))
            .values_list("category__slug", flat=True)
            .first()
            or ""
        )
    return ""


def nav_section(request, active_slug):
    """Which top-level navbar item is active on this page."""
    match = getattr(request, "resolver_match", None)
    if active_slug:
        return "tech" if active_slug == TECH_BLOG_SLUG else "news"
    if match and match.url_name in SECTION_BY_URL_NAME:
        return SECTION_BY_URL_NAME[match.url_name]
    return ""


def build_nav_items(request, live_now, active_slug=None):
    """Turn settings.NAV_LAYOUT into a list of {label, url, active, live} dicts."""
    layout = getattr(settings, "NAV_LAYOUT", [])
    slugs = [item["slug"] for item in layout if item.get("type") == "category"]
    categories = {c.slug: c for c in Category.objects.filter(slug__in=slugs)}
    if active_slug is None:
        active_slug = _active_category_slug(request)
    path = request.path

    items = []
    for item in layout:
        kind = item.get("type")
        label = item.get("label")
        active = False
        if kind == "home":
            url = reverse("newsroom:home")
            active = path == url
        elif kind == "category":
            category = categories.get(item["slug"])
            if category is None:
                continue
            url = category.get_absolute_url()
            label = label or category.name
            active = active_slug == category.slug
        elif kind == "page":
            try:
                url = reverse(item["name"])
            except NoReverseMatch:
                continue
            active = path.startswith(url)
        elif kind == "url":
            url = item["url"]
            active = path == url.split("#")[0]
        else:
            continue
        items.append(
            {
                "label": label,
                "url": url,
                "active": active,
                "live": bool(item.get("live")) and live_now,
            }
        )
    return items


def site_context(request):
    """Values every page needs: Lae date, live status, nav, leaderboard ad, contacts."""
    if request.path.startswith("/newsroom-admin/"):
        return {}

    live_broadcast = LiveBroadcast.objects.filter(is_live_now=True).order_by("-updated_at").first()
    leaderboard_ad = AdBanner.objects.running(AdBanner.Placement.LEADERBOARD).order_by("?").first()
    active_slug = _active_category_slug(request)
    nav_categories = list(Category.objects.filter(show_in_nav=True).order_by("display_order", "name"))
    tech = next((c for c in nav_categories if c.slug == TECH_BLOG_SLUG), None)

    return {
        "lae_today": timezone.localdate(),
        "site_live_broadcast": live_broadcast,
        "site_is_live": live_broadcast is not None,
        "nav_items": build_nav_items(request, live_broadcast is not None, active_slug),
        "nav_categories": nav_categories,
        "nav_category": active_slug,
        "nav_section": nav_section(request, active_slug),
        "nav_regions": [(value.lower(), label) for value, label in Region.choices],
        "nav_tech_url": tech.get_absolute_url() if tech else "",
        "leaderboard_ad": leaderboard_ad,
        "SITE_NAME": settings.SITE_NAME,
        "SITE_PHONE_DISPLAY": settings.SITE_PHONE_DISPLAY,
        "SITE_PHONE_TEL": settings.SITE_PHONE_TEL,
        "SITE_WHATSAPP_NUMBER": settings.SITE_WHATSAPP_NUMBER,
        "SITE_EMAIL": settings.SITE_EMAIL,
        "SITE_FACEBOOK_URL": settings.SITE_FACEBOOK_URL,
        "SITE_YOUTUBE_URL": settings.SITE_YOUTUBE_URL,
        "ALLOW_PUBLIC_SIGNUP": settings.ALLOW_PUBLIC_SIGNUP,
    }
