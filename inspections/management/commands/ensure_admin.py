"""Create the first admin account from environment variables, once.

Render's build runs this on every deploy. It does nothing if the user already
exists, so changing the password later in the app is never undone.
"""
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create the admin user from DJANGO_SUPERUSER_USERNAME / _PASSWORD / _EMAIL if missing."

    def handle(self, *args, **options):
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME")
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")
        if not username or not password:
            self.stdout.write("ensure_admin: DJANGO_SUPERUSER_USERNAME / PASSWORD not set, skipping.")
            return
        User = get_user_model()
        if User.objects.filter(username=username).exists():
            self.stdout.write(f"ensure_admin: '{username}' already exists.")
            return
        User.objects.create_superuser(username=username, password=password,
                                      email=os.environ.get("DJANGO_SUPERUSER_EMAIL", ""),
                                      first_name=os.environ.get("DJANGO_SUPERUSER_FIRST_NAME", ""),
                                      last_name=os.environ.get("DJANGO_SUPERUSER_LAST_NAME", ""))
        self.stdout.write(self.style.SUCCESS(f"ensure_admin: created admin '{username}'."))
