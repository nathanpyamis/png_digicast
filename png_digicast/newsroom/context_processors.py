from django.conf import settings
from django.utils import timezone

from .models import AdBanner, Category, LiveBroadcast


def site_context(request):
    """Values every page needs: Lae date, live status, nav, leaderboard ad, contacts."""
    if request.path.startswith("/newsroom-admin/"):
        return {}

    live_broadcast = LiveBroadcast.objects.filter(is_live_now=True).order_by("-updated_at").first()
    leaderboard_ad = AdBanner.objects.running(AdBanner.Placement.LEADERBOARD).order_by("?").first()

    return {
        "lae_today": timezone.localdate(),
        "site_live_broadcast": live_broadcast,
        "site_is_live": live_broadcast is not None,
        "nav_categories": Category.objects.filter(show_in_nav=True).order_by("display_order", "name"),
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
