# PNG Digicast Media — Django Portal

News site, live broadcast hub and ICT/Starlink lead capture for **PNG Digicast Media**, Lae, Morobe Province.
The design system comes straight from the original `index.html` broadsheet layout. That CSS now lives in
`static/css/editorial.css`, alongside the new styles for the article, live hub, services, advertise and contact pages.
There are no frontend frameworks and no web fonts. The only JavaScript is a small inline script for the live timeline refresh and the share button.

## Project tree

```
png_digicast/
├── manage.py
├── requirements.txt
├── .env.example
├── build.sh                      # Render / generic build script
├── Procfile                      # gunicorn start command
├── digicast_portal/              # project settings
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── newsroom/                     # the single newsroom app
│   ├── models.py                 # Category, Article, LiveBroadcast, LiveUpdate, AdBanner, ServiceInquiry, NewsTip
│   ├── admin.py                  # mobile-friendly newsroom admin with LiveUpdate inline
│   ├── forms.py                  # ServiceInquiry, LiveCrewBooking, AdvertiseInquiry, NewsTip forms
│   ├── views.py
│   ├── urls.py
│   ├── context_processors.py     # Lae date, live badge, nav, leaderboard ad, contacts
│   ├── sitemaps.py
│   ├── utils.py                  # WebP compression + WhatsApp link helper
│   ├── migrations/0001_initial.py
│   └── management/commands/seed_digicast.py
├── static/
│   ├── css/editorial.css
│   └── img/favicon.svg
├── templates/
│   ├── base.html  404.html  500.html
│   ├── newsroom/ home, category_list, article_detail, live_hub, services, advertise, contact
│   └── partials/ ad_creative, sidebar_ad, form_fields, inquiry_success, article_image, share_buttons
└── media/                        # uploads (WebP), git-ignored
```

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # DJANGO_DEBUG=True for local work
python manage.py migrate
python manage.py seed_digicast     # sample categories, stories, live broadcast, ad slots
python manage.py createsuperuser
python manage.py runserver
```

- Site: http://127.0.0.1:8000/
- Newsroom admin: http://127.0.0.1:8000/newsroom-admin/

To clear the sample content and load it again, run `python manage.py seed_digicast --reset`.

## Pages

| URL | Template | What it does |
|---|---|---|
| `/` | `home.html` | 3-column hero (lead / secondary / briefs + sidebar ad), live hub with latest 3 updates, more stories, ICT services |
| `/category/<slug>/` | `category_list.html` | Paginated archive (10 per page) with sidebar |
| `/news/<slug>/` | `article_detail.html` | 720px serif reading column, 300px sidebar, WhatsApp/Facebook share, related stories, ICT CTA, in-article ad, NewsArticle JSON-LD |
| `/live/` | `live_hub.html` | Theater 16:9 player, full timeline (auto-refreshes every 90 s while live), sponsor callout, crew booking form |
| `/services/` | `services.html` | Service breakdown + quote form (`?service=STARLINK_WIFI` preselects) |
| `/advertise/` | `advertise.html` | Media kit, placement comparison table, advertising inquiry form |
| `/contact/` | `contact.html` | News tip form (anonymous allowed, photo/doc upload) + Lae office details |
| `/sitemap.xml`, `/robots.txt` | — | Google indexing |

All three inquiry forms (services, live crew, advertise) save to **ServiceInquiry** with the correct `service_type` and `source_page`. They email `NEWSROOM_NOTIFY_EMAIL` and, after submission, show a success banner with a pre-filled WhatsApp link to +675 7352 7907.

## Newsroom workflow (from a phone)

- **Breaking news:** Articles → Add. Tick *Is breaking* and *Is featured lead*. Upload any photo; it is converted to WebP (max 1280px) automatically.
- **Change the lead story:** tick *Is featured lead* in the article list, or use the *Make this the homepage lead story* action.
- **Go live:** Live broadcasts → select the broadcast → action *Go LIVE with this broadcast*. Paste a normal YouTube or Facebook link; it is converted to an embed. The red pulsing badge then appears site-wide.
- **Post live updates:** open the broadcast and fill the empty *Live update* form below the existing updates, then Save. Leave the time label blank and it is filled in automatically with Lae time.
- **Leads:** Service inquiries → change *Status* in the list. The *WhatsApp ↗* link opens a pre-written follow-up message.
- **Ads:** Ad banners → upload artwork (converted to WebP) or use text fallback. Set start and end dates. Clicks are counted through `/ad/<id>/click/`.

## Deploying (e.g. Render, Railway or a VPS)

1. Set the environment variables from `.env.example`. Use `DJANGO_DEBUG=False`, a real `DJANGO_SECRET_KEY`, your domain in `DJANGO_ALLOWED_HOSTS`, `https://yourdomain` in `DJANGO_CSRF_TRUSTED_ORIGINS`, and `DATABASE_URL` for PostgreSQL.
2. Build command: `./build.sh` (installs requirements, runs collectstatic and migrate).
3. Start command: `gunicorn digicast_portal.wsgi:application` (also in `Procfile`).
4. Static files are served by WhiteNoise, compressed and cache-busted.
5. **Media uploads need a persistent disk.** Mount one (e.g. at `/var/data/media`), set `DJANGO_MEDIA_ROOT` to it, and keep `DJANGO_SERVE_MEDIA=True`. Alternatively, let nginx serve `/media/`.
6. Submit `https://yourdomain/sitemap.xml` in Google Search Console.

## Notes

- `Article.body` is rendered as HTML (`|safe`). Only give admin access to trusted editorial staff.
- The admin lives at `/newsroom-admin/` rather than `/admin/` to cut down on automated login attempts.
- Time zone is `Pacific/Port_Moresby`; all dates shown are Lae time.
