"""Moderation: ban/kick/mute (time ke saath), promote, purge, warnings, approve aur auth lists."""
from datetime import datetime, timezone

from pyrogram import filters
from pyrogram.errors import RPCError
from pyrogram.types import ChatPermissions, ChatPrivileges

from . import store
from .clients import app
from .config import WARN_LIMIT
from .helpers import esc, is_group_admin, mention, need_admin, parse_duration, reply, target_user

MUTED = ChatPermissions(can_send_messages=False)
FULL = ChatPermissions(
    can_send_messages=True,
    can_send_media_messages=True,
    can_send_other_messages=True,
    can_send_polls=True,
    can_add_web_page_previews=True,
    can_invite_users=True,
)
PROMOTE_RIGHTS = ChatPrivileges(
    can_manage_chat=True,
    can_delete_messages=True,
    can_manage_video_chats=True,
    can_restrict_members=True,
    can_pin_messages=True,
    can_invite_users=True,
)
NO_RIGHTS = ChatPrivileges(can_manage_chat=False)


async def _names(ids) -> str:
    users = await app.get_users(list(ids)[:30])
    if not isinstance(users, list):
        users = [users]
    return "\n".join(f"• {mention(u)}" for u in users)


@app.on_message(filters.command(["ban", "tban", "unban", "kick", "mute", "tmute", "unmute"]) & filters.group)
async def restrict_cmd(_, m):
    if not await need_admin(m):
        return
    cmd = m.command[0]
    user, rest = await target_user(m)
    if user is None:
        return await reply(m, f"👤 User ko reply karo, ya <code>/{cmd} @username</code> likho.")
    if user.id == app.me.id:
        return await reply(m, "🙂 Main apne aap par action nahi le sakta.")
    if await is_group_admin(m.chat.id, user.id):
        return await reply(m, "⚠️ Admin par ye action nahi lagta.")

    chat_id, name = m.chat.id, mention(user)
    time_text = rest.split()[0] if rest else ""
    duration = parse_duration(time_text) if cmd in ("tban", "tmute") else None
    if cmd in ("tban", "tmute") and not duration:
        return await reply(m, "⏱ Time do, jaise <code>/tmute 30m</code>, <code>/tban 2h</code>, <code>/tmute 1d</code>")
    until = {"until_date": datetime.now(timezone.utc) + duration} if duration else {}

    try:
        if cmd in ("ban", "tban"):
            await app.ban_chat_member(chat_id, user.id, **until)
            text = f"⏳ {name} ko {time_text} ke liye ban kiya." if duration else f"🚫 {name} ban ho gaya."
        elif cmd == "kick":
            await app.ban_chat_member(chat_id, user.id)
            await app.unban_chat_member(chat_id, user.id)
            text = f"👢 {name} group se kick ho gaya."
        elif cmd == "unban":
            await app.unban_chat_member(chat_id, user.id)
            text = f"✅ {name} ka ban hat gaya."
        elif cmd in ("mute", "tmute"):
            await app.restrict_chat_member(chat_id, user.id, MUTED, **until)
            text = f"🔇 {name} ko {time_text} ke liye mute kiya." if duration else f"🔇 {name} mute ho gaya."
        else:
            await app.restrict_chat_member(chat_id, user.id, FULL)
            text = f"🔊 {name} unmute ho gaya."
    except RPCError as exc:
        return await reply(m, f"❌ Nahi ho paya: {esc(exc)}")
    await reply(m, text)


@app.on_message(filters.command(["promote", "addadmin", "demote"]) & filters.group)
async def promote_cmd(_, m):
    if not await need_admin(m):
        return
    user, _rest = await target_user(m)
    if user is None:
        return await reply(m, "👤 User ko reply karo ya username do.")
    demote = m.command[0] == "demote"
    try:
        await app.promote_chat_member(m.chat.id, user.id, privileges=NO_RIGHTS if demote else PROMOTE_RIGHTS)
    except RPCError as exc:
        return await reply(m, f"❌ Nahi ho paya: {esc(exc)}")
    await reply(m, f"👑 {mention(user)} ko admin se hata diya." if demote else f"👑 {mention(user)} ko admin bana diya.")


