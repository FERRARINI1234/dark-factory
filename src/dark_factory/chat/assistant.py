"""The assistant: a real session of the CLI the owner chose, in the factory's folder, with the admin MCP."""

from __future__ import annotations

import asyncio
import contextlib
import json
from collections.abc import Callable
from dataclasses import replace
from importlib import resources
from pathlib import Path
from typing import Any

from dark_factory.admin.connect import integrations_folder
from dark_factory.chat.log import ChatLog
from dark_factory.chat.permissions import TOOL, PermissionBroker
from dark_factory.domain.models import AssistantSettings
from dark_factory.i18n import language as panel_language
from dark_factory.i18n import t
from dark_factory.orchestrator.events import EventBus
from dark_factory.prompting.compose import language_name
from dark_factory.providers.base import AdapterEvent, ProviderAdapter, SessionSpec
from dark_factory.providers.modes import ASKS, MODES, UNATTENDED, valid_mode
from dark_factory.store.factory_store import FactoryStore

ASSISTANT = "assistant"
"""The assistant's id in the session environment (it is not an agent of the team)."""

SKILLS = ("dark-factory-operate", "dark-factory-team", "dark-factory-setup", "dark-factory-diagnose")


def assistant_context(language: str) -> str:
    """The assistant's prompt, followed by the factory's own skills (how to operate, build the team, set up and
    diagnose)."""
    prompt = resources.files("dark_factory.prompting").joinpath("templates", "assistant.md").read_text("utf-8")
    name = language_name(language)
    parts = [
        prompt.rstrip(),
        f"## Language\nAlways answer the owner in {name}, whatever language the factory's files, the tool results "
        f"or these instructions are in. Write in {name} also what you post in the chat for the owner.",
    ]
    for name in SKILLS:
        file = integrations_folder() / "skills" / name / "SKILL.md"
        if file.exists():
            text = file.read_text(encoding="utf-8")
            parts.append(text.split("---", 2)[2].strip() if text.startswith("---") else text.strip())
    return "\n\n".join(parts) + "\n"


