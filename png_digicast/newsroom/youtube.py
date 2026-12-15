"""
Pull videos from the Digicast YouTube channel into YouTubeVideo rows.

Only the video ID, title, description and date are stored. Thumbnails load from
i.ytimg.com and playback happens on YouTube's servers, so the site stays light.

Two sources:
  * RSS feed (default, no key): the channel's 15 most recent uploads.
  * YouTube Data API v3 (optional, YOUTUBE_API_KEY): the full uploads history.
"""
import json
import logging
import xml.etree.ElementTree as ET
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

from .models import YouTubeVideo

logger = logging.getLogger(__name__)

RSS_URL = "https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
API_URL = "https://www.googleapis.com/youtube/v3/playlistItems"
NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}
SKIP_TITLES = {"Private video", "Deleted video"}
AUTO_SYNC_CACHE_KEY = "digicast_youtube_last_sync"


class YouTubeSyncError(Exception):
    pass


def _fetch(url, timeout=15):
    request = Request(url, headers={"User-Agent": "PNG-Digicast-Media/1.0 (+django)"})
    with urlopen(request, timeout=timeout) as response:  # noqa: S310 — fixed Google hosts only
        return response.read()


def _parse_datetime(value):
    if not value:
        return timezone.now()
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return timezone.now()


def fetch_rss_entries(channel_id):
    try:
        root = ET.fromstring(_fetch(RSS_URL.format(channel_id=channel_id)))
    except Exception as exc:  # noqa: BLE001
        raise YouTubeSyncError(f"Could not read the channel RSS feed: {exc}") from exc

    entries = []
    for entry in root.findall("atom:entry", NS):
        video_id = entry.findtext("yt:videoId", default="", namespaces=NS)
        if not video_id:
            continue
        link = entry.find("atom:link[@rel='alternate']", NS)
        href = link.get("href", "") if link is not None else ""
        entries.append(
            {
                "video_id": video_id,
                "title": entry.findtext("atom:title", default="", namespaces=NS),
                "description": entry.findtext("media:group/media:description", default="", namespaces=NS),
                "published_at": _parse_datetime(entry.findtext("atom:published", default="", namespaces=NS)),
                "is_short": "/shorts/" in href,
            }
        )
    return entries


def fetch_api_entries(channel_id, api_key, max_items=500):
    """Walk the channel's uploads playlist (UU…) with the Data API."""
    playlist_id = "UU" + channel_id[2:] if channel_id.startswith("UC") else channel_id
    entries, page_token = [], ""
    while len(entries) < max_items:
        params = {
            "part": "snippet,contentDetails",
            "playlistId": playlist_id,
            "maxResults": 50,
            "key": api_key,
        }
        if page_token:
            params["pageToken"] = page_token
        try:
            data = json.loads(_fetch(f"{API_URL}?{urlencode(params)}"))
        except Exception as exc:  # noqa: BLE001
            raise YouTubeSyncError(f"YouTube Data API request failed: {exc}") from exc
        for item in data.get("items", []):
            snippet = item.get("snippet", {})
            video_id = snippet.get("resourceId", {}).get("videoId") or item.get("contentDetails", {}).get("videoId")
            title = snippet.get("title", "")
            if not video_id or title in SKIP_TITLES:
                continue
            entries.append(
                {
                    "video_id": video_id,
                    "title": title,
                    "description": snippet.get("description", ""),
                    "published_at": _parse_datetime(
                        item.get("contentDetails", {}).get("videoPublishedAt") or snippet.get("publishedAt")
                    ),
                    "is_short": False,
                }
            )
        page_token = data.get("nextPageToken", "")
        if not page_token:
            break
    return entries


def sync_channel_videos(full_history=False):
    """
    Create new videos and refresh titles of synced ones.
    Editor choices (published, featured, category) are never overwritten.
    Returns (created, updated).
    """
    channel_id = settings.YOUTUBE_CHANNEL_ID
    if not channel_id:
        raise YouTubeSyncError("Set YOUTUBE_CHANNEL_ID (starts with UC) in your .env file first.")

    if full_history:
        if not settings.YOUTUBE_API_KEY:
            raise YouTubeSyncError("Full history needs YOUTUBE_API_KEY. Without it only the latest 15 videos sync.")
        entries = fetch_api_entries(channel_id, settings.YOUTUBE_API_KEY)
    else:
        entries = fetch_rss_entries(channel_id)

    created = updated = 0
    for data in entries:
        video, was_created = YouTubeVideo.objects.get_or_create(
            video_id=data["video_id"],
            defaults={
                "title": data["title"][:200],
                "description": data["description"],
                "published_at": data["published_at"],
                "is_short": data["is_short"],
                "source": YouTubeVideo.Source.CHANNEL_SYNC,
                "youtube_url": f"https://www.youtube.com/watch?v={data['video_id']}",
            },
        )
        if was_created:
            created += 1
        elif video.source == YouTubeVideo.Source.CHANNEL_SYNC and (
            video.title != data["title"][:200] or video.description != data["description"]
        ):
            video.title = data["title"][:200]
            video.description = data["description"]
            video.save(update_fields=["title", "description", "updated_at"])
            updated += 1

    cache.set(AUTO_SYNC_CACHE_KEY, timezone.now().isoformat(), None)
    return created, updated


def maybe_auto_sync():
    """
    Sync at most once every YOUTUBE_AUTO_SYNC_MINUTES, triggered by page views.
    Lets hosts without cron stay current. Never raises.
    """
    minutes = settings.YOUTUBE_AUTO_SYNC_MINUTES
    if not minutes or not settings.YOUTUBE_CHANNEL_ID:
        return
    lock_key = "digicast_youtube_sync_lock"
    if not cache.add(lock_key, "1", timeout=minutes * 60):
        return
    try:
        sync_channel_videos()
    except Exception:  # noqa: BLE001
        logger.warning("Automatic YouTube sync failed", exc_info=True)
