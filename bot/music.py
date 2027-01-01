"""Music: queue, voice chat playback (PyTgCalls + assistant account) aur yt-dlp search."""
import asyncio
import logging
import os
import random
import time
from collections import deque
from dataclasses import dataclass

from pyrogram import enums, filters
from pyrogram.errors import RPCError, UserAlreadyParticipant, UserNotParticipant
from pytgcalls.exceptions import AlreadyJoinedError
from pytgcalls.types.input_stream import AudioPiped
from yt_dlp import YoutubeDL

from .clients import app, assistant, call
from .config import COOKIES_FILE, DATA_DIR, MAX_SONG_SECONDS
from .helpers import can_control_music, command_args, esc, fmt_time, mention, reply

LOG = logging.getLogger("music")
HTML = enums.ParseMode.HTML


@dataclass
class Track:
    title: str
    url: str
    duration: int
    requester: str


class ChatState:
    def __init__(self) -> None:
        self.tracks: deque = deque()  # pehla item = abhi chal raha gaana
        self.loop = 0
        self.playing = False
        self.paused = False
        self.started_at = 0.0


STATES: dict[int, ChatState] = {}


def state(chat_id: int) -> ChatState:
    return STATES.setdefault(chat_id, ChatState())


# ---------- yt-dlp (blocking, isliye thread mein chalta hai) ----------

def _opts() -> dict:
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "format": "bestaudio/best",
        "default_search": "ytsearch1",
        "socket_timeout": 20,
    }
    if COOKIES_FILE.exists():
        opts["cookiefile"] = str(COOKIES_FILE)
    return opts


def lookup(query: str) -> dict:
    """Naam ya link se gaana dhoondhta hai (stream URL abhi nahi, play ke time par)."""
    opts = _opts()
    opts["extract_flat"] = True
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(query, download=False)
    if info.get("entries") is not None:
        entries = [e for e in info["entries"] if e]
        if not entries:
            raise ValueError("no results")
        info = entries[0]
    url = info.get("webpage_url") or info.get("url") or ""
    if not url.startswith("http"):
        url = f"https://www.youtube.com/watch?v={info.get('id')}"
    return {
        "title": info.get("title") or query,
        "url": url,
        "duration": int(info.get("duration") or 0),
    }


def stream_url(url: str) -> str:
    """Play ke time par direct audio URL nikalta hai (YouTube ke links kuch der mein expire ho jaate hain)."""
    with YoutubeDL(_opts()) as ydl:
        info = ydl.extract_info(url, download=False)
    if info.get("entries"):
        info = info["entries"][0]
    media = info.get("url")
    if not media and info.get("requested_formats"):
        media = info["requested_formats"][0]["url"]
    if not media:
        raise ValueError("no audio url")
    return media


def download_audio(url: str) -> tuple[str, str]:
    out_dir = DATA_DIR / "songs"
    out_dir.mkdir(parents=True, exist_ok=True)
    opts = _opts()
    opts.update({
        "outtmpl": str(out_dir / "%(id)s.%(ext)s"),
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}
        ],
    })
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
    return str(out_dir / f"{info['id']}.mp3"), info.get("title") or "song"


# ---------- assistant account (voice chat join) ----------

_assistant_id = None


async def ensure_assistant(chat_id: int) -> bool:
    """Assistant account group mein nahi hai to join karne ki koshish karta hai."""
    global _assistant_id
    if _assistant_id is None:
        _assistant_id = (await assistant.get_me()).id
    try:
        await assistant.get_chat_member(chat_id, _assistant_id)
        return True
    except UserNotParticipant:
        pass
    except RPCError as exc:
        LOG.warning("assistant member check failed: %s", exc)
    try:
        chat = await app.get_chat(chat_id)
        target = chat.username or await app.export_chat_invite_link(chat_id)
        await assistant.join_chat(target)
        return True
    except UserAlreadyParticipant:
        return True
    except Exception as exc:
        LOG.warning("assistant join failed: %s", exc)
        return False


# ---------- playback ----------

def friendly_error(exc: Exception, title: str) -> str:
    """Raw link ya technical error ki jagah saaf Hinglish message."""
    text = str(exc).lower()
    kind = type(exc).__name__  # pytgcalls ke exception ka naam (import ki zaroorat nahi)
    if kind == "NoActiveGroupCall":
        return "❌ Voice chat chalu nahi hai. Group mein pehle Voice Chat start karo, phir /play karo."
    if kind == "NoAudioSourceFound":
        return f"❌ <b>{esc(title)}</b> ka audio nahi mila. Dusra gaana try karo."
    if "confirm you" in text or "not a bot" in text:
        return "❌ YouTube ne bot-check laga diya hai. Owner ko YOUTUBE_COOKIES variable set karna hoga (README dekho)."
    return f"❌ <b>{esc(title)}</b> play nahi ho paya. Naam ya link dobara check karo."


