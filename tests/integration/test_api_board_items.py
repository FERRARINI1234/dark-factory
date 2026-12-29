"""Board items that are not spec tasks: the owner's panel and the tools an agent calls."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest

from dark_factory.api.app import create_app
from dark_factory.store.factory_store import FactoryStore
from tests.support.orchestration import BuildScene, Scene, echo
from tests.support.team import SOFIA


@pytest.fixture
def scene(cloned_factory: FactoryStore, build_scene: BuildScene) -> Scene:
    return build_scene(cloned_factory, default=echo)


@pytest.fixture
async def api(scene: Scene) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=create_app(scene.orch))
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
        yield c


def _cards(board: dict[str, Any], status: str) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = next(col["cards"] for col in board["columns"] if col["status"] == status)
    return cards


async def test_a_card_without_a_spec_shows_on_the_board(api: httpx.AsyncClient) -> None:
    created = await api.post("/api/board/items", json={"kind": "card", "title": "Cliente sem acesso"})
    assert created.status_code == 201
    card = _cards((await api.get("/api/board")).json(), "todo")[0]
    assert (card["task"], card["spec"], card["kind"], card["title"]) == (
        created.json()["id"],
        None,
        "card",
        "Cliente sem acesso",
    )


async def test_a_card_joins_an_epic_and_moves_between_columns(api: httpx.AsyncClient) -> None:
    epic = (await api.post("/api/board/items", json={"kind": "epic", "title": "Migração"})).json()["id"]
    card = (await api.post("/api/board/items", json={"kind": "card", "title": "Ajustar DNS", "epic": epic})).json()[
        "id"
    ]
    assert (await api.put(f"/api/board/items/{card}", json={"status": "doing"})).json() == {
        "id": card,
        "status": "doing",
    }
    board = (await api.get("/api/board")).json()
    assert [(c["task"], c["epic"]) for c in _cards(board, "doing")] == [(card, epic)]
    await api.put(f"/api/board/items/{card}", json={"epic": ""})
    assert _cards((await api.get("/api/board")).json(), "doing")[0]["epic"] is None


async def test_the_board_refuses_what_it_cannot_store(api: httpx.AsyncClient) -> None:
    assert (await api.post("/api/board/items", json={"kind": "task", "title": "x"})).status_code == 422
    assert (
        await api.post("/api/board/items", json={"kind": "card", "title": "x", "status": "pronto"})
    ).status_code == 422
    assert (
        await api.post("/api/board/items", json={"kind": "card", "title": "x", "spec": "SPEC-999"})
    ).status_code == 422
    assert (
        await api.post("/api/board/items", json={"kind": "card", "title": "x", "assignee": "ghost"})
    ).status_code == 422
    card = (await api.post("/api/board/items", json={"kind": "card", "title": "x"})).json()["id"]
    assert (await api.put(f"/api/board/items/{card}", json={"epic": card})).status_code == 422  # not an epic


async def test_an_agent_creates_moves_and_lists_items_through_its_tools(scene: Scene) -> None:
    tools = scene.orch.tools
    sofia = scene.orch.store.get_agent(SOFIA)
    tools.board_create(sofia, "card", "Pedido de suporte", "", "todo", None, None, "Sofia")
    listed = tools.board_list(sofia, None, None)
    assert "Pedido de suporte" in listed and "Sofia" in listed
    item = scene.orch.store.list_board_items()[0]
    assert tools.board_update(sofia, item.id, {"status": "done"}) == f"{item.id} is done."
    assert scene.orch.store.get_board_item(item.id).status.value == "done"