class Assistant:
    """Starts on the owner's first message and resumes its session (same provider) after a restart. A change of
    provider, model or mode closes the process; the next message opens it again with the new settings."""

    def __init__(
        self,
        store: FactoryStore,
        log: ChatLog,
        broker: PermissionBroker,
        events: EventBus,
        create_adapter: Callable[[str], ProviderAdapter],
    ) -> None:
        self.store = store
        self.log = log
        self.broker = broker
        self.events = events
        self.create_adapter = create_adapter
        self.folder = log.folder
        self.servers: dict[str, dict[str, Any]] = {}
        self._adapter: ProviderAdapter | None = None
        self._reader: asyncio.Task[None] | None = None
        self._language: str | None = None
        self.busy = False

    def connect(self, admin_url: str, permission_url: str | None) -> None:
        """MCPs of the session, known once the server is listening."""
        self.servers = {"dark-factory-admin": {"type": "http", "url": admin_url}}
        if permission_url:
            self.servers["dark-factory-assistant"] = {"type": "http", "url": permission_url}

    @property
    def settings(self) -> AssistantSettings:
        return self.store.load_factory().assistant

    @property
    def unattended(self) -> bool:
        s = self.settings
        return UNATTENDED.get(s.provider) == s.mode

    def describe(self) -> dict[str, Any]:
        s = self.settings
        return {
            "provider": s.provider,
            "model": s.model,
            "mode": s.mode,
            "modes": {p: list(m) for p, m in MODES.items()},
            "asks": s.provider in ASKS,
            "busy": self.busy,
            "running": self._adapter is not None,
        }

    async def configure(self, provider: str, model: str, mode: str) -> AssistantSettings:
        if provider not in MODES:
            raise ValueError(
                t("Unknown CLI '{provider}' (one of: {modes}).", provider=provider, modes=", ".join(MODES))
            )
        if not model.strip():
            raise ValueError(t("Say which model the assistant uses."))
        chosen = AssistantSettings(provider, model.strip(), valid_mode(provider, mode))
        f = self.store.load_factory()
        self.store.save_factory(replace(f, assistant=chosen))
        self.store.commit(f"assistant: {chosen.provider} {chosen.model} ({chosen.mode})")
        await self.stop()
        self.events.publish("assistant", **self.describe())
        return chosen

    async def say(self, text: str) -> None:
        """The session answers in the language of the panel that sent the message (the factory's otherwise); a
        change of language restarts the process on the same session with the new instruction."""
        language = panel_language.get() or self.store.load_factory().language
        if self._adapter is not None and language != self._language:
            await self.stop()
        self._set_busy(True)
        if self._adapter is None:
            await self._start(text, language)
        else:
            await self._adapter.send(text)

    async def stop(self) -> None:
        self.broker.deny_all()
        adapter, self._adapter = self._adapter, None
        if adapter is not None:
            await adapter.stop()
        if self._reader is not None:
            self._reader.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await self._reader
            self._reader = None
        self._set_busy(False)

    @property
    def _state_file(self) -> Path:
        return self.folder / "state.json"

    def _resume_id(self, provider: str) -> str | None:
        if not self._state_file.exists():
            return None
        state = json.loads(self._state_file.read_text(encoding="utf-8"))
        return state.get("session_id") if state.get("provider") == provider else None

    async def _start(self, first_message: str, language: str) -> None:
        s = self.settings
        context = self.folder / "context.md"
        self.folder.mkdir(parents=True, exist_ok=True)
        context.write_text(assistant_context(language), encoding="utf-8")
        self._language = language
        asks = s.mode != UNATTENDED.get(s.provider)
        spec = SessionSpec(
            agent_uuid=ASSISTANT,
            cwd=self.store.root,
            model=s.model,
            context_md=context,
            dir_runtime=self.folder / "session",
            mcp_servers=self.servers,
            resume_id=self._resume_id(s.provider),
            mode=s.mode,
            permission_tool=TOOL
            if asks and s.provider == "claude" and "dark-factory-assistant" in self.servers
            else None,
            ask=self.broker.ask if asks and s.provider == "antigravity" else None,
        )
        adapter = self.create_adapter(s.provider)
        self._adapter = adapter
        self._reader = asyncio.create_task(self._consume(adapter, s.provider))
        try:
            await adapter.start(spec, first_message)
        except Exception as exc:
            self.log.add("error", f"The {s.provider} CLI did not start: {exc}")
            await self.stop()

    async def _consume(self, adapter: ProviderAdapter, provider: str) -> None:
        async for ev in adapter.events():
            self._handle(ev, provider)
            if ev.kind == "closed":
                break
        if self._adapter is adapter:
            self._adapter = None
            self._set_busy(False)

    def _handle(self, ev: AdapterEvent, provider: str) -> None:
        if ev.kind == "session" and ev.data.get("session_id"):
            self.folder.mkdir(parents=True, exist_ok=True)
            state = {"provider": provider, "session_id": ev.data["session_id"]}
            self._state_file.write_text(json.dumps(state), encoding="utf-8")
        elif ev.kind == "text" and str(ev.data.get("text", "")).strip():
            self.log.add("assistant", str(ev.data["text"]))
        elif ev.kind == "tool":
            self.log.add("tool", str(ev.data.get("name", "tool")), input=ev.data.get("input"))
        elif ev.kind == "error":
            self.log.add("error", str(ev.data.get("message") or ev.data.get("stderr") or "error")[-1500:])
        elif ev.kind == "turn_end":
            self._set_busy(False, cost_usd=ev.cost_usd)

    def _set_busy(self, busy: bool, **data: Any) -> None:
        self.busy = busy
        self.events.publish("assistant", busy=busy, **data)
