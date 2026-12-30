"""What is stopped waiting for the owner: questions, drafts, merges and what broke, in one list."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from dark_factory.api.deps import orchestrator
from dark_factory.domain.models import SpecStatus, TaskStatus
from dark_factory.orchestrator.runtime import Orchestrator

router = APIRouter(prefix="/api")
Orch = Annotated[Orchestrator, Depends(orchestrator)]

CLOSED = (SpecStatus.MERGED, SpecStatus.ARCHIVED)
BUDGET_WARNING = 0.8


def _item(kind: str, key: str, title: str = "", **extra: Any) -> dict[str, Any]:
    return {"kind": kind, "id": f"{kind}:{key}", "title": title, "agent": None, "spec": None, "detail": "", **extra}


def inbox_items(orch: Orchestrator) -> list[dict[str, Any]]:
    """Decisions first, then problems."""
    factory = orch.store.load_factory()
    agents = orch.store.list_agents()
    names = {a.uuid: a.name for a in agents}
    specs = [s for s in orch.store.list_specs() if s.status not in CLOSED]
    items = [
        _item("question", q.id, q.text, agent=q.agent, agent_name=names.get(q.agent, q.agent), spec=q.spec)
        for q in orch.store.list_questions()
        if q.open
    ]
    for s in specs:
        if s.status is SpecStatus.DRAFT:
            writer = s.drafted_by or s.owner
            items.append(_item("draft", s.id, s.title, spec=s.id, agent=writer, agent_name=names.get(writer or "")))
        elif s.status is SpecStatus.AWAITING_OWNER:
            kind = "approval" if factory.approval == "owner" else "host_merge"
            items.append(_item(kind, s.id, s.title, spec=s.id, detail=s.pr.url if s.pr else ""))
    for s in specs:
        if s.budget_blocked:
            items.append(_item("spec_budget", s.id, s.title, spec=s.id))
        items.extend(
            _item(
                "blocked_task",
                f"{s.id}/{task.id}",
                task.title,
                spec=s.id,
                detail=task.blocker or "",
                agent=task.assignee,
                agent_name=names.get(task.assignee or ""),
            )
            for task in orch.store.list_tasks(s.id)
            if task.status is TaskStatus.BLOCKED
        )
    states = orch.telemetry.snapshot()
    items.extend(
        _item("stuck", a.uuid, agent=a.uuid, agent_name=a.name)
        for a in agents
        if states.get(a.uuid, {}).get("status") == "stuck"
    )
    budget, cost = orch.brakes.budget_usd, orch.telemetry.total_cost
    if orch.brakes.paused:
        items.append(_item("paused", "factory", detail=orch.brakes.reason or ""))
    elif budget and cost >= budget * BUDGET_WARNING:
        items.append(_item("budget", "factory", cost_usd=round(cost, 4), budget_usd=budget))
    return items


@router.get("/inbox")
async def inbox(orch: Orch) -> list[dict[str, Any]]:
    return inbox_items(orch)
