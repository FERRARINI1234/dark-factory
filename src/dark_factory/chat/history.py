"""The chat's conversations: the current one and the ones put aside, each with its own assistant session."""

from __future__ import annotations

import json
import re
import secrets
import shutil
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from dark_factory.chat.log import ChatLog
from dark_factory.orchestrator.events import EventBus
from dark_factory.store.factory_store import now

CURRENT = "current"
FILES = ("conversation.jsonl", "state.json")
"""What makes a conversation: its entries and the assistant session it resumes."""
_ID = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{4}$")


class UnknownConversation(LookupError):
    pass


class ChatHistory:
    """The current conversation lives in `.runtime/chat/`; the others in `.runtime/chat/archive/<id>/`. Starting,
    opening or deleting one first closes the assistant's process, so the next message resumes the right session."""

    def __init__(self, log: ChatLog, stop: Callable[[], Awaitable[None]], events: EventBus) -> None:
        self.folder = log.folder
        self.archive = log.folder / "archive"
        self.stop = stop
        self.events = events

    def conversations(self) -> list[dict[str, Any]]:
        """The current conversation first, then the others, most recent first."""
        shelved = (
            [_summary(d, d.name) for d in self.archive.iterdir() if _ID.match(d.name)] if self.archive.exists() else []
        )
        current = [_summary(self.folder, CURRENT)]
        return [c for c in current if c["count"]] + sorted(
            (c for c in shelved if c["count"]), key=lambda c: c["at"], reverse=True
        )

    async def start(self) -> None:
        """A new, empty conversation; the current one is kept in the history."""
        await self.stop()
        self._shelve()
        self._changed()

    async def open(self, conversation: str) -> None:
        source = self._shelved(conversation)
        await self.stop()
        self._shelve()
        for name in FILES:
            if (source / name).exists():
                (source / name).replace(self.folder / name)
        shutil.rmtree(source)
        self._changed()

    async def delete(self, conversation: str) -> None:
        if conversation == CURRENT:
            await self.stop()
            for name in FILES:
                (self.folder / name).unlink(missing_ok=True)
        else:
            shutil.rmtree(self._shelved(conversation))
        self._changed()

    def _shelved(self, conversation: str) -> Path:
        folder = self.archive / conversation
        if not _ID.match(conversation) or not folder.is_dir():
            raise UnknownConversation(conversation)
        return folder

    def _shelve(self) -> None:
        if not (self.folder / FILES[0]).exists():
            (self.folder / FILES[1]).unlink(missing_ok=True)
            return
        target = self.archive / f"{now():%Y%m%d-%H%M%S}-{secrets.token_hex(2)}"
        target.mkdir(parents=True)
        for name in FILES:
            if (self.folder / name).exists():
                (self.folder / name).replace(target / name)

    def _changed(self) -> None:
        self.events.publish("chat", conversation="changed")


def _summary(folder: Path, conversation: str) -> dict[str, Any]:
    """Title (the owner's first message), when it started and last changed, and how many entries it has."""
    file = folder / FILES[0]
    lines = [line for line in file.read_text(encoding="utf-8").splitlines() if line.strip()] if file.exists() else []
    if not lines:
        return {"id": conversation, "title": "", "started": None, "at": "", "count": 0}
    entries = [json.loads(line) for line in lines]
    first_owner = next((e["text"] for e in entries if e.get("kind") == "owner"), "")
    title = " ".join(first_owner.split())[:90]
    return {
        "id": conversation,
        "title": title,
        "started": entries[0].get("at"),
        "at": entries[-1].get("at", ""),
        "count": len(entries),
    }
