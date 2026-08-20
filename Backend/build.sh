#!/usr/bin/env bash

# ─── Production Build Script for SignalFire ────────────────
# Usage: chmod +x build.sh && ./build.sh

set -euo pipefail  # Exit on error, undefined vars, pipe failures

echo "🔥 SignalFire Production Build Starting..."

# ─── Colors for output ─────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# ─── Check Python & Virtual Env ────────────────────────────
if [ -z "${VIRTUAL_ENV:-}" ]; then
    if [ -d "venv" ]; then
        echo -e "${YELLOW}Activating virtual environment...${NC}"
        source venv/bin/activate
    elif [ -d ".venv" ]; then
        echo -e "${YELLOW}Activating virtual environment...${NC}"
        source .venv/bin/activate
    else
        echo -e "${RED}No virtual environment found. Create one with: python -m venv venv${NC}"
        exit 1
    fi
fi

# ─── Install Dependencies ──────────────────────────────────
echo -e "${YELLOW}Installing dependencies...${NC}"
pip install --upgrade pip
pip install -r requirements.txt

# ─── Verify .env exists ────────────────────────────────────
if [ ! -f ".env" ]; then
    echo -e "${RED}ERROR: .env file not found!${NC}"
    echo "Create one from the template before deploying."
    exit 1
fi

# ─── Critical Environment Checks ───────────────────────────
if [ -z "${SECRET_KEY:-}" ]; then
    echo -e "${RED}ERROR: SECRET_KEY is not set in environment.${NC}"
    exit 1
fi

if [ -z "${DJANGO_SETTINGS_MODULE:-}" ]; then
    export DJANGO_SETTINGS_MODULE="signal_fire.settings"
    echo -e "${YELLOW}DJANGO_SETTINGS_MODULE set to signal_fire.settings${NC}"
fi

# ─── Create Required Directories ───────────────────────────
echo -e "${YELLOW}Creating required directories...${NC}"
mkdir -p logs
mkdir -p media
mkdir -p staticfiles

# ─── Django System Check ───────────────────────────────────
echo -e "${YELLOW}Running Django system checks...${NC}"
python manage.py check --deploy --fail-level WARNING

# ─── Database Migrations ───────────────────────────────────
echo -e "${YELLOW}Running database migrations...${NC}"
python manage.py migrate --noinput

# ─── Collect Static Files ──────────────────────────────────
echo -e "${YELLOW}Collecting static files...${NC}"
python manage.py collectstatic --noinput --clear

# ─── Compile Translation Messages (optional) ───────────────
if [ -d "accounts/locale" ] || [ -d "chats/locale" ]; then
    echo -e "${YELLOW}Compiling translation messages...${NC}"
    python manage.py compilemessages --ignore venv --ignore .venv || true
fi

# ─── Create Superuser (non-interactive, optional) ──────────
# Uncomment if you want auto-create on first deploy:
# python manage.py shell -c "
# import os
# from django.contrib.auth import get_user_model
# User = get_user_model()
# if not User.objects.filter(email=os.environ.get('ADMIN_EMAIL', 'admin@signalfire.com')).exists():
#     User.objects.create_superuser(
#         email=os.environ.get('ADMIN_EMAIL', 'admin@signalfire.com'),
#         password=os.environ.get('ADMIN_PASSWORD', 'changeme-immediately')
#     )
#     print('Superuser created.')
# " || true

# ─── Clear Cache (Redis) ───────────────────────────────────
echo -e "${YELLOW}Clearing Django cache...${NC}"
python manage.py shell -c "
from django.core.cache import cache
cache.clear()
print('Cache cleared.')
" || true

echo -e "${GREEN}✅ SignalFire build completed successfully!${NC}"
echo ""
echo "Next steps:"
echo "  • Development: python manage.py runserver"
echo "  • Production:  daphne -b 0.0.0.0 -p 8000 signal_fire.asgi:application"
echo "  • Celery:      celery -A signal_fire worker -l info"