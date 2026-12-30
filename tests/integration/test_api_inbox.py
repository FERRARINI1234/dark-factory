"""/api/inbox: what is stopped waiting for the owner, decisions first."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Any

import httpx

from dark_factory.api.app import create_app
from dark_factory.domain.models import Spec, SpecStatus, Task, TaskStatus
from dark_factory.store.factory_store import FactoryStore
from tests.support.orchestration import BuildScene, Scene, echo
from tests.support.team import DIEGO, SOFIA


def _spec(spec_id: str, title: str, status: SpecStatus, **extra: Any) -> Spec:
    return Spec(spec_id, title, status, SOFIA, SOFIA, datetime(2026, 12, 30).astimezone(), f"{spec_id}-x", **extra)


async def _inbox(scene: Scene) -> list[dict[str, Any]]:
    transport = httpx.ASGITransport(app=create_app(scene.orch))
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as api:
        found: list[dict[str, Any]] = (await api.get("/api/inbox")).json()
        return found


async def test_nothing_waits_in_a_quiet_factory(cloned_factory: FactoryStore, build_scene: BuildScene) -> None:
    assert await _inbox(build_scene(cloned_factory, default=echo)) == []


async def test_decisions_come_before_problems(cloned_factory: FactoryStore, build_scene: BuildScene) -> None:
    cloned_factory.save_factory(replace(cloned_factory.load_factory(), approval="owner"))
    scene = build_scene(cloned_factory, default=echo)
    store = scene.orch.store
    store.save_spec(_spec("SPEC-1", "A draft", SpecStatus.DRAFT, drafted_by=DIEGO))
    store.save_spec(_spec("SPEC-2", "To merge", SpecStatus.AWAITING_OWNER))
    store.save_spec(_spec("SPEC-3", "Stopped", SpecStatus.IN_PROGRESS, budget_blocked=True))
    store.save_spec(_spec("SPEC-4", "Done", SpecStatus.MERGED, budget_blocked=True))
    store.save_task(Task("T-01", "SPEC-3", "Broken", TaskStatus.BLOCKED, assignee=DIEGO, blocker="no access"))
    scene.orch.tools.ask_owner(store.get_agent(SOFIA), "Which table?")
    scene.orch.pause()

    items = await _inbox(scene)

    assert [i["kind"] for i in items] == ["question", "draft", "approval", "spec_budget", "blocked_task", "paused"]
    question, draft, _, _, blocked, _ = items
    assert question["title"] == "Which table?" and question["agent_name"] == "Sofia"
    assert draft["agent_name"] == "Diego"
    assert blocked["detail"] == "no access" and blocked["spec"] == "SPEC-3"
    assert len({i["id"] for i in items}) == len(items)


async def test_a_merge_done_on_the_host_is_not_approved_here(
    cloned_factory: FactoryStore, build_scene: BuildScene
) -> None:
    store = cloned_factory
    store.save_factory(replace(store.load_factory(), approval="host"))
    store.save_spec(_spec("SPEC-1", "To merge", SpecStatus.AWAITING_OWNER))
    scene = build_scene(store, default=echo)

    assert [i["kind"] for i in await _inbox(scene)] == ["host_merge"]
