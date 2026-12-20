#!/usr/bin/env bash
# Render build: install, collect static files, update the database, create the first admin.
set -o errexit

pip install --upgrade pip --quiet
pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input
python manage.py ensure_admin
