"""The chat assistant's permission modes in each CLI; the team's sessions keep running unattended."""

from __future__ import annotations

import asyncio
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from dark_factory.providers.antigravity import AntigravityAdapter
from dark_factory.providers.base import session_env
from dark_factory.providers.claude import ClaudeAdapter
from dark_factory.providers.cursor import CursorAdapter
from dark_factory.providers.modes import MODES, valid_mode
from dark_factory.providers.opencode import OpenCodeAdapter
from tests.support.session import session_spec


def _after(args: list[str], flag: str) -> str:
    return args[args.index(flag) + 1]


def test_claude_uses_the_chosen_mode_and_the_permission_tool(tmp_path: Path) -> None:
    team = ClaudeAdapter().arguments(session_spec(tmp_path), "mcp.json")
    assert _after(team, "--permission-mode") == "bypassPermissions" and "--permission-prompt-tool" not in team
    spec = replace(session_spec(tmp_path), mode="manual", permission_tool="mcp__srv__ask")
    args = ClaudeAdapter().arguments(spec, "mcp.json")
    assert _after(args, "--permission-mode") == "manual" and _after(args, "--permission-prompt-tool") == "mcp__srv__ask"
    assert int(session_env(spec)["MCP_TOOL_TIMEOUT"]) >= 3600 * 1000


def test_cursor_and_opencode_map_their_own_modes(tmp_path: Path) -> None:
    base = session_spec(tmp_path)
    assert "--force" in CursorAdapter().arguments(base, "hi")
    plan = CursorAdapter().arguments(replace(base, mode="plan"), "hi")
    assert _after(plan, "--mode") == "plan" and "--force" not in plan
    assert "--force" not in CursorAdapter().arguments(replace(base, mode="default"), "hi")
    assert "--dangerously-skip-permissions" in OpenCodeAdapter().arguments(replace(base, mode="build"), "hi")
    planning = OpenCodeAdapter().arguments(replace(base, mode="plan"), "hi")
    assert _after(planning, "--agent") == "plan" and "--dangerously-skip-permissions" not in planning


def test_only_the_modes_of_each_cli_are_accepted() -> None:
    assert valid_mode("claude", "acceptEdits") == "acceptEdits"
    with pytest.raises(ValueError, match="has no mode"):
        valid_mode("cursor", "acceptEdits")
    assert all(modes for modes in MODES.values())


async def test_antigravity_asks_the_owner_before_a_tool_but_a_denied_command_never_reaches_them(
    tmp_path: Path,
) -> None:
    asked: list[dict[str, Any]] = []

    async def owner(call: dict[str, Any]) -> bool:
        asked.append(call)
        await asyncio.sleep(0)
        return bool(call["tool_name"] != "rm")

    adapter = AntigravityAdapter()
    adapter._spec = replace(session_spec(tmp_path, deny_commands=("git push",)), mode="default", ask=owner)
    options = [{"optionId": "yes", "kind": "allow_once"}, {"optionId": "no", "kind": "reject_once"}]

    def request(call: dict[str, Any]) -> dict[str, Any]:
        return {"toolCall": call, "options": options}

    allowed = await adapter._on_request("session/request_permission", request({"name": "edit", "rawInput": {}}))
    assert allowed == {"outcome": {"outcome": "selected", "optionId": "yes"}}
    refused = await adapter._on_request("session/request_permission", request({"name": "rm", "rawInput": {}}))
    assert refused == {"outcome": {"outcome": "selected", "optionId": "no"}}
    push = {"kind": "execute", "name": "run", "rawInput": {"command": "git push origin main"}}
    pushed = await adapter._on_request("session/request_permission", request(push))
    assert pushed == {"outcome": {"outcome": "selected", "optionId": "no"}}
    assert [c["tool_name"] for c in asked] == ["edit", "rm"]
