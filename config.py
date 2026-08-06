import os

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite+aiosqlite:///rabbitry.db")
DATABASE_URL_SYNC = os.environ.get("DATABASE_URL_SYNC", "sqlite:///rabbitry.db")
WEB_HOST = os.environ.get("WEB_HOST", "0.0.0.0")
WEB_PORT = int(os.environ.get("WEB_PORT", "5000"))
ADMIN_TELEGRAM_IDS = [int(x) for x in os.environ.get("ADMIN_TELEGRAM_IDS", "").split(",") if x.strip()]

# Breeding constants
GESTATION_DAYS = 31
WEANING_DAYS = 30
PREGNANCY_CHECK_DAY = 10
REMATE_AFTER_WEANING_DAYS = 7