@app.on_message(filters.command(["purge", "del"]) & filters.group)
async def purge_cmd(_, m):
    if not await need_admin(m):
        return
    try:
        if m.command[0] == "del":
            if m.reply_to_message:
                await m.reply_to_message.delete()
            return await m.delete()
        if not m.reply_to_message:
            return await reply(m, "🗑 Jis message se purge shuru karna hai us par reply karke /purge likho.")
        ids = list(range(m.reply_to_message.id, m.id + 1))
        for start in range(0, len(ids), 100):
            await app.delete_messages(m.chat.id, ids[start:start + 100])
        await app.send_message(m.chat.id, f"🧹 {len(ids)} messages delete ho gaye.")
    except RPCError as exc:
        await reply(m, f"❌ Nahi ho paya: {esc(exc)}")


async def add_warning(chat_id: int, user, reason: str) -> str:
    """Warning badhata hai. WARN_LIMIT par user ko ban karta hai."""
    warns = store.get(chat_id, "warns", {})
    key = str(user.id)
    count = warns.get(key, 0) + 1
    if count >= WARN_LIMIT:
        warns.pop(key, None)
        store.put(chat_id, "warns", warns)
        await app.ban_chat_member(chat_id, user.id)
        return f"🚫 {mention(user)} ko {WARN_LIMIT} warnings mili, isliye ban kiya."
    warns[key] = count
    store.put(chat_id, "warns", warns)
    return f"⚠️ {mention(user)} ko warning {count}/{WARN_LIMIT}. Reason: {esc(reason) or 'nahi diya'}"


@app.on_message(filters.command(["warn", "unwarn", "warnings"]) & filters.group)
async def warn_cmd(_, m):
    if not await need_admin(m):
        return
    user, rest = await target_user(m)
    if user is None:
        return await reply(m, "👤 User ko reply karo ya username do.")
    chat_id = m.chat.id
    warns = store.get(chat_id, "warns", {})
    key = str(user.id)
    if m.command[0] == "warnings":
        return await reply(m, f"📋 {mention(user)} ki warnings: {warns.get(key, 0)}/{WARN_LIMIT}")
    if m.command[0] == "unwarn":
        warns.pop(key, None)
        store.put(chat_id, "warns", warns)
        return await reply(m, f"✅ {mention(user)} ki warnings clear kar di.")
    if await is_group_admin(chat_id, user.id):
        return await reply(m, "⚠️ Admin ko warn nahi kar sakte.")
    try:
        text = await add_warning(chat_id, user, rest)
    except RPCError as exc:
        return await reply(m, f"❌ Nahi ho paya: {esc(exc)}")
    await reply(m, text)


@app.on_message(filters.command(["approve", "unapprove", "approved"]) & filters.group)
async def approve_cmd(_, m):
    if not await need_admin(m):
        return
    chat_id = m.chat.id
    approved: list = store.get(chat_id, "approved", [])
    if m.command[0] == "approved":
        if not approved:
            return await reply(m, "📭 Koi approved user nahi hai.")
        try:
            names = await _names(approved)
        except RPCError:
            names = f"{len(approved)} users (naam load nahi hue)"
        return await reply(m, f"✅ Approved users ({len(approved)}):\n{names}")

    user, _rest = await target_user(m)
    if user is None:
        return await reply(m, "👤 User ko reply karo ya username do.")
    if m.command[0] == "approve":
        if user.id not in approved:
            approved.append(user.id)
        text = f"✅ {mention(user)} approve ho gaya. Ab links aur abuse filter unpar nahi lagega."
    else:
        if user.id in approved:
            approved.remove(user.id)
        text = f"❌ {mention(user)} ka approve hat gaya."
    store.put(chat_id, "approved", approved)
    await reply(m, text)


@app.on_message(filters.command(["auth", "unauth", "authusers"]) & filters.group)
async def auth_cmd(_, m):
    if not await need_admin(m):
        return
    chat_id = m.chat.id
    auth: list = store.get(chat_id, "auth", [])
    if m.command[0] == "authusers":
        if not auth:
            return await reply(m, "📭 Koi auth user nahi hai.")
        try:
            names = await _names(auth)
        except RPCError:
            names = f"{len(auth)} users (naam load nahi hue)"
        return await reply(m, f"🎶 Auth users ({len(auth)}):\n{names}")

    user, _rest = await target_user(m)
    if user is None:
        return await reply(m, "👤 User ko reply karo ya username do.")
    if m.command[0] == "auth":
        if user.id not in auth:
            auth.append(user.id)
        text = f"🎶 {mention(user)} ab music control kar sakta hai."
    else:
        if user.id in auth:
            auth.remove(user.id)
        text = f"🔒 {mention(user)} ki music permission hat gayi."
    store.put(chat_id, "auth", auth)
    await reply(m, text)