async def _start_stream(chat_id: int, track: Track) -> None:
    media = await asyncio.to_thread(stream_url, track.url)
    stream = AudioPiped(media)
    try:
        await call.join_group_call(chat_id, stream)
    except AlreadyJoinedError:
        await call.change_stream(chat_id, stream)


async def _advance(chat_id: int, drop_current: bool) -> None:
    """Queue ka agla gaana chalata hai. drop_current=True matlab current gaana queue se hatao."""
    st = state(chat_id)
    if drop_current and st.tracks:
        st.tracks.popleft()
    while st.tracks:
        track = st.tracks[0]
        try:
            await _start_stream(chat_id, track)
        except Exception as exc:
            LOG.warning("play failed for %s: %s", track.title, exc)
            st.tracks.popleft()
            await app.send_message(chat_id, friendly_error(exc, track.title), parse_mode=HTML)
            if type(exc).__name__ == "NoActiveGroupCall":
                st.tracks.clear()
            continue
        st.playing, st.paused, st.started_at = True, False, time.time()
        await app.send_message(
            chat_id,
            f"🎶 Ab chal raha hai: <b>{esc(track.title)}</b>\n"
            f"⏱ {fmt_time(track.duration)} • 👤 {track.requester}",
            parse_mode=HTML,
            disable_web_page_preview=True,
        )
        return
    st.playing, st.paused, st.loop = False, False, 0
    try:
        await call.leave_group_call(chat_id)
    except Exception:
        pass
    await app.send_message(chat_id, "✅ Queue khatam. Voice chat se bahar aa gaya.")


if call is not None:

    @call.on_stream_end()
    async def _on_stream_end(_, update):
        st = state(update.chat_id)
        if not st.playing or time.time() - st.started_at < 3:
            return  # purane stream ka spurious end event ignore karo
        repeat = st.loop > 0
        if repeat:
            st.loop -= 1
        await _advance(update.chat_id, drop_current=not repeat)


async def _guard(m) -> bool:
    """True return kare to command roko (permission nahi ya voice chat setup nahi)."""
    if call is None:
        await reply(m, "⚠️ Owner ne STRING_SESSION set nahi kiya, isliye voice chat band hai.")
        return True
    if not await can_control_music(m):
        await reply(m, "🚫 Ye command sirf admin ya auth user use kar sakte hain.")
        return True
    return False


# ---------- commands ----------

@app.on_message(filters.command(["play", "playforce"]) & filters.group)
async def play_cmd(_, m):
    force = m.command[0] == "playforce"
    query = command_args(m)
    if not query:
        return await reply(m, "🎵 Gaane ka naam ya YouTube link do.\nExample: /play tum hi ho")
    if force and await _guard(m):
        return
    if call is None:
        return await reply(m, "⚠️ Owner ne STRING_SESSION set nahi kiya, isliye voice chat band hai.")

    chat_id = m.chat.id
    st = state(chat_id)
    status = await reply(m, "🔎 Gaana dhoondh raha hoon...")
    try:
        meta = await asyncio.to_thread(lookup, query)
    except Exception as exc:
        LOG.warning("lookup failed for %r: %s", query, exc)
        return await status.edit_text(friendly_error(exc, query), parse_mode=HTML)

    requester = mention(m.from_user) if m.from_user else "Admin"
    track = Track(meta["title"], meta["url"], meta["duration"], requester)

    if st.playing:
        if force:
            st.tracks.insert(1, track)  # agla gaana ye hoga
            st.loop = 0
            await status.delete()
            return await _advance(chat_id, drop_current=True)
        st.tracks.append(track)
        return await status.edit_text(
            f"✅ Queue mein add hua (#{len(st.tracks) - 1}): <b>{esc(track.title)}</b>",
            parse_mode=HTML,
        )

    if not await ensure_assistant(chat_id):
        return await status.edit_text(
            "❌ Assistant account is group mein nahi hai aur join nahi kar paya.\n"
            "Assistant account ko group mein add karo, ya bot ko invite link banane ke rights do.",
            parse_mode=HTML,
        )
    st.tracks.clear()
    if force:
        st.tracks.appendleft(track)
    else:
        st.tracks.append(track)
    await _advance(chat_id, drop_current=False)
    await status.delete()


