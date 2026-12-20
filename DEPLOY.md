# Deploying the Steven & Sons app on Render

About 20 minutes the first time. You need: a GitHub account, a Render account
(render.com, sign in with GitHub), and a credit card on Render.

## What it costs (Render prices, December 2026)

| Item | Render plan | Per month |
|---|---|---|
| Web app (always on, never sleeps) | `0.5c-512mb` | US$7 |
| Postgres database (reports, quotes, invoices) | `0.1c-256mb` | US$6 |
| Disk for photos and signatures, 5 GB | disk | US$1.25 |
| **Total** | | **about US$14.25** |

Why not the free plan: Render deletes free databases after 30 days, and free web
apps lose uploaded photos and signatures on every restart. Both are in
`render.yaml` already, so you don't pick anything by hand.

## 1. Put the code on GitHub

1. github.com > **New repository** > name `ss-inspect` > **Private** > Create.
2. On your computer, unzip `ss_inspect.zip` and in that folder run:
   ```bash
   git init -b main
   git add .
   git commit -m "Steven & Sons app"
   git remote add origin https://github.com/<your-username>/ss-inspect.git
   git push -u origin main
   ```

## 2. Create everything on Render with the Blueprint

1. render.com > **New +** > **Blueprint**.
2. Connect GitHub and pick the `ss-inspect` repository.
3. Render reads `render.yaml` and shows: database `ss-inspect-db`, web service
   `ss-inspect` with a 5 GB disk, region Singapore (closest to PNG).
4. It asks for these values (asked only once):

   | Variable | What to enter |
   |---|---|
   | `DJANGO_SUPERUSER_USERNAME` | your admin login, e.g. `steven` |
   | `DJANGO_SUPERUSER_PASSWORD` | a strong password (you can change it later) |
   | `DJANGO_SUPERUSER_EMAIL` | your email |
   | `EMAIL_HOST_USER` | the Gmail the app sends from, e.g. `clancysokonolie379@gmail.com` (leave empty to skip email for now) |
   | `EMAIL_HOST_PASSWORD` | a Gmail **app password**, see step 5 (leave empty to skip) |

5. Click **Apply**. The first deploy takes 3-5 minutes. When it says **Live**,
   open the address at the top, e.g. `https://ss-inspect.onrender.com`.

`SECRET_KEY` and `DATABASE_URL` are filled in by Render automatically. Don't
change `SECRET_KEY` later: the WhatsApp/email PDF links depend on it.

## 3. First sign in and adding your team

1. Sign in with the admin username and password from step 2.
2. Go to `https://<your-app>.onrender.com/admin/` > **Users** > **Add user**.
3. Enter a username and password, save, then fill in **First name** and
   **Last name**. The name prints on reports as the mechanic.
4. Supervisors and office staff: tick **Staff status** (they can open /admin/,
   and can sign a report for a mechanic). Owners: also tick **Superuser status**.

Everyone who signs in sees all reports, quotations and invoices, whoever made
them. Only the mechanic who did a report (or a supervisor) can sign it.

## 4. Install on phones

Open the app address in the phone's browser and sign in:
- **Android (Chrome):** menu ⋮ > **Install app** (or **Add to Home screen**).
- **iPhone / iPad (Safari):** Share button > **Add to Home Screen**.

Sign in on each phone once while it has signal, so the report form is saved
for offline use. Mechanics stay signed in for 30 days.

## 5. Gmail app password (for "Email with PDF attached")

1. Google Account of the sending Gmail > **Security** > turn on **2-Step Verification**.
2. Search "App passwords" in the account settings > create one called `S&S app`.
3. Copy the 16-letter password.
4. Render > `ss-inspect` > **Environment** > set `EMAIL_HOST_USER` (the Gmail
   address) and `EMAIL_HOST_PASSWORD` (the 16 letters) > **Save changes**.
   Render redeploys by itself.

Until this is set, the app tells you email isn't set up, and Share PDF and
WhatsApp still work.

## 6. Updating the app later

Push changes to GitHub (`git push`). Render rebuilds and redeploys
automatically, runs database updates, and keeps all data, photos and
signatures. Expect about 1 minute of downtime per deploy, because the
service has a disk.

## Your own domain (optional)

Render > `ss-inspect` > **Settings** > **Custom Domains** > add e.g.
`app.stevenandsons.com.pg` and follow the DNS steps. Then add that domain to the
`ALLOWED_HOSTS` environment variable (comma separated) and save.

## Optional: Cloudflare R2 instead of the Render disk

If you'd rather keep photos in Cloudflare R2, create a private bucket and an API
token, then set `R2_BUCKET`, `R2_ENDPOINT_URL`
(`https://<account-id>.r2.cloudflarestorage.com`), `R2_ACCESS_KEY_ID` and
`R2_SECRET_ACCESS_KEY` on Render. Photos already on the disk are not moved over.

## If something goes wrong

- **Deploy failed:** Render > `ss-inspect` > **Events** > open the failed deploy
  and read the log. The build runs `build.sh`.
- **"Bad Request (400)" on your own domain:** add it to `ALLOWED_HOSTS`.
- **Forgot the admin password:** Render > `ss-inspect` > **Shell**, run
  `python manage.py changepassword steven`.
- **Check the server is up:** open `/accounts/login/`.
