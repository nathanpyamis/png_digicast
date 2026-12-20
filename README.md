# Steven & Sons Ltd - Field Inspection App

Django + DRF backend with an offline-first Android PWA for marine and
power-generation inspection reports.

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser      # this is a mechanic login too
python manage.py runserver
```

Open http://127.0.0.1:8000/, sign in, fill a report, submit.
Synced reports appear at http://127.0.0.1:8000/admin/.

To test on an Android phone on the same Wi-Fi, run
`python manage.py runserver 0.0.0.0:8000` and add your PC's IP to
`ALLOWED_HOSTS`. Note: service workers (offline mode) only run on
`localhost` or HTTPS, so full offline testing on a phone needs the
deployed HTTPS site (or `chrome://inspect` port forwarding).

Tests: `python manage.py test inspections`

## How offline sync works

1. Every submit is written to IndexedDB (Dexie outbox) first.
2. If online, the outbox is POSTed to `/api/reports/sync/`. Each report
   carries a UUID generated on the phone, so a retry or re-send updates
   the same report instead of duplicating it.
3. If offline, the report waits in the outbox and syncs automatically
   when signal returns (or tap the "Queued" badge).
4. The service worker caches the form and all JS/CSS so the app opens
   with no signal at all.

## Changes from the original pasted foundation

- **CDN links were broken** (bare `https://unpkg.com` etc.). Tailwind,
  Alpine, Dexie and SignaturePad are now served from `static/vendor/`,
  which also makes offline caching reliable (no cross-origin cache issues).
  Versions: Tailwind browser 4.3.5, Alpine 3.17.6, Dexie 4.4.7, SignaturePad 5.1.9, PDF.js 6.5.438.
- **`manualSync` alert** was missing its template-literal backticks.
- **Re-sync failed**: `id` was read-only in the serializer (so every sync
  made a new report) and `report_no` uniqueness rejected the second sync.
  The sync view now does create-or-update by UUID, and blocks one mechanic
  overwriting another's report.
- **Old photo and signature files** were left on disk on every re-sync.
  They are now deleted after the database change commits.
- **Silent rejections**: a queued report the server rejected stayed
  "Queued" forever. The badge now shows "Need fixing" and tapping it
  shows the reason. Required fields are also checked before saving offline.
- **Service worker** cached everything cache-first, including the page,
  so app updates never reached phones. Pages are now network-first with
  offline fallback; the API, admin and login are never cached.
- CSRF cookie is guaranteed on the form page; login page added; empty
  SMU hours no longer fail validation; report numbers are less likely to
  collide between phones; signature is sharp on high-density screens.
- Placeholder S&S app icons generated (replace with the real logo).
- Basic Django admin for reports with all child tables inline.

## Form layout

The phone form follows the paper "Inspection & Service Maintenance Report":
1 Job & Customer Information, 2 Customer Information, 3 Equipment
Identification (Unit 1 / Unit 2 side by side; Unit 2 is only saved if
filled in), condition rating legend, 4 Engine checklist 4.1-4.14,
5 Marine Gear / Genset 5.1-5.10, 6 Operational Test Results (9 fixed
parameters), Active Fault Codes, 7 Service / Maintenance Performed,
Fluids & Parts Used, then notes, photos and sign-off. The checklist
items and parameters are lists at the top of the script in
`report_form.html`, easy to edit.

## Reports, quotations and invoices

Bottom menu: **New Report · Reports · Quotations · Invoices**.

- **Inspection report PDF**: Reports > PDF & Share. The PDF follows the
  paper form, with photos and both signatures. The mechanic can sign on
  the phone form or later on the share screen, before sending.
- **Quotation**: Reports > Raise Quotation fills in the customer, vessel
  and a line for every A / C finding and part used. Add prices, tick GST
  if it applies, save. Numbers run SSQ-2026-0001, 0002, ...
  Valid for 14 days unless you change it.
- **Invoice**: on a quotation tap Raise Invoice (copies all lines,
  marks the quote Accepted), or Invoices > New Invoice. SSI-2026-0001...
  Due in 14 days. Mark Paid adds a PAID stamp to the PDF.
- **Sharing** (every document):
  - *Share PDF* opens the phone's share sheet with the PDF file, so you
    pick WhatsApp, Gmail, Print, Drive... (Android Chrome and iPhone Safari;
    needs the HTTPS site).
  - *WhatsApp link* opens a chat to the customer's number with a message
    and a private link to the PDF (link works for 90 days, no login).
  - *Email* sends from the server with the PDF attached, copy to the company Gmail.
  - *Open / Print PDF* and *Download PDF*.
- Business details, terms and bank details: `billing/company.py`.

### Email setup

Locally emails print in the terminal. On the server set:
`EMAIL_HOST_USER=clancysokonolie379@gmail.com` and `EMAIL_HOST_PASSWORD=<Gmail app password>`
(Google Account > Security > 2-Step Verification > App passwords).

### Installing on phones

The app is a PWA, installed from the browser once it is on HTTPS:
- **Android (Chrome)**: open the site, menu ⋮ > *Install app* / *Add to Home screen*.
- **iPhone / iPad (Safari)**: open the site, Share button > *Add to Home Screen*.

It then opens full screen with the Steven & Sons icon, and the report
form works offline. Putting it in the Play Store / App Store is possible
later by wrapping it (Trusted Web Activity / Capacitor).

### PDFs and preview

PDFs are drawn with ReportLab (pure Python, nothing extra to install on
the server). Layouts live in `billing/pdf/`:
- `billing.py`: quotation and invoice (navy and gold template)
- `report.py`: inspection report (paper form, charcoal and gold)
- `common.py`: fonts (DejaVu Sans, bundled), colours, tick boxes, rating chips

**Preview** buttons (Reports, Quotations, Invoices lists, the share screen,
and "Save & Preview" on the quotation/invoice form) open an in-app viewer
that draws the real PDF with PDF.js (`static/vendor/pdfjs`), so it works the
same on Android and iPhone without downloading the file.

## Not built yet

- Supervisor dashboard (Django admin at /admin/ covers the basics).
- Production settings (SECRET_KEY from env, DEBUG off, Postgres, R2/S3).
- Production settings (SECRET_KEY from env, DEBUG off, Postgres, R2/S3).
