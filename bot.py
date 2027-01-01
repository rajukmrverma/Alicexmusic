import asyncio
import os
from collections import deque

import yt_dlp
from pyrogram import Client, filters, idle
from pyrogram.enums import ChatMemberStatus
from pyrogram.types import Message
from pytgcalls import PyTgCalls
from pytgcalls.exceptions import AlreadyJoinedError
from pytgcalls.types.input_stream import AudioPiped

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
BOT_TOKEN = os.environ["BOT_TOKEN"]
STRING_SESSION = os.environ["STRING_SESSION"]
OWNER_ID = int(os.environ.get("OWNER_ID", "0"))

app = Client("musicbot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)
assistant = Client(
    "assistant",
    api_id=API_ID,
    api_hash=API_HASH,
    session_string=STRING_SESSION,
    in_memory=True,
)
calls = PyTgCalls(assistant)

queues = {}       # chat_id -> deque of songs
now_playing = {}  # chat_id -> current song


def search_audio(query):
    opts = {
        "format": "bestaudio/best",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "default_search": "ytsearch1",
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(query, download=False)
        if "entries" in info:
            info = info["entries"][0]
    return {"title": info.get("title", "Unknown"), "stream": info["url"]}


async def is_admin(message: Message) -> bool:
    if not message.from_user:
        return False
    if message.from_user.id == OWNER_ID:
        return True
    member = await app.get_chat_member(message.chat.id, message.from_user.id)
    return member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER)


async def admin_only(message: Message) -> bool:
    if await is_admin(message):
        return True
    await message.reply_text("Ye command sirf admins use kar sakte hain.")
    return False


async def start_playing(chat_id, song):
    now_playing[chat_id] = song
    stream = AudioPiped(song["stream"])
    try:
        await calls.join_group_call(chat_id, stream)
    except AlreadyJoinedError:
        await calls.change_stream(chat_id, stream)


async def play_next(chat_id):
    queue = queues.get(chat_id)
    if queue:
        await start_playing(chat_id, queue.popleft())
    else:
        now_playing.pop(chat_id, None)
        try:
            await calls.leave_group_call(chat_id)
        except Exception:
            pass


@calls.on_stream_end()
async def on_stream_end(client, update):
    await play_next(update.chat_id)


@app.on_message(group=-1)
async def debug_all(_, message: Message):
    print(f"GOT MESSAGE chat={message.chat.id} text={message.text}", flush=True)


@app.on_message(filters.command("ping"))
async def ping(_, message: Message):
    await message.reply_text("pong")


@app.on_message(filters.command("play") & filters.group)
async def play(_, message: Message):
    if len(message.command) < 2:
        return await message.reply_text("Gaane ka naam ya link do, jaise:\n/play kesariya")
    query = " ".join(message.command[1:])
    status = await message.reply_text("Dhoondh raha hoon...")
    try:
        song = await asyncio.to_thread(search_audio, query)
    except Exception as e:
        return await status.edit_text(f"Gaana nahi mila: {e}")

    chat_id = message.chat.id
    if chat_id in now_playing:
        queues.setdefault(chat_id, deque()).append(song)
        return await status.edit_text(f"Queue mein add hua: {song['title']}")

    try:
        await start_playing(chat_id, song)
        await status.edit_text(f"Ab chal raha hai: {song['title']}")
    except Exception as e:
        now_playing.pop(chat_id, None)
        await status.edit_text(
            "Voice chat join nahi ho paya. Check karo ki voice chat chalu hai "
            f"aur assistant account group mein hai.\n{e}"
        )


@app.on_message(filters.command("skip") & filters.group)
async def skip(_, message: Message):
    if not await admin_only(message):
        return
    if message.chat.id not in now_playing:
        return await message.reply_text("Abhi kuch nahi chal raha.")
    await play_next(message.chat.id)
    await message.reply_text("Skip kar diya.")


@app.on_message(filters.command("pause") & filters.group)
async def pause(_, message: Message):
    if not await admin_only(message):
        return
    try:
        await calls.pause_stream(message.chat.id)
        await message.reply_text("Pause kar diya.")
    except Exception:
        await message.reply_text("Abhi kuch nahi chal raha.")


@app.on_message(filters.command("resume") & filters.group)
async def resume(_, message: Message):
    if not await admin_only(message):
        return
    try:
        await calls.resume_stream(message.chat.id)
        await message.reply_text("Resume kar diya.")
    except Exception:
        await message.reply_text("Abhi kuch pause nahi hai.")


@app.on_message(filters.command("stop") & filters.group)
async def stop(_, message: Message):
    if not await admin_only(message):
        return
    chat_id = message.chat.id
    queues.pop(chat_id, None)
    now_playing.pop(chat_id, None)
    try:
        await calls.leave_group_call(chat_id)
    except Exception:
        pass
    await message.reply_text("Band kar diya aur queue khali kar diya.")


@app.on_message(filters.command("queue") & filters.group)
async def show_queue(_, message: Message):
    chat_id = message.chat.id
    current = now_playing.get(chat_id)
    if not current:
        return await message.reply_text("Abhi kuch nahi chal raha.")
    lines = [f"Ab chal raha hai: {current['title']}"]
    for i, song in enumerate(queues.get(chat_id, []), start=1):
        lines.append(f"{i}. {song['title']}")
    await message.reply_text("\n".join(lines))


async def main():
    await app.start()
    await assistant.start()
    await calls.start()
    print("Music bot started", flush=True)
    await idle()
    await app.stop()
    await assistant.stop()


loop = asyncio.get_event_loop()
loop.run_until_complete(main())
