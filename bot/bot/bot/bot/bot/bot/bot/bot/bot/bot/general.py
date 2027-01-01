"""Start aur help menus (buttons), welcome card, ping, stats, ID, font, TTS, feedback aur rules."""
import asyncio
import time

from gtts import gTTS
from gtts.lang import tts_langs
from pyrogram import enums, filters
from pyrogram.errors import RPCError
from pyrogram.types import InlineKeyboardButton as Btn
from pyrogram.types import InlineKeyboardMarkup

from . import store
from .clients import app
from .config import BOT_NAME, DATA_DIR, DIRECTORY_URL, OWNER_ID, PREMIUM_EMOJI_ID, SUPPORT_URL, UPDATES_URL
from .helpers import command_args, esc, mention, need_admin, reply, target_user
from .music import STATES
from .texts import HELP

HTML = enums.ParseMode.HTML
START_TIME = time.time()


# ---------- text aur buttons ----------

def premium_emoji(fallback: str) -> str:
    """PREMIUM_EMOJI_ID set ho to premium custom emoji dikhata hai, warna normal emoji."""
    if PREMIUM_EMOJI_ID.isdigit():
        return f'<emoji id="{PREMIUM_EMOJI_ID}">{fallback}</emoji>'
    return fallback


def uptime() -> str:
    secs = int(time.time() - START_TIME)
    hours, rem = divmod(secs, 3600)
    minutes, seconds = divmod(rem, 60)
    return f"{hours}h {minutes}m {seconds}s"


def welcome_text(group_title: str | None = None) -> str:
    where = f" <b>{esc(group_title)}</b> mein" if group_title else ""
    return (
        f"{premium_emoji('🎵')} <b>{esc(BOT_NAME)}</b> ab{where} active hai!\n\n"
        "▶️ /play se gaana chalao ya queue mein daalo\n"
        "🛡 Link aur abuse protection on ho sakta hai\n"
        "⚙️ Admin ke liye ban, mute, warn aur bahut kuch\n\n"
        "Sare commands ke liye Commands and Help dabao."
    )


def group_kb(username: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [Btn("💬 SUPPORT", url=SUPPORT_URL), Btn("📢 UPDATES", url=UPDATES_URL)],
        [Btn("📖 COMMANDS AND HELP", url=f"https://t.me/{username}?start=help")],
        [Btn("📂 DIRECTORY", url=DIRECTORY_URL)],
    ])


def private_kb(username: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [Btn("➕ Add me to your group", url=f"https://t.me/{username}?startgroup=true")],
        [Btn("📖 Commands and Help", callback_data="help:menu")],
        [Btn("💬 Support", url=SUPPORT_URL), Btn("📢 Updates", url=UPDATES_URL)],
    ])


def help_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [Btn("🎵 Music", callback_data="help:music"), Btn("👮 Admin", callback_data="help:admin")],
        [Btn("🛡 Protection", callback_data="help:protect"), Btn("🎉 Fun", callback_data="help:fun")],
        [Btn("🧰 Tools", callback_data="help:tools"), Btn("📘 How to use", callback_data="help:usage")],
        [Btn("📂 Directory", url=DIRECTORY_URL)],
    ])


def back_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[Btn("⬅️ Back", callback_data="help:menu")]])


async def send_group_card(chat_id: int, title: str | None) -> None:
    await app.send_message(
        chat_id,
        welcome_text(title),
        reply_markup=group_kb(app.me.username),
        parse_mode=HTML,
        disable_web_page_preview=True,
    )


# ---------- start aur help ----------

@app.on_message(filters.command("start") & filters.private)
async def start_private(_, m):
    if len(m.command) > 1 and m.command[1] == "help":
        return await reply(m, HELP["menu"], reply_markup=help_menu_kb())
    await reply(m, welcome_text(), reply_markup=private_kb(app.me.username))


@app.on_message(filters.command("start") & filters.group)
async def start_group(_, m):
    await send_group_card(m.chat.id, m.chat.title)


@app.on_message(filters.new_chat_members)
async def bot_added(_, m):
    """Bot group mein add hote hi welcome card + buttons apne aap aate hain."""
    if any(user.id == app.me.id for user in m.new_chat_members):
        await send_group_card(m.chat.id, m.chat.title)


@app.on_message(filters.command("help"))
async def help_cmd(_, m):
    await reply(m, HELP["menu"], reply_markup=help_menu_kb())


@app.on_callback_query(filters.regex(r"^help:"))
async def help_callback(_, cq):
    section = cq.data.split(":", 1)[1]
    text = HELP.get(section, HELP["menu"])
    markup = help_menu_kb() if section == "menu" else back_kb()
    try:
        await cq.message.edit_text(text, reply_markup=markup, parse_mode=HTML, disable_web_page_preview=True)
    except RPCError:
        pass
    await cq.answer()


# ---------- tools ----------

@app.on_message(filters.command("ping"))
async def ping_cmd(_, m):
    t0 = time.time()
    sent = await reply(m, "🏓 Pong...")
    ms = (time.time() - t0) * 1000
    await sent.edit_text(f"🏓 Pong! <code>{ms:.0f} ms</code>\n⏱ Uptime: {uptime()}", parse_mode=HTML)


