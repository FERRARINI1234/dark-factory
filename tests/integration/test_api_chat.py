"""Chat API and the MCP tool that Claude Code calls to ask the owner before a tool runs."""

from __future__ import annotations

import asyncio
import json

import httpx

from dark_factory.admin.factories import token_admin
from dark_factory.admin.mcp_admin import create_admin_mcp
from dark_factory.api.app import create_app, with_mcp
from dark_factory.mcp_server.server import create_mcp_server
from dark_factory.store.factory_store import FactoryStore
from tests.support.orchestration import BuildScene, echo
from tests.support.server import call_tool, running_server


async def test_chat_api_settings_and_unknown_permission(cloned_factory: FactoryStore, build_scene: BuildScene) -> None:
    scene = build_scene(cloned_factory, default=echo)
    transport = httpx.ASGITransport(app=create_app(scene.orch))
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as api:
        state = (await api.get("/api/chat")).json()
        assert state["entries"] == [] and state["assistant"]["provider"] == "claude"
        assert "bypassPermissions" in state["assistant"]["modes"]["claude"]
        bad = await api.put("/api/assistant", json={"provider": "cursor", "model": "m", "mode": "acceptEdits"})
        assert bad.status_code == 422
        good = await api.put("/api/assistant", json={"provider": "cursor", "model": "composer", "mode": "plan"})
        assert good.json()["mode"] == "plan" and scene.orch.store.load_factory().assistant.provider == "cursor"
        assert (await api.post("/api/chat/permissions/nope", json={"allow": True})).status_code == 409
        assert (await api.post("/api/chat", json={"text": "  "})).status_code == 422


async def test_the_permission_tool_waits_for_the_owner(cloned_factory: FactoryStore, build_scene: BuildScene) -> None:
    orch = build_scene(cloned_factory, default=echo).orch
    token = token_admin()
    asgi = with_mcp(orch, create_mcp_server(orch.tools, orch.tokens), create_admin_mcp(orch, token), admin_token=token)
    servers = orch.assistant.servers
    assert servers["dark-factory-admin"]["url"].endswith(f"/admin/{token}")
    secret = servers["dark-factory-assistant"]["url"].rsplit("/", 1)[1]
    async with running_server(asgi) as root:
        error, text = await call_tool(f"{root}/assistant/wrong", "ask", tool_name="Write", input={})
        assert error and "Invalid" in text
        call = asyncio.create_task(
            call_tool(f"{root}/assistant/{secret}", "ask", tool_name="Write", input={"file_path": "a.py"})
        )
        while not orch.permissions.pending:
            await asyncio.sleep(0.02)
        orch.permissions.decide(orch.permissions.pending[0], True)
        error, text = await call
        assert not error and json.loads(text) == {"behavior": "allow", "updatedInput": {"file_path": "a.py"}}
        denied = asyncio.create_task(call_tool(f"{root}/assistant/{secret}", "ask", tool_name="Bash", input={}))
        while not orch.permissions.pending:
            await asyncio.sleep(0.02)
        orch.permissions.decide(orch.permissions.pending[0], False)
        assert json.loads((await denied)[1])["behavior"] == "deny"


async def test_the_panel_gets_the_languages_and_each_catalog(
    cloned_factory: FactoryStore, build_scene: BuildScene
) -> None:
    scene = build_scene(cloned_factory, default=echo)
    transport = httpx.ASGITransport(app=create_app(scene.orch))
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as api:
        info = (await api.get("/api/i18n")).json()
        assert info["languages"] == ["en", "pt-BR"] and info["default"] in info["languages"]
        assert (await api.get("/api/i18n/pt-BR")).json()["{spec} ({title}) started."] == "{spec} ({title}) começou."
        assert (await api.get("/api/i18n/xx")).status_code == 404
