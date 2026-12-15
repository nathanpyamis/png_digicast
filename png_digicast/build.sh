#!/usr/bin/env bash
# Build script for Render (or any host): install, collect static, migrate.
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate --no-input
