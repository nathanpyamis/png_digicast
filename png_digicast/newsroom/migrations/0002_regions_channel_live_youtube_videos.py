import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("newsroom", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="article",
            name="province",
            field=models.CharField(blank=True, choices=[("MOROBE", "Morobe"), ("MADANG", "Madang"), ("EAST_SEPIK", "East Sepik"), ("SANDAUN", "Sandaun (West Sepik)"), ("EASTERN_HIGHLANDS", "Eastern Highlands"), ("SIMBU", "Simbu (Chimbu)"), ("JIWAKA", "Jiwaka"), ("WESTERN_HIGHLANDS", "Western Highlands"), ("ENGA", "Enga"), ("SOUTHERN_HIGHLANDS", "Southern Highlands"), ("HELA", "Hela"), ("NCD", "National Capital District"), ("CENTRAL", "Central"), ("GULF", "Gulf"), ("WESTERN", "Western (Fly)"), ("MILNE_BAY", "Milne Bay"), ("ORO", "Oro (Northern)"), ("MANUS", "Manus"), ("NEW_IRELAND", "New Ireland"), ("EAST_NEW_BRITAIN", "East New Britain"), ("WEST_NEW_BRITAIN", "West New Britain"), ("BOUGAINVILLE", "Bougainville (AROB)")], db_index=True, help_text="Where the story happened. Sets the region automatically.", max_length=24),
        ),
        migrations.AddField(
            model_name="article",
            name="region",
            field=models.CharField(blank=True, choices=[("MOMASE", "Momase Region"), ("HIGHLANDS", "Highlands Region"), ("SOUTHERN", "Southern Region"), ("ISLANDS", "New Guinea Islands Region")], db_index=True, help_text="Filled in from the province. Set it directly only for region-wide stories.", max_length=12),
        ),
        migrations.AddField(
            model_name="livebroadcast",
            name="use_channel_live",
            field=models.BooleanField(default=False, help_text="Leave the link empty and tick this to show whatever is live on the Digicast YouTube channel (needs YOUTUBE_CHANNEL_ID in settings).", verbose_name="Use our YouTube channel's live stream"),
        ),
        migrations.CreateModel(
            name="YouTubeVideo",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("youtube_url", models.URLField(blank=True, help_text="Paste any YouTube link (watch, youtu.be, shorts or live) to add a video by hand.", max_length=300, verbose_name="YouTube link")),
                ("video_id", models.CharField(blank=True, max_length=11, unique=True)),
                ("title", models.CharField(blank=True, max_length=200)),
                ("description", models.TextField(blank=True)),
                ("published_at", models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
                ("is_published", models.BooleanField(db_index=True, default=True)),
                ("is_featured", models.BooleanField(default=False, help_text="Pin to the top of the Videos page.")),
                ("is_short", models.BooleanField(default=False)),
                ("source", models.CharField(choices=[("CHANNEL_SYNC", "Synced from channel"), ("MANUAL", "Added by hand")], default="MANUAL", editable=False, max_length=14)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("category", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="videos", to="newsroom.category")),
            ],
            options={
                "verbose_name": "YouTube video",
                "ordering": ["-is_featured", "-published_at"],
            },
        ),
    ]
