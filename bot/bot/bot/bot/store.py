"""Chhota JSON store: group settings (warnings, locks, approved users, rules...)."""
import json
import threading
from pathlib import Path

from .config import DATA_DIR

_FILE: Path = DATA_DIR / "store.json"
_lock = threading.Lock()


def _load() -> dict:
    try:
        return json.loads(_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


_data: dict = _load()


def _save() -> None:
    with _lock:
        tmp = _FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(_data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(_FILE)


def _chat(chat_id: int) -> dict:
    return _data.setdefault("chats", {}).setdefault(str(chat_id), {})


def get(chat_id: int, key: str, default=None):
    return _chat(chat_id).get(key, default)


def put(chat_id: int, key: str, value) -> None:
    _chat(chat_id)[key] = value
    _save()


def chat_count() -> int:
    return len(_data.get("chats", {}))
