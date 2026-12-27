from __future__ import annotations

import asyncio
import contextlib
import json
import os
import signal
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Protocol

import psutil

from dark_factory.providers.isolation import Boundary

PermissionAsk = Callable[[dict[str, Any]], Awaitable[bool]]
"""Asks the owner whether a tool call may run ({"tool_name", "input"}); True allows it."""

EventType = Literal["session", "text", "tool", "usage", "turn_end", "error", "closed"]


@dataclass(frozen=True, slots=True)
class AdapterEvent:
    kind: EventType
    data: dict[str, Any] = field(default_factory=dict)
    tokens_in: int = 0
    tokens_out: int = 0
    tokens_cache: int = 0
    context: int | None = None
    cost_usd: float | None = None


@dataclass(frozen=True, slots=True)
class SessionSpec:
    agent_uuid: str
    cwd: Path
    model: str
    context_md: Path
    dir_runtime: Path
    mcp_servers: dict[str, dict[str, Any]]
    resume_id: str | None = None
    deny_commands: tuple[str, ...] = ()
    boundary: Boundary | None = None
    """What the session may touch; None = no isolation (only the denied commands)."""
    mode: str | None = None
    """The CLI's own permission mode (the chat assistant); None = the team's unattended mode."""
    permission_tool: str | None = None
    """Claude Code: the MCP tool (mcp__<server>__<tool>) that asks the owner before a tool runs."""
    ask: PermissionAsk | None = None
    """ACP CLIs: asks the owner before a tool runs."""


AGENT_VARIABLE = "DARK_FACTORY_AGENT"


def session_env(spec: SessionSpec) -> dict[str, str]:
    """Environment of the provider process: marks it as an agent (the CLI refuses serve/init inside it)."""
    env = {**os.environ, AGENT_VARIABLE: spec.agent_uuid}
    if spec.permission_tool:
        env["MCP_TOOL_TIMEOUT"] = str(24 * 3600 * 1000)  # the permission tool waits for the owner
    return env


class ProviderAdapter(Protocol):
    name: str

    @property
    def session_id(self) -> str | None: ...

    async def start(self, spec: SessionSpec, first_message: str) -> None: ...
    async def send(self, message: str) -> None: ...
    async def interrupt(self, message: str) -> None: ...
    async def stop(self) -> None: ...
    def events(self) -> AsyncIterator[AdapterEvent]: ...


_END = object()


class EventQueue:
    """Queue shared by the adapters: readers push, the supervisor consumes."""

    def __init__(self) -> None:
        self._queue: asyncio.Queue[object] = asyncio.Queue()

    def publish(self, event: AdapterEvent) -> None:
        self._queue.put_nowait(event)

    def close(self) -> None:
        self._queue.put_nowait(_END)

    async def consume(self) -> AsyncIterator[AdapterEvent]:
        while True:
            item = await self._queue.get()
            if item is _END:
                return
            assert isinstance(item, AdapterEvent)
            yield item


async def read_ndjson(stream: asyncio.StreamReader) -> AsyncIterator[dict[str, Any]]:
    while line := await stream.readline():
        text = line.decode(errors="replace").strip()
        if not text:
            continue
        try:
            yield json.loads(text)
        except json.JSONDecodeError:
            yield {"type": "_not_json", "text": text}


async def start_process(
    spec: SessionSpec, *args: str, cwd: Path, env: dict[str, str] | None = None, **kw: Any
) -> asyncio.subprocess.Process:
    """Provider process in its own group (so its children die too), with its pid recorded.
    `env` adds variables to the session's (e.g. a CLI's configuration file). PWD follows `cwd`: OpenCode takes its
    project root from PWD, which would otherwise be the folder where the factory was started."""
    proc = await asyncio.create_subprocess_exec(
        *args,
        cwd=cwd,
        env={**session_env(spec), "PWD": str(cwd), **(env or {})},
        start_new_session=True,
        limit=16 * 1024 * 1024,
        **kw,
    )
    spec.dir_runtime.mkdir(parents=True, exist_ok=True)
    (spec.dir_runtime / "pid").write_text(process_identity(proc.pid), encoding="utf-8")
    return proc


def process_identity(pid: int) -> str:
    """`<pid> <created_at>`: the creation time tells the process apart from another one that reuses the pid."""
    with contextlib.suppress(psutil.Error):
        return f"{pid} {psutil.Process(pid).create_time()}"
    return str(pid)


def _signal_group(proc: asyncio.subprocess.Process, sig: int) -> None:
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(proc.pid, sig)


async def stop_process(proc: asyncio.subprocess.Process | None, wait: float = 5.0) -> None:
    """Stops the process and its whole group: SIGTERM, grace period, SIGKILL. Leftover children die too."""
    if proc is None:
        return
    if proc.returncode is None:
        _signal_group(proc, signal.SIGTERM)
        try:
            await asyncio.wait_for(proc.wait(), wait)
        except TimeoutError:
            _signal_group(proc, signal.SIGKILL)
            await proc.wait()
    _signal_group(proc, signal.SIGKILL)
