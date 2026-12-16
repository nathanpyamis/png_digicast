# PNG Digicast Media (PNGDM)

News, live broadcasting and ICT/Starlink lead capture for **PNG Digicast Media**, Lae, Morobe Province, Papua New Guinea.

Built with Django 5, plain CSS and a few lines of vanilla JavaScript. There are no frontend frameworks or web fonts, so pages load fast on Digicel and Vodafone mobile data. Uploaded photos are converted to compressed WebP automatically. YouTube thumbnails and video are served by YouTube, not by this server.

**Production:** Render (web service, Render Postgres, and a persistent disk for uploads), deployed from this GitHub repository.

---

## Contents

1. [Features](#features)
2. [Project layout](#project-layout)
3. [Run locally](#run-locally)
4. [Deploy to Render (production)](#deploy-to-render-production)
5. [Environment variables](#environment-variables)
6. [After the first deploy](#after-the-first-deploy)
7. [Day-to-day operations](#day-to-day-operations)
8. [Free-plan test deploy (not for production)](#free-plan-test-deploy-not-for-production)
9. [Troubleshooting](#troubleshooting)
10. [Security checklist](#security-checklist)

---

## Features

| Area | What it does |
|---|---|
| Newsroom | Articles with categories, provinces and regions, breaking/lead/sponsored flags, and auto-WebP photos |
| Regions | `/regional/` covers all 4 PNG regions and 22 provinces, with filters by province |
| Live coverage | `/live/` has a YouTube or Facebook player, a live desk timeline and a crew booking form. A site-wide red **LIVE** badge shows while a broadcast is live |
| Videos | `/videos/` lists the YouTube channel library (synced automatically), with tap-to-play |
| Search | `/search/` covers stories (headline, text, province, category, author) and videos, with best-match or newest sorting and highlighted matches. Open it from the navbar icon or press `/` |
| Navbar | A sticky header with dropdowns for Top News, Region and About PNGDM, and a live badge that pulses only while a broadcast is live. Phones get a scrollable category bar |
| Leads | ICT/Starlink, solar, CCTV, livestream and advertising inquiries, with email alerts and a WhatsApp follow-up button |
| News tips | Anonymous tips with photo or document upload |
| Ads | Leaderboard, sidebar and in-article slots with date ranges and click counts |
| Accounts | Log in, sign up and "My account" (shows that user's quote requests) |
| SEO | `sitemap.xml`, `robots.txt`, Open Graph previews, NewsArticle structured data |
| Admin | Mobile-friendly newsroom admin at **`/newsroom-admin/`** |

## Project layout

```
.
├── build.sh                 # Render build: install → collectstatic → migrate (→ admin user)
├── render.yaml              # Render Blueprint (database + web service + disk)
├── .python-version          # Python 3.12
├── requirements.txt
├── .env.example             # every setting, with comments
├── manage.py
├── digicast_portal/         # settings, urls, wsgi
├── newsroom/                # models, views, admin, forms, YouTube sync, seed command
├── static/                  # css/editorial.css, js/site.js, img/ (logo, icons)
└── templates/               # base.html, newsroom/*, registration/*, partials/*
```

## Run locally

```bash
git clone https://github.com/<your-account>/<your-repo>.git
cd <your-repo>
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                 # keep DJANGO_DEBUG=True locally
python manage.py migrate
python manage.py seed_digicast       # sample stories, categories, live broadcast, ad slots
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000. The admin is at http://127.0.0.1:8000/newsroom-admin/.

Locally the site uses SQLite (`db.sqlite3`) and prints emails to the terminal. `.env`, `db.sqlite3` and `media/` are git-ignored, so they never reach GitHub.

---

## Deploy to Render (production)

### Recommended setup

| Resource | Plan | Why |
|---|---|---|
| Web service `pngdm-web` | **Starter** (paid) | Never sleeps, can attach a disk, can send email |
| Postgres `pngdm-db` | **basic-256mb** (paid) | No 30-day expiry, and it has backups. Upgrade storage as the archive grows |
| Persistent disk | **1 GB** at `/var/data` | Uploaded photos, banners and tip attachments survive deploys |
| Region | **Singapore** | The closest Render region to PNG. Web and database **must** be in the same region |

Check current prices at <https://render.com/pricing>.

> **Why not the free plan for production?**
> - Free web services sleep after 15 minutes idle and take about a minute to wake up. While asleep, Google receives a "disallow all" `robots.txt`.
> - Free services have no persistent disk, so uploaded photos are lost on every redeploy or restart.
> - Free services can't send email, because outbound SMTP ports 465 and 587 are blocked.
> - There is no shell, so you can't run `manage.py` commands.
> - A free database expires after 30 days. It is deleted, with its data, after a 14-day grace period.
>
> See [Free-plan test deploy](#free-plan-test-deploy-not-for-production) if you just want to try it.

### Option A: Blueprint (recommended, about 10 minutes)

`render.yaml` in this repository describes the whole stack.

1. Push this repository to GitHub, including `render.yaml`, `build.sh` and `.python-version`. Make sure `build.sh` is executable:
   ```bash
   git update-index --chmod=+x build.sh
   git commit -m "Make build.sh executable" && git push
   ```
2. In the Render Dashboard, click **New → Blueprint**, connect GitHub and choose this repository.
3. Render lists the resources it will create: `pngdm-db`, `pngdm-web` and the disk. It then asks for the values marked `sync: false`:

   | Prompt | Example value |
   |---|---|
   | `DJANGO_ALLOWED_HOSTS` | `pngdigicastmedia.com,www.pngdigicastmedia.com`. Leave it empty if you don't have a domain yet; the `onrender.com` address is allowed automatically |
   | `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://pngdigicastmedia.com,https://www.pngdigicastmedia.com` |
   | `YOUTUBE_CHANNEL_ID` | `UC…`, taken from youtube.com/account_advanced |
   | `YOUTUBE_API_KEY` | Leave empty. It is only needed to import the full video history |
   | `EMAIL_HOST_PASSWORD` | A Gmail **App Password** (Google Account → Security → 2-Step Verification → App passwords) |
   | `DJANGO_SUPERUSER_USERNAME` / `_EMAIL` / `_PASSWORD` | The first admin account |

4. Click **Apply**. Render creates the database, then builds and starts the web service. Watch the **Logs** tab. A good deploy ends with gunicorn reporting `Listening at: http://0.0.0.0:10000`.
5. Open `https://pngdm-web.onrender.com` and log in at `/newsroom-admin/`.

`DJANGO_SECRET_KEY` is generated by Render. `DATABASE_URL` is linked to the database automatically, so never paste either into the code.

### Option B: Manual setup in the dashboard

1. **New → Postgres**: name `pngdm-db`, region **Singapore**, plan **Basic 256 MB**. When it's ready, copy the **Internal Database URL**.
2. **New → Web Service**: connect this repository and fill in:

   | Setting | Value |
   |---|---|
   | Language | Python 3 |
   | Branch | `main` |
   | Region | Singapore (same as the database) |
   | Build Command | `./build.sh` |
   | Start Command | `gunicorn digicast_portal.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 60 --log-file -` |
   | Instance type | Starter |

3. **Advanced → Add Disk**: name `pngdm-media`, mount path `/var/data`, size 1 GB.
4. **Environment**: add the variables from the table below. Set `DATABASE_URL` to the Internal Database URL, and generate `DJANGO_SECRET_KEY` with:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(50))"
   ```
5. Click **Create Web Service**.

### What happens on each deploy

`build.sh` runs on every push to `main`. It:

1. Runs `pip install -r requirements.txt`.
2. Runs `collectstatic`. WhiteNoise then serves compressed, cache-busted CSS, JS and images.
3. Runs `migrate`, applying any new database migrations automatically.
4. Creates the admin user **only if** the `DJANGO_SUPERUSER_*` variables are set. It skips this if the user already exists.
5. Runs `seed_digicast` **only if** `SEED_SAMPLE_CONTENT=True`.

---

## Environment variables

Set these in Render under **Service → Environment**. Everything is documented in `.env.example`.

| Variable | Production value | Notes |
|---|---|---|
| `PYTHON_VERSION` | `3.12` | Also pinned by `.python-version` |
| `DJANGO_DEBUG` | `False` | **Never** set this to `True` in production |
| `DJANGO_SECRET_KEY` | *(generated)* | Long and random. Changing it logs everyone out |
| `DATABASE_URL` | *(from pngdm-db)* | Use the **Internal** URL |
| `DJANGO_ALLOWED_HOSTS` | `pngdigicastmedia.com,www.pngdigicastmedia.com` | The `*.onrender.com` host is added automatically |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://pngdigicastmedia.com,https://www.pngdigicastmedia.com` | Needed for forms and admin login on your domain |
| `DJANGO_MEDIA_ROOT` | `/var/data/media` | Must be inside the disk's mount path |
| `DJANGO_SERVE_MEDIA` | `True` | Django serves `/media/` from the disk |
| `DJANGO_SECURE_SSL_REDIRECT` | `True` | Forces HTTPS |
| `DJANGO_HSTS_SECONDS` | `0` at first, then `31536000` | Raise it only after HTTPS works on your domain |
| `EMAIL_BACKEND` | `django.core.mail.backends.smtp.EmailBackend` | |
| `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_USE_TLS` | `smtp.gmail.com` / `587` / `True` | |
| `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | Gmail address / App Password | |
| `NEWSROOM_NOTIFY_EMAIL` | `pngdigicastmedia@gmail.com` | Receives quote requests and news tips |
| `YOUTUBE_CHANNEL_ID` | `UC…` | Used for channel live streams and the video library |
| `YOUTUBE_API_KEY` | *(optional)* | Only for `sync_youtube --all` |
| `YOUTUBE_AUTO_SYNC_MINUTES` | `30` | Set to `0` if you use a cron job instead |
| `ALLOW_PUBLIC_SIGNUP` | `True` / `False` | Use `False` for staff-only accounts |
| `SITE_PHONE_DISPLAY`, `SITE_WHATSAPP_NUMBER`, `SITE_EMAIL`, `SITE_FACEBOOK_URL`, `SITE_YOUTUBE_URL` | *(as needed)* | Contact details shown across the site |
| `DJANGO_SUPERUSER_USERNAME` / `_EMAIL` / `_PASSWORD` | *(first deploy only)* | **Delete them after** the admin account exists |
| `SEED_SAMPLE_CONTENT` | *(unset)* | Set to `True` for one deploy to load demo content, then delete it |

Changing an environment variable triggers a redeploy.

---

## After the first deploy

1. **Remove the bootstrap variables.** Delete `DJANGO_SUPERUSER_PASSWORD`, `DJANGO_SUPERUSER_USERNAME` and `DJANGO_SUPERUSER_EMAIL` from the Environment tab, and `SEED_SAMPLE_CONTENT` if you used it.
2. **Add editor accounts** in `/newsroom-admin/` → Users. Tick **Staff status**, and give each editor only the permissions they need.
3. **Connect your domain.** Go to Service → Settings → Custom Domains → add `pngdigicastmedia.com` and `www.pngdigicastmedia.com`. Create the DNS records Render shows at your domain registrar. Render issues the HTTPS certificate automatically. Then add the domain to `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS`.
4. **Sync YouTube.** In the admin, open YouTube videos and click **Sync latest from channel**.
5. **Tell Google.** In Google Search Console, add the domain and submit `https://pngdigicastmedia.com/sitemap.xml`.
6. **Test email.** Send a quote request from `/services/` and check that it arrives at `NEWSROOM_NOTIFY_EMAIL`.
7. Once HTTPS works on your domain, set `DJANGO_HSTS_SECONDS=31536000`.

---

## Day-to-day operations

### Deploying changes

```bash
git add .
git commit -m "Describe the change"
git push origin main          # Render rebuilds and redeploys automatically
```

New migrations run automatically during the build. Always run `python manage.py makemigrations` locally and commit the migration files. To undo a bad release, use **Rollback** on the Deploys page.

> A service with a persistent disk can't do zero-downtime deploys. The site is briefly unavailable, usually for a few seconds, while the new version starts. Deploy outside the busiest news hours.

### Running management commands

On a paid instance, use **Service → Shell**:

```bash
python manage.py createsuperuser
python manage.py seed_digicast
python manage.py sync_youtube --all      # full YouTube history (needs YOUTUBE_API_KEY)
python manage.py changepassword <username>
```

### YouTube sync

- **Default:** while `YOUTUBE_AUTO_SYNC_MINUTES=30`, visits to the homepage or `/videos/` re-sync the latest 15 uploads at most every 30 minutes. No extra service is needed.
- **Manual:** use the admin buttons (**Sync latest from channel** and **Import full history**).
- **Scheduled:** uncomment the `pngdm-youtube-sync` cron job in `render.yaml` and set `YOUTUBE_AUTO_SYNC_MINUTES=0`. Cron jobs are a separate paid Render service.

### Uploaded media

Photos, banners and tip attachments are stored on the disk at `/var/data/media` and served at `/media/…`. Uploads are already compressed to WebP, so 1 GB holds a lot. You can enlarge the disk under Service → Disks, but you can't shrink it.

### Backups

- **Database:** paid Render Postgres plans include automatic backups and point-in-time recovery. See the database's **Recovery** tab. For an extra off-site copy:
  ```bash
  pg_dump "<External Database URL>" > pngdm-$(date +%F).sql
  ```
- **Disk:** Render takes daily disk snapshots, which you can restore from Service → Disks. Download important originals elsewhere as well.

### Live broadcasts

See the admin guide in `CHANGES.md` (**Go LIVE** action, the "Use our YouTube channel's live stream" checkbox, and live updates from a phone).

---

## Free-plan test deploy (not for production)

You can try the whole site at no cost, accepting the limits listed in [Recommended setup](#recommended-setup):

1. Create the database and web service as in Option B, but choose the **Free** plans and **skip the disk**.
2. Set `DJANGO_SERVE_MEDIA=True` and leave `DJANGO_MEDIA_ROOT` unset.
3. Set `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend`, because SMTP is blocked on free web services. Inquiries are still saved in the admin.
4. Use the `DJANGO_SUPERUSER_*` variables (and `SEED_SAMPLE_CONTENT=True`) to create the admin and demo content, because there's no shell.
5. Uploaded photos disappear on the next deploy or restart, and the database is deleted after 30 days plus the grace period. Upgrade **before** adding real content.

---

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Build fails with `Permission denied: ./build.sh` | Run `git update-index --chmod=+x build.sh`, then commit and push |
| `RuntimeError: DJANGO_SECRET_KEY must be set` | Add `DJANGO_SECRET_KEY` in the Environment tab |
| `Bad Request (400)` | The domain isn't in `DJANGO_ALLOWED_HOSTS`. Add it without `https://` |
| `CSRF verification failed` on forms or admin login | Add `https://yourdomain` to `DJANGO_CSRF_TRUSTED_ORIGINS` |
| 500 error and a `Missing staticfiles manifest entry` log | A template references a static file that doesn't exist, or `collectstatic` didn't run. Check the build log |
| CSS missing in production | `STATIC_ROOT` was not collected. Make sure the Build Command is `./build.sh` |
| Uploaded images vanish after a deploy | No disk is attached, or `DJANGO_MEDIA_ROOT` points outside `/var/data` |
| Quote request emails don't arrive | Check the Gmail App Password. On the free plan SMTP is blocked; see the logs for `Could not send newsroom notification` |
| Videos page is empty | Set `YOUTUBE_CHANNEL_ID` (starts with `UC`), then press **Sync latest from channel** |
| Channel live player shows "video unavailable" | Nothing is live right now, or live embedding is disabled for the channel in YouTube Studio |
| `could not connect to server` | Web and database are in different regions, or the External URL was used. Use the Internal URL in the same region |
| Database suddenly inaccessible | A free database expired. Upgrade it in the dashboard before the grace period ends |
| Wrong Python version in the build log | Keep `.python-version` (3.12) committed, or set `PYTHON_VERSION` |

Render's logs are in **Service → Logs**. Django errors appear there with full tracebacks, because `DEBUG` is off.

---

## Security checklist

- [ ] `DJANGO_DEBUG=False`
- [ ] Unique `DJANGO_SECRET_KEY`, never committed to Git
- [ ] `.env` is git-ignored. Use Render's Environment tab for secrets
- [ ] `DJANGO_SUPERUSER_PASSWORD` removed after the first deploy
- [ ] Strong admin passwords, with staff accounts given only the permissions they need
- [ ] HTTPS on the custom domain, then HSTS enabled
- [ ] Gmail uses an App Password, not the account password
- [ ] Database `ipAllowList` left empty (only your Render services can reach it)
- [ ] Article bodies are rendered as HTML, so only trusted editors get staff access

---

© PNG Digicast Media, Lae, Morobe Province, Papua New Guinea · WhatsApp +675 7352 7907 · pngdigicastmedia@gmail.com
