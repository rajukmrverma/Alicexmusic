"""Protection: links/stickers lock, abuse filter, auto-accept aur pending join requests."""
from pyrogram import enums, filters
from pyrogram.errors import RPCError

from . import store
from .clients import app
from .helpers import (
    command_args,
    esc,
    has_bad_word,
    has_link,
    is_approved,
    is_command,
    is_sender_admin,
    need_admin,
    reply,
)
from .moderation import add_warning

LOCK_TYPES = ("links", "stickers")


@app.on_message(filters.command(["lock", "unlock"]) & filters.group)
async def lock_cmd(_, m):
    if not await need_admin(m):
        return
    kind = command_args(m).lower()
    if kind not in LOCK_TYPES:
        return await reply(m, "Usage: <code>/lock links</code> ya <code>/lock stickers</code>")
    locks = store.get(m.chat.id, "locks", {})
    locks[kind] = m.command[0] == "lock"
    store.put(m.chat.id, "locks", locks)
    if locks[kind]:
        await reply(m, f"🔒 {kind} lock ho gaya.")
    else:
        await reply(m, f"🔓 {kind} unlock ho gaya.")


@app.on_message(filters.command("locks") & filters.group)
async def locks_cmd(_, m):
    locks = store.get(m.chat.id, "locks", {})
    lines = [f"{'🔒' if locks.get(k) else '🔓'} {k}: {'on' if locks.get(k) else 'off'}" for k in LOCK_TYPES]
    lines.append(f"🛡 Abuse protection: {'on' if store.get(m.chat.id, 'abuse', True) else 'off'}")
    lines.append(f"📥 Auto request accept: {'on' if store.get(m.chat.id, 'autoaccept', True) else 'off'}")
    await reply(m, "\n".join(lines))


@app.on_message(filters.command(["abuse", "autoaccept"]) & filters.group)
async def toggle_cmd(_, m):
    if not await need_admin(m):
        return
    key = m.command[0]
    arg = command_args(m).lower()
    if arg not in ("on", "off"):
        return await reply(m, f"Usage: <code>/{key} on</code> ya <code>/{key} off</code>")
    store.put(m.chat.id, key, arg == "on")
    await reply(m, f"✅ {key} {arg} kar diya.")


@app.on_message(filters.group & ~filters.service, group=1)
async def guard(_, m):
    """Har group message check karta hai: links, stickers, gaali. Commands ko skip karta hai."""
    if is_command(m) or not m.from_user or m.from_user.is_bot:
        return
    chat_id = m.chat.id
    locks = store.get(chat_id, "locks", {})
    if locks.get("links") and has_link(m):
        reason = "links"
    elif locks.get("stickers") and m.sticker:
        reason = "stickers"
    elif store.get(chat_id, "abuse", True) and has_bad_word(m.text or m.caption or ""):
        reason = "abuse"
    else:
        return
    if is_approved(chat_id, m.from_user.id) or await is_sender_admin(m):
        return
    try:
        await m.delete()
    except RPCError:
        return
    if reason == "abuse":
        try:
            text = await add_warning(chat_id, m.from_user, "gaali / abuse")
            await app.send_message(chat_id, text, parse_mode=enums.ParseMode.HTML)
        except RPCError:
            pass


@app.on_chat_join_request()
async def join_request(_, req):
    chat_id = req.chat.id
    if store.get(chat_id, "autoaccept", True):
        try:
            await req.approve()
        except RPCError:
            pass
        return
    pending = store.get(chat_id, "pending", [])
    if req.from_user.id not in pending:
        pending.append(req.from_user.id)
        store.put(chat_id, "pending", pending)


@app.on_message(filters.command("acceptall") & filters.group)
async def acceptall_cmd(_, m):
    if not await need_admin(m):
        return
    pending = store.get(m.chat.id, "pending", [])
    done = 0
    for user_id in pending:
        try:
            await app.approve_chat_join_request(m.chat.id, user_id)
            done += 1
        except RPCError:
            pass
    store.put(m.chat.id, "pending", [])
    await reply(m, f"✅ {done}/{len(pending)} pending join requests approve ho gaye.")
