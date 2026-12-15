# Update: Live & YouTube, Videos page, Regions, scrollable category bar

This update assumes you already added the login changes. Unzip `png_digicast_update.zip` over your project folder; it contains only the files listed below. If you hand-edited any of the **changed** files, compare them before overwriting.

## After unzipping

```bash
python manage.py migrate            # adds article province/region, channel live option, YouTube videos
python manage.py seed_digicast      # optional: new categories, renames old ones, adds stories from across PNG
```

Add to your `.env`:

```
YOUTUBE_CHANNEL_ID=UCxxxxxxxxxxxxxxxxxxxxxx
YOUTUBE_API_KEY=
YOUTUBE_AUTO_SYNC_MINUTES=30
```

Then: Newsroom admin → YouTube videos → **Sync latest from channel**.

## New files

| File | Purpose |
|---|---|
| `newsroom/migrations/0002_regions_channel_live_youtube_videos.py` | Database changes |
| `newsroom/youtube.py` | Channel sync (RSS, or full history with an API key) |
| `newsroom/management/commands/sync_youtube.py` | `python manage.py sync_youtube [--all]` |
| `static/js/site.js` | Category bar chevrons + tap-to-play videos |
| `templates/newsroom/videos.html` | `/videos/` |
| `templates/newsroom/regional_index.html` | `/regional/` |
| `templates/newsroom/regional_list.html` | `/regional/<region>/?province=…` |
| `templates/partials/video_card.html` | Thumbnail card used on home and videos pages |
| `templates/admin/newsroom/youtubevideo/change_list.html` | Sync buttons in the admin |

## Changed files

| File | What changed |
|---|---|
| `digicast_portal/settings.py` | `YOUTUBE_*` settings and `NAV_LAYOUT` (order of the category bar) appended |
| `.env.example` | YouTube and sign-up variables |
| `newsroom/models.py` | `Region`/`Province` choices, `Article.province` + `region`, `LiveBroadcast.use_channel_live`, new `YouTubeVideo` |
| `newsroom/utils.py` | Shared `youtube_video_id()` link parser |
| `newsroom/views.py` | `regional_index`, `regional_list`, `videos`; home gets Latest Videos + Around PNG |
| `newsroom/urls.py` | `/videos/`, `/regional/`, `/regional/<region>/` |
| `newsroom/admin.py` | Location fields and filters, channel live checkbox, YouTube video admin with sync |
| `newsroom/context_processors.py` | Builds `nav_items` from `NAV_LAYOUT` with the active item |
| `newsroom/sitemaps.py` | Videos and Regions pages |
| `newsroom/management/commands/seed_digicast.py` | New categories, renames `lae-business` → `business` and `community-events` → `sports-culture`, provinces, PNG-wide stories |
| `static/css/editorial.css` | Scrollable bar, chevrons, red active underline, chips, video cards, region layout |
| `templates/base.html` | New nav markup, `site.js`, footer links |
| `templates/newsroom/home.html` | Latest Videos and Around PNG sections |
| `templates/newsroom/article_detail.html` | Province dateline linking to its region page |
| `templates/newsroom/live_hub.html` | Note for Facebook streams on phones |

## Changing the category bar

Edit `NAV_LAYOUT` at the bottom of `settings.py`. Item types: `home`, `category` (by slug), `page` (by URL name), `url` (any link, e.g. `{"type": "url", "label": "Starlink & ICT", "url": "/services/#starlink"}` if you'd rather it open the services page).