@app.on_message(filters.command("pause") & filters.group)
async def pause_cmd(_, m):
    if await _guard(m):
        return
    st = state(m.chat.id)
    if not st.playing or st.paused:
        return await reply(m, "Abhi kuch pause karne ke liye nahi chal raha.")
    await call.pause_stream(m.chat.id)
    st.paused = True
    await reply(m, "⏸ Pause kar diya.")


@app.on_message(filters.command("resume") & filters.group)
async def resume_cmd(_, m):
    if await _guard(m):
        return
    st = state(m.chat.id)
    if not st.paused:
        return await reply(m, "Gaana pause nahi hai.")
    await call.resume_stream(m.chat.id)
    st.paused = False
    await reply(m, "▶️ Wapas chalu kar diya.")


@app.on_message(filters.command("skip") & filters.group)
async def skip_cmd(_, m):
    if await _guard(m):
        return
    st = state(m.chat.id)
    if not st.playing:
        return await reply(m, "Abhi kuch chal nahi raha.")
    st.loop = 0
    await _advance(m.chat.id, drop_current=True)


@app.on_message(filters.command(["stop", "end"]) & filters.group)
async def stop_cmd(_, m):
    if await _guard(m):
        return
    st = state(m.chat.id)
    st.tracks.clear()
    st.playing, st.paused, st.loop = False, False, 0
    try:
        await call.leave_group_call(m.chat.id)
    except Exception:
        pass
    await reply(m, "⏹ Band kar diya aur queue khaali kar di.")


@app.on_message(filters.command("queue") & filters.group)
async def queue_cmd(_, m):
    st = state(m.chat.id)
    if not st.tracks:
        return await reply(m, "📭 Queue khaali hai. /play se gaana add karo.")
    first = st.tracks[0]
    label = "⏸ Paused" if st.paused else "▶️ Playing"
    lines = [f"{label}: <b>{esc(first.title)}</b>"]
    if st.loop:
        lines.append(f"🔁 Loop: {st.loop} baar aur")
    for idx, track in enumerate(list(st.tracks)[1:11], start=2):
        lines.append(f"{idx}. {esc(track.title)}")
    if len(st.tracks) > 11:
        lines.append(f"... aur {len(st.tracks) - 11} gaane")
    await reply(m, "\n".join(lines))


@app.on_message(filters.command("loop") & filters.group)
async def loop_cmd(_, m):
    if await _guard(m):
        return
    arg = command_args(m).lower()
    st = state(m.chat.id)
    if arg in ("off", "0"):
        st.loop = 0
    elif arg.isdigit() and 1 <= int(arg) <= 10:
        st.loop = int(arg)
    else:
        return await reply(m, "Usage: /loop 3 (1 se 10 tak) ya /loop off")
    await reply(m, f"🔁 Loop: {st.loop} baar repeat." if st.loop else "🔁 Loop band kar diya.")


@app.on_message(filters.command("shuffle") & filters.group)
async def shuffle_cmd(_, m):
    if await _guard(m):
        return
    st = state(m.chat.id)
    if len(st.tracks) < 3:
        return await reply(m, "Shuffle ke liye queue mein current gaane ke alawa kam se kam 2 gaane chahiye.")
    rest = list(st.tracks)[1:]
    random.shuffle(rest)
    st.tracks = deque([st.tracks[0], *rest])
    await reply(m, "🔀 Queue shuffle ho gayi.")


@app.on_message(filters.command("song"))
async def song_cmd(_, m):
    query = command_args(m)
    if not query:
        return await reply(m, "Usage: /song gaane ka naam ya link")
    status = await reply(m, "⬇️ Gaana download ho raha hai, thoda wait karo...")
    path = None
    try:
        meta = await asyncio.to_thread(lookup, query)
        if meta["duration"] and meta["duration"] > MAX_SONG_SECONDS:
            return await status.edit_text("❌ Ye gaana bahut lamba hai.")
        path, title = await asyncio.to_thread(download_audio, meta["url"])
        await app.send_audio(
            m.chat.id, path, title=title, duration=meta["duration"], reply_to_message_id=m.id
        )
        await status.delete()
    except Exception as exc:
        LOG.warning("song failed for %r: %s", query, exc)
        await status.edit_text(friendly_error(exc, query), parse_mode=HTML)
    finally:
        if path and os.path.exists(path):
            os.remove(path)
