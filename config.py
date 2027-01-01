"""Settings read from environment variables (Railway > Variables mein set karo)."""
import base64
import os
from pathlib import Path


def _get(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


# Ye variables nahi hue to bot start hone se pehle hi saaf message dikhe (Railway logs mein).
_REQUIRED = ("BOT_TOKEN", "API_ID", "API_HASH")
_missing = [name for name in _REQUIRED if not _get(name)]
if _missing:
    raise SystemExit("Railway > Variables mein ye set karo: " + ", ".join(_missing))

BOT_NAME = _get("BOT_NAME", "Music Bot")
BOT_TOKEN = _get("BOT_TOKEN")
API_ID = int(_get("API_ID", "0") or 0)
API_HASH = _get("API_HASH")
STRING_SESSION = _get("STRING_SESSION")  # assistant account, voice chat ke liye
OWNER_ID = int(_get("OWNER_ID", "0") or 0)

SUPPORT_URL = _get("SUPPORT_URL", "https://t.me/telegram")
UPDATES_URL = _get("UPDATES_URL", "https://t.me/telegram")
DIRECTORY_URL = _get("DIRECTORY_URL", "https://t.me/telegram")
PREMIUM_EMOJI_ID = _get("PREMIUM_EMOJI_ID")  # optional: premium custom emoji ka id

WARN_LIMIT = int(_get("WARN_LIMIT", "3") or 3)
MAX_SONG_SECONDS = int(_get("MAX_SONG_SECONDS", "900") or 900)
BAD_WORDS = [
    w.strip().lower()
    for w in _get("BAD_WORDS", "madarchod,bhenchod,chutiya,gaandu,randi,bsdk,lund").split(",")
    if w.strip()
]

DATA_DIR = Path(_get("DATA_DIR", "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
COOKIES_FILE = DATA_DIR / "cookies.txt"


def _write_cookies() -> None:
    """YouTube 'Sign in to confirm you're not a bot' ka fix: cookies file banata hai."""
    raw = _get("YOUTUBE_COOKIES")
    b64 = _get("YOUTUBE_COOKIES_B64")
    try:
        if b64:
            COOKIES_FILE.write_bytes(base64.b64decode(b64))
        elif raw:
            COOKIES_FILE.write_text(raw.replace("\\n", "\n"), encoding="utf-8")
    except Exception:
        pass


_write_cookies()
