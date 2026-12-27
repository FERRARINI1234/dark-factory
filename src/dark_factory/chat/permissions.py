"""Allow/Deny in the chat: the CLI asks before a tool runs and waits for the owner."""

from __future__ import annotations

import asyncio
import json
import secrets
import uuid
from typing import Any

from mcp.server import MCPServer
from mcp.server.mcpserver import Context

from dark_factory.chat.log import ChatLog
from dark_factory.i18n import t
from dark_factory.mcp_server.server import TOKEN_HEADER
from dark_factory.mcp_server.tools import Refusal

SERVER = "dark-factory-assistant"
TOOL = f"mcp__{SERVER}__ask"
"""What Claude Code's --permission-prompt-tool names."""


class UnknownPermission(LookupError):
    """No pending question with this id (already decided, or the session ended)."""


class PermissionBroker:
    """Each question waits for the owner's Allow or Deny in the chat."""

    def __init__(self, log: ChatLog) -> None:
        self.log = log
        self._waiting: dict[str, asyncio.Future[bool]] = {}

    async def ask(self, call: dict[str, Any]) -> bool:
        key = uuid.uuid4().hex[:12]
        answer: asyncio.Future[bool] = asyncio.get_running_loop().create_future()
        self._waiting[key] = answer
        name = str(call.get("tool_name") or "tool")
        self.log.add("permission", str(call.get("title") or name), permission=key, tool=name, input=call.get("input"))
        try:
            return await answer
        finally:
            self._waiting.pop(key, None)

    def decide(self, key: str, allow: bool) -> None:
        answer = self._waiting.get(key)
        if answer is None or answer.done():
            raise UnknownPermission(t("No pending permission {key}.", key=key))
        answer.set_result(allow)
        self.log.add("decided", "allowed" if allow else "denied", permission=key, allow=allow)

    def deny_all(self) -> None:
        """The session ended: whatever was waiting is denied."""
        for key in list(self._waiting):
            self.decide(key, False)

    @property
    def pending(self) -> list[str]:
        return list(self._waiting)


def create_permission_mcp(broker: PermissionBroker, token: str) -> MCPServer:
    """The tool that Claude Code calls (--permission-prompt-tool) before a tool that its mode does not allow."""
    mcp = MCPServer(SERVER, instructions="Asks the factory owner, in the chat, whether a tool may run.")

    @mcp.tool(structured_output=False)
    async def ask(tool_name: str, input: dict[str, Any], ctx: Context, tool_use_id: str | None = None) -> str:
        """Waits for the owner's decision about a tool call."""
        received = (ctx.headers or {}).get(TOKEN_HEADER, "")
        if not secrets.compare_digest(received.encode(), token.encode()):
            raise Refusal(t("Invalid token."))
        if await broker.ask({"tool_name": tool_name, "input": input}):
            return json.dumps({"behavior": "allow", "updatedInput": input})
        return json.dumps({"behavior": "deny", "message": "The factory owner denied this in the chat."})

    return mcp
