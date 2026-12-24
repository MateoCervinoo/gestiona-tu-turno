import os
from pathlib import Path

from .base import *  # noqa: F403

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Buzón opcional y efímero para la verificación manual dentro de Compose.
if os.environ.get("LOCAL_FILE_MAIL") == "1":
    EMAIL_FILE_PATH = Path("/tmp/padelid-mail")
    EMAIL_FILE_PATH.mkdir(mode=0o700, exist_ok=True)
    EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"

ENABLE_DEV_TOOLS = os.environ.get("ENABLE_DEV_TOOLS", "false").lower() == "true"
DEV_ACCOUNT_PASSWORD = os.environ.get("DEV_ACCOUNT_PASSWORD", "")