@app.on_message(filters.command("stats"))
async def stats_cmd(_, m):
    active = sum(1 for st in STATES.values() if st.playing)
    queued = sum(len(st.tracks) for st in STATES.values())
    await reply(
        m,
        f"📊 <b>Stats</b>\n⏱ Uptime: {uptime()}\n💬 Chats: {store.chat_count()}\n"
        f"🎧 Active streams: {active}\n📜 Songs in queue: {queued}",
    )


@app.on_message(filters.command("id"))
async def id_cmd(_, m):
    user = m.reply_to_message.from_user if m.reply_to_message and m.reply_to_message.from_user else m.from_user
    user_id = user.id if user else "N/A"
    await reply(m, f"👤 User ID: <code>{user_id}</code>\n💬 Chat ID: <code>{m.chat.id}</code>")


@app.on_message(filters.command("info"))
async def info_cmd(_, m):
    user, _rest = await target_user(m)
    if user is None:
        user = m.from_user
    if user is None:
        return
    username = f"@{user.username}" if user.username else "nahi hai"
    lines = [
        f"👤 Naam: {mention(user)}",
        f"🆔 ID: <code>{user.id}</code>",
        f"🔗 Username: {username}",
        f"🤖 Bot: {'haan' if user.is_bot else 'nahi'}",
        f"⭐ Premium: {'haan' if getattr(user, 'is_premium', False) else 'nahi'}",
    ]
    await reply(m, "\n".join(lines))


BOLD_UP, BOLD_LOW = 0x1D400, 0x1D41A
MONO_UP, MONO_LOW = 0x1D670, 0x1D68A


def _map_font(text: str, up: int, low: int) -> str:
    out = []
    for ch in text:
        if "A" <= ch <= "Z":
            out.append(chr(up + ord(ch) - ord("A")))
        elif "a" <= ch <= "z":
            out.append(chr(low + ord(ch) - ord("a")))
        else:
            out.append(ch)
    return "".join(out)


@app.on_message(filters.command("font"))
async def font_cmd(_, m):
    text = command_args(m)
    if not text:
        return await reply(m, "Usage: /font tumhara text")
    bold = esc(_map_font(text, BOLD_UP, BOLD_LOW))
    mono = esc(_map_font(text, MONO_UP, MONO_LOW))
    await reply(m, f"Bold: {bold}\nMono: {mono}")


@app.on_message(filters.command("tts"))
async def tts_cmd(_, m):
    args = command_args(m)
    if not args:
        return await reply(m, "Usage: /tts text  ya  /tts hi namaste")
    lang = "en"
    first, _, rest = args.partition(" ")
    if rest and first.lower() in tts_langs():
        lang, args = first.lower(), rest
    status = await reply(m, "🎙 Voice bana raha hoon...")
    path = DATA_DIR / f"tts_{m.chat.id}_{m.id}.mp3"
    try:
        await asyncio.to_thread(lambda: gTTS(args, lang=lang).save(str(path)))
        await app.send_audio(m.chat.id, str(path), title="TTS", reply_to_message_id=m.id)
        await status.delete()
    except Exception as exc:
        await status.edit_text(f"❌ Voice nahi bana: {esc(exc)}"[:300], parse_mode=HTML)
    finally:
        if path.exists():
            path.unlink()


@app.on_message(filters.command("feedback"))
async def feedback_cmd(_, m):
    text = command_args(m)
    if not text:
        return await reply(m, "Usage: /feedback apna message")
    if not OWNER_ID:
        return await reply(m, "⚠️ Owner set nahi hai, isliye feedback nahi bhej paaya.")
    who = mention(m.from_user) if m.from_user else "Anonymous"
    await app.send_message(OWNER_ID, f"📝 Feedback from {who} (chat {m.chat.id}):\n{esc(text)}", parse_mode=HTML)
    await reply(m, "🙏 Feedback bhej diya. Shukriya!")


# ---------- rules ----------

@app.on_message(filters.command("rules") & filters.group)
async def rules_cmd(_, m):
    rules = store.get(m.chat.id, "rules", "")
    if rules:
        await reply(m, f"📜 <b>Group rules</b>\n{esc(rules)}")
    else:
        await reply(m, "📜 Abhi rules set nahi hain. Admin /setrules se set kar sakte hain.")


@app.on_message(filters.command("setrules") & filters.group)
async def setrules_cmd(_, m):
    if not await need_admin(m):
        return
    text = command_args(m)
    if not text:
        return await reply(m, "Usage: /setrules rules ka text")
    store.put(m.chat.id, "rules", text)
    await reply(m, "✅ Rules set ho gaye.")


@app.on_message(filters.command("clearrules") & filters.group)
async def clearrules_cmd(_, m):
    if not await need_admin(m):
        return
    store.put(m.chat.id, "rules", "")
    await reply(m, "🗑 Rules clear ho gaye.")
