import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models

import newsroom.models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Category",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=80, unique=True)),
                ("slug", models.SlugField(blank=True, max_length=100, unique=True)),
                ("description", models.CharField(blank=True, help_text="Short line shown at the top of the category archive.", max_length=240)),
                ("display_order", models.PositiveSmallIntegerField(default=10, help_text="Lower numbers appear first.")),
                ("show_in_nav", models.BooleanField(default=True)),
            ],
            options={
                "verbose_name_plural": "categories",
                "ordering": ["display_order", "name"],
            },
        ),
        migrations.CreateModel(
            name="LiveBroadcast",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200)),
                ("youtube_or_facebook_embed_url", models.URLField(blank=True, help_text="Paste a normal YouTube/Facebook video or live link — it is converted to an embed automatically.", max_length=500)),
                ("is_live_now", models.BooleanField(db_index=True, default=False, help_text="Turns on the red pulsing LIVE COVERAGE badge across the whole site.")),
                ("sponsor_name", models.CharField(blank=True, max_length=120)),
                ("sponsor_link", models.URLField(blank=True)),
                ("scheduled_time", models.DateTimeField(blank=True, null=True)),
                ("description", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "ordering": ["-is_live_now", "-scheduled_time", "-created_at"],
            },
        ),
        migrations.CreateModel(
            name="AdBanner",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("client_name", models.CharField(max_length=120)),
                ("placement", models.CharField(choices=[("LEADERBOARD_728x90", "Leaderboard (728 × 90)"), ("SIDEBAR_300x250", "Sidebar (300 × 250)"), ("IN_ARTICLE", "In-article")], db_index=True, max_length=24)),
                ("banner_image", models.ImageField(blank=True, help_text="Converted to compressed WebP automatically.", upload_to="banners/%Y/%m/")),
                ("fallback_headline", models.CharField(blank=True, help_text="Shown as a text ad when no banner image is uploaded.", max_length=120)),
                ("fallback_subtext", models.CharField(blank=True, max_length=240)),
                ("target_url", models.URLField(blank=True)),
                ("start_date", models.DateField(default=django.utils.timezone.localdate)),
                ("end_date", models.DateField(blank=True, null=True)),
                ("is_active", models.BooleanField(default=True)),
                ("clicks_count", models.PositiveIntegerField(default=0, editable=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "ordering": ["placement", "-start_date"],
            },
        ),
        migrations.CreateModel(
            name="ServiceInquiry",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("full_name", models.CharField(max_length=120)),
                ("organization_or_school", models.CharField(blank=True, max_length=160, verbose_name="Organisation / school")),
                ("location", models.CharField(choices=[("LAE_CITY", "Lae City"), ("MARKHAM", "Markham"), ("HUON_GULF", "Huon Gulf"), ("BULOLO", "Bulolo"), ("NAWAE", "Nawae"), ("FINSCHHAFEN", "Finschhafen"), ("KABWUM", "Kabwum"), ("MENYAMYA", "Menyamya"), ("TEWAI_SIASSI", "Tewai-Siassi"), ("OTHER_MOROBE", "Other Morobe"), ("OUTSIDE_MOROBE", "Outside Morobe")], default="LAE_CITY", max_length=20)),
                ("service_type", models.CharField(choices=[("STARLINK_WIFI", "Starlink & Enterprise Wi-Fi"), ("SOLAR_BACKUP", "Solar Power & Lithium Backup"), ("CCTV_NETWORK", "CCTV & Networking"), ("LIVE_EVENT_COVERAGE", "Live Event Coverage"), ("WEB_DEV", "Web Development"), ("ADVERTISING", "Advertising & Sponsorship")], db_index=True, max_length=24)),
                ("phone_or_whatsapp", models.CharField(max_length=40, verbose_name="Phone / WhatsApp")),
                ("email", models.EmailField(blank=True, max_length=254)),
                ("project_details", models.TextField()),
                ("source_page", models.CharField(blank=True, editable=False, max_length=40)),
                ("status", models.CharField(choices=[("NEW", "New"), ("CONTACTED", "Contacted"), ("QUOTED", "Quoted"), ("CLOSED", "Closed")], db_index=True, default="NEW", max_length=12)),
                ("internal_notes", models.TextField(blank=True)),
                ("submitted_at", models.DateTimeField(auto_now_add=True, db_index=True)),
            ],
            options={
                "verbose_name": "service inquiry",
                "verbose_name_plural": "service inquiries",
                "ordering": ["-submitted_at"],
            },
        ),
        migrations.CreateModel(
            name="NewsTip",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("sender_name", models.CharField(blank=True, help_text="Blank for anonymous tips.", max_length=120)),
                ("contact_info", models.CharField(blank=True, max_length=160)),
                ("location", models.CharField(blank=True, max_length=120)),
                ("headline", models.CharField(max_length=200)),
                ("details", models.TextField()),
                ("attachment", models.FileField(blank=True, upload_to=newsroom.models.tip_upload_path)),
                ("is_reviewed", models.BooleanField(db_index=True, default=False)),
                ("submitted_at", models.DateTimeField(auto_now_add=True, db_index=True)),
            ],
            options={
                "ordering": ["-submitted_at"],
            },
        ),
        migrations.CreateModel(
            name="Article",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200)),
                ("slug", models.SlugField(blank=True, max_length=220, unique=True)),
                ("kicker", models.CharField(blank=True, help_text="Small label above the headline, e.g. “Breaking • Lae City”.", max_length=60)),
                ("summary", models.TextField(help_text="Excerpt shown on the homepage and in archives.", max_length=400)),
                ("body", models.TextField(help_text="Article body as HTML (paragraphs, <h2>, <blockquote>, lists). Staff-only field.")),
                ("author_name", models.CharField(default="Digicast News Desk", max_length=120)),
                ("featured_image", models.ImageField(blank=True, height_field="image_height", help_text="Any JPG/PNG is converted to compressed WebP automatically.", upload_to="articles/%Y/%m/", width_field="image_width")),
                ("image_width", models.PositiveIntegerField(blank=True, editable=False, null=True)),
                ("image_height", models.PositiveIntegerField(blank=True, editable=False, null=True)),
                ("image_caption", models.CharField(blank=True, max_length=240)),
                ("is_breaking", models.BooleanField(default=False)),
                ("is_featured_lead", models.BooleanField(default=False, help_text="Shows in the large lead column on the homepage (newest wins).")),
                ("is_sponsored", models.BooleanField(default=False)),
                ("sponsor_name", models.CharField(blank=True, max_length=120)),
                ("read_time_minutes", models.PositiveSmallIntegerField(blank=True, default=0, help_text="Leave at 0 to calculate automatically from the body length.")),
                ("published_at", models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
                ("is_published", models.BooleanField(db_index=True, default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("category", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="articles", to="newsroom.category")),
            ],
            options={
                "ordering": ["-published_at"],
                "indexes": [models.Index(fields=["is_published", "-published_at"], name="article_published_idx")],
            },
        ),
        migrations.CreateModel(
            name="LiveUpdate",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("timestamp_label", models.CharField(blank=True, help_text="e.g. “10:45 AM • Field Uplink”. Leave blank to use the posting time.", max_length=60)),
                ("headline", models.CharField(max_length=160)),
                ("content", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
                ("broadcast", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="updates", to="newsroom.livebroadcast")),
            ],
            options={
                "ordering": ["-created_at"],
            },
        ),
    ]
