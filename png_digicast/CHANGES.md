# Update: Animated masthead logo

| File | Change |
|---|---|
| `templates/base.html` | The front-page masthead logo is now the animated SVG (tower, headphones, camera and title), pasted inline. IDs are prefixed with `pngdm-`, and visitors who turn on "reduce motion" see the finished logo without movement |
| `static/css/editorial.css` | `.masthead-anim` sizing (appended at the end) |

---

# Update: Sunset masthead hero with SVG waves

Unzip `png_digicast_masthead_hero_update.zip` over your project. **No migration is needed.**

| File | Change |
|---|---|
| `templates/base.html` | The front-page masthead is now a full-width hero: photo, tint, waves, date, light logo, tagline, buttons and social links |
| `templates/partials/masthead_waves.svg` (new) | Translucent gradient waves and lines, drawn in SVG so they stay sharp at any size |
| `static/img/hero/masthead-640/1024/1600/2400.webp`, `masthead-1600.jpg` (new) | Sunset photo, compressed. Phones download about 8–17 KB |
| `static/img/pngdm-logo-light.svg` (new) | White and orange logo for dark backgrounds |
| `static/css/editorial.css` | Hero styles (appended at the end) |

To change the photo later, replace the files in `static/img/hero/` using the same names and sizes, then redeploy.

---

# Update: New navbar + site search

Unzip `png_digicast_navbar_search_update.zip` over your project. **No migration is needed.**

| File | Change |
|---|---|
| `templates/base.html` | New sticky navbar (brand, dropdowns, LIVE COVERAGE badge, LIVE, search, Sign In / account menu). Utility bar removed. The masthead now shows on the front page only. Phones keep the scrollable category bar |
| `static/css/editorial.css` | Navbar, search panel, search results and About page styles (appended at the end) |
| `static/js/site.js` | Dropdowns (hover, keyboard and tap), search panel ("/" to open, Esc to close) |
| `newsroom/views.py` | `search` and `about` views. `robots.txt` now disallows `/search/` |
| `newsroom/urls.py` | `/search/`, `/about/` |
| `newsroom/context_processors.py` | `nav_section`, `nav_category`, `nav_regions`, `nav_tech_url` for the navbar |
| `newsroom/sitemaps.py` | Adds `/about/` |
| `newsroom/templatetags/__init__.py` (new) | |
| `newsroom/templatetags/search_extras.py` (new) | `highlight` filter |
| `templates/newsroom/search.html` (new) | Results page |
| `templates/newsroom/about.html` (new) | About PNGDM |
| `digicast_portal/settings.py` | "About PNGDM" added to `NAV_LAYOUT` (phone category bar) |
| `README.md` | Features table |

Restart `runserver` after unzipping, because Django only picks up a new `templatetags` folder on restart.

---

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
