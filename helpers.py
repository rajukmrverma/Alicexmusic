"""Shared helpers: admin checks, user lookup, duration parsing, link and abuse detection."""
import html
import re
from datetime import timedelta

from pyrogram import enums
from pyrogram.errors import RPCError
from pyrogram.types import Message

from . import store
from .clients import app
from .config import BAD_WORDS, OWNER_ID

HTML = enums.ParseMode.HTML
ADMIN_STATUSES = (enums.ChatMemberStatus.OWNER, enums.ChatMemberStatus.ADMINISTRATOR)
_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}
_LINK_RE = re.compile(r"(https?://|www\.|t\.me/|telegram\.me/)", re.IGNORECASE)


def esc(text) -> str:
    return html.escape(str(text or ""), quote=False)


def mention(user) -> str:
    return f'<a href="tg://user?id={user.id}">{esc(user.first_name or "User")}</a>'


async def reply(message: Message, text: str, **kwargs) -> Message:
    """Command ke message ka reply karta hai (bot ka reply hamesha user ke message ke neeche aata hai)."""
    kwargs.setdefault("parse_mode", HTML)
    kwargs.setdefault("disable_web_page_preview", True)
    return await message.reply_text(text, **kwargs)


def command_args(message: Message) -> str:
    parts = (message.text or message.caption or "").split(maxsplit=1)
    return parts[1].strip() if len(parts) > 1 else ""


def is_command(message: Message) -> bool:
    return bool(message.text) and message.text.startswith(("/", "!"))


def fmt_time(seconds) -> str:
    seconds = int(seconds or 0)
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def parse_duration(text: str):
    """'10m' -> timedelta(minutes=10). Galat format ho to None."""
    match = re.fullmatch(r"(\d+)\s*([smhdw])", (text or "").strip().lower())
    if not match:
        return None
    return timedelta(seconds=int(match.group(1)) * _UNITS[match.group(2)])


async def is_group_admin(chat_id: int, user_id: int) -> bool:
    if user_id == OWNER_ID:
        return True
    try:
        member = await app.get_chat_member(chat_id, user_id)
    except RPCError:
        return False
    return member.status in ADMIN_STATUSES


async def is_sender_admin(message: Message) -> bool:
    if message.sender_chat and message.sender_chat.id == message.chat.id:
        return True  # anonymous admin
    if not message.from_user:
        return False
    return await is_group_admin(message.chat.id, message.from_user.id)


async def need_admin(message: Message) -> bool:
    if await is_sender_admin(message):
        return True
    await reply(message, "🚫 Ye command sirf group admin use kar sakte hain.")
    return False


async def can_control_music(message: Message) -> bool:
    """Admin ya /auth wale user music control kar sakte hain."""
    if await is_sender_admin(message):
        return True
    auth = store.get(message.chat.id, "auth", [])
    return bool(message.from_user and message.from_user.id in auth)


def is_approved(chat_id: int, user_id: int) -> bool:
    return user_id in store.get(chat_id, "approved", [])


async def target_user(message: Message):
    """Reply wale user ya '/cmd @username|id' se user nikalta hai. Returns (user or None, baaki_text)."""
    args = message.command[1:] if message.command else []
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user, " ".join(args)
    if not args:
        return None, ""
    ref = args[0].lstrip("@")
    ref = int(ref) if ref.lstrip("-").isdigit() else ref
    try:
        user = await app.get_users(ref)
    except Exception:
        return None, ""
    return user, " ".join(args[1:])


def has_link(message: Message) -> bool:
    for ent in (message.entities or []) + (message.caption_entities or []):
        if ent.type in (enums.MessageEntityType.URL, enums.MessageEntityType.TEXT_LINK):
            return True
    return bool(_LINK_RE.search(message.text or message.caption or ""))


def has_bad_word(text: str) -> bool:
    low = (text or "").lower()
    return any(re.search(rf"\b{re.escape(word)}\b", low) for word in BAD_WORDS)
