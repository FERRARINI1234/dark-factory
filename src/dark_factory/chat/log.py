"""The chat's history, kept out of git like the agents' conversations."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from dark_factory.orchestrator.events import EventBus
from dark_factory.store.factory_store import now


class ChatLog:
    """`.runtime/chat/conversation.jsonl`. Each entry: id, at, kind, text and, for an agent, its uuid. Kinds:
    owner, assistant, tool, error, agent, notice, question, answered, permission, decided."""

    def __init__(self, folder: Path, events: EventBus) -> None:
        self.folder = folder
        self.file = folder / "conversation.jsonl"
        self.events = events

    def add(self, kind: str, text: str = "", agent: str | None = None, **data: Any) -> dict[str, Any]:
        entry: dict[str, Any] = {"id": uuid.uuid4().hex[:12], "at": now().isoformat(), "kind": kind, "text": text}
        if agent:
            entry["agent"] = agent
        if data:
            entry["data"] = data
        self.folder.mkdir(parents=True, exist_ok=True)
        with self.file.open("a", encoding="utf-8") as out:
            out.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
        self.events.publish("chat", entry=entry)
        return entry

    def read(self, limit: int = 400) -> list[dict[str, Any]]:
        if not self.file.exists():
            return []
        lines = self.file.read_text(encoding="utf-8").splitlines()[-limit:]
        return [json.loads(line) for line in lines if line.strip()]
