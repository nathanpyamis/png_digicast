"""
Import videos from the PNG Digicast YouTube channel.

    python manage.py sync_youtube          # latest 15 uploads via RSS (no API key)
    python manage.py sync_youtube --all    # full history (needs YOUTUBE_API_KEY)

Schedule the first form every 30 minutes with cron, Render Cron Jobs or
Windows Task Scheduler, or rely on YOUTUBE_AUTO_SYNC_MINUTES.
"""
from django.core.management.base import BaseCommand, CommandError

from newsroom.youtube import YouTubeSyncError, sync_channel_videos


class Command(BaseCommand):
    help = "Sync videos from the Digicast YouTube channel (thumbnails stay on YouTube's servers)."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true", help="Import the full upload history (needs YOUTUBE_API_KEY).")

    def handle(self, *args, **options):
        try:
            created, updated = sync_channel_videos(full_history=options["all"])
        except YouTubeSyncError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS(f"YouTube sync complete: {created} new, {updated} updated."))
