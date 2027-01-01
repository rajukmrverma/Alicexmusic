"""Fun aur group tools: tagall, stoptag, praise, roast aur reactions."""
import asyncio
import random

from pyrogram import enums, filters
from pyrogram.errors import RPCError

from .clients import app
from .helpers import command_args, esc, mention, need_admin, reply, target_user

HTML = enums.ParseMode.HTML
TAGGING: dict[int, bool] = {}
PRAISE = [
    "🔥 {n}, tum to group ki jaan ho!",
    "👑 {n} ka level hi alag hai!",
    "🌟 {n}, kya baat hai!",
]
ROAST = [
    "😂 {n}, itna confident hona bhi ek talent hai.",
    "🤣 {n}, tumhara WiFi bhi tumse zyada slow hai.",
    "🔥 {n}, tumhari entry bhi slow-motion mein hoti hai.",
]


@app.on_message(filters.command("tagall") & filters.group)
async def tagall_cmd(_, m):
    if not await need_admin(m):
        return
    chat_id = m.chat.id
    text = esc(command_args(m)) or "👋 Sab yahan aao!"
    users = []
    async for member in app.get_chat_members(chat_id):
        user = member.user
        if user and not user.is_bot and not user.is_deleted:
            users.append(user)
        if len(users) >= 200:
            break
    if not users:
        return await reply(m, "Members nahi mile.")
    TAGGING[chat_id] = True
    await reply(m, f"📣 {len(users)} members ko tag kar raha hoon. Rokne ke liye /stoptag likho.")
    for start in range(0, len(users), 5):
        if not TAGGING.get(chat_id):
            break
        chunk = " ".join(mention(u) for u in users[start:start + 5])
        await app.send_message(chat_id, f"{text}\n{chunk}", parse_mode=HTML, disable_web_page_preview=True)
        await asyncio.sleep(2)
    TAGGING[chat_id] = False


@app.on_message(filters.command("stoptag") & filters.group)
async def stoptag_cmd(_, m):
    if not await need_admin(m):
        return
    TAGGING[m.chat.id] = False
    await reply(m, "⏹ Tagging band kar di.")


@app.on_message(filters.command(["praise", "roast"]) & filters.group)
async def praise_roast_cmd(_, m):
    user, _rest = await target_user(m)
    if user is None:
        return await reply(m, "Kisi ke message par reply karo, ya username do.")
    pool = PRAISE if m.command[0] == "praise" else ROAST
    await reply(m, random.choice(pool).format(n=mention(user)))


@app.on_message(filters.command(["react", "superreact"]) & filters.group)
async def react_cmd(_, m):
    if not m.reply_to_message:
        return await reply(m, "Jis message par reaction dena hai us par reply karke likho: /react 🔥")
    emoji = command_args(m) or "🔥"
    try:
        await app.send_reaction(
            m.chat.id,
            m.reply_to_message.id,
            emoji,
            big=m.command[0] == "superreact",
        )
    except RPCError as exc:
        await reply(m, f"❌ Reaction nahi lag paya: {esc(exc)}")
