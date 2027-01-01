"""Telegram clients: bot (commands) aur assistant account (voice chat)."""
from pyrogram import Client
from pytgcalls import PyTgCalls

from .config import API_HASH, API_ID, BOT_TOKEN, STRING_SESSION

app = Client(
    "music-bot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
    in_memory=True,
)

if STRING_SESSION:
    assistant = Client(
        "assistant",
        api_id=API_ID,
        api_hash=API_HASH,
        session_string=STRING_SESSION,
        in_memory=True,
    )
    call = PyTgCalls(assistant)
else:
    assistant = None
    call = None
