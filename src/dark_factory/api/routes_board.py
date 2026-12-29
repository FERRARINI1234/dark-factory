"""Task board: the tasks of the open specs and the items that are not spec tasks (cards and epics). The flow changes
a task's status; the owner and the agents change the items."""

from __future__ import annotations

import asyncio
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from dark_factory.admin.board import read_board, task_card
from dark_factory.admin.board_items import OWNER, BoardItems
from dark_factory.admin.service import InvalidManagement
from dark_factory.api.deps import orchestrator
from dark_factory.i18n import t
from dark_factory.orchestrator.runtime import Orchestrator
from dark_factory.store.factory_store import NotFound, now
from dark_factory.telemetry.timeline import Timeline, describe

router = APIRouter(prefix="/api")
Orch = Annotated[Orchestrator, Depends(orchestrator)]


@router.get("/board")
async def board(orch: Orch) -> dict[str, Any]:
    """Every task of the open specs, by status, with time in the column, running checks and what is stalled."""
    running = orch.running_checks.now()  # copied on the event loop; reading the files goes to a thread
    board = await asyncio.to_thread(read_board, orch.store, running, now(), orch.in_turn())
    return board.as_dict()


class BoardItemCreate(BaseModel):
    kind: str = "card"
    title: str
    body: str = ""
    status: str = "todo"
    assignee: str | None = None
    epic: str | None = None
    spec: str | None = None


class BoardItemUpdate(BaseModel):
    title: str | None = None
    body: str | None = None
    status: str | None = None
    assignee: str | None = None
    epic: str | None = None
    spec: str | None = None
    blocker: str | None = None


@router.post("/board/items", status_code=201)
async def create_board_item(orch: Orch, d: BoardItemCreate) -> dict[str, Any]:
    service = BoardItems(orch.store, orch.mailbox, orch.events)
    item = _refusing(lambda: service.create(OWNER, d.kind, d.title, d.body, d.status, d.assignee, d.epic, d.spec))
    return {"id": item.id}


@router.put("/board/items/{item_id}")
async def update_board_item(orch: Orch, item_id: str, d: BoardItemUpdate) -> dict[str, Any]:
    """Only the fields sent change; an empty string clears assignee, epic, spec or blocker."""
    changes = {k: ("" if v is None else v) for k, v in d.model_dump(exclude_unset=True).items()}
    service = BoardItems(orch.store, orch.mailbox, orch.events)
    item = _refusing(lambda: service.update(OWNER, item_id, changes))
    return {"id": item.id, "status": item.status.value}


def _refusing(action: Any) -> Any:
    try:
        return action()
    except InvalidManagement as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/specs/{spec_id}/tasks/{task_id}")
async def task(orch: Orch, spec_id: str, task_id: str) -> dict[str, Any]:
    """One task for the board drawer: the card, the body and its history on the timeline."""
    spec_id, task_id = spec_id.upper(), task_id.upper()
    try:
        orch.store.get_spec(spec_id)
        item = orch.store.get_task(spec_id, task_id)
    except NotFound as exc:
        raise HTTPException(
            404, t("task {spec_id}/{task_id} does not exist", spec_id=spec_id, task_id=task_id)
        ) from exc
    card = await asyncio.to_thread(task_card, orch.store, orch.running_checks.now(), item, now(), orch.in_turn())
    names = {p.uuid: p.name for p in orch.store.list_agents()}
    events = sorted(
        (ev for ev in Timeline(orch.store.runtime).of_spec(spec_id) if ev.get("task") == task_id),
        key=lambda e: e["at"],
    )
    return {
        **card.as_dict(),
        "body": item.body,
        "depends_on": list(item.depends_on),
        "commit": item.commit,
        "events": [{"at": ev["at"], "kind": ev["kind"], "text": describe(ev, names)} for ev in events],
    }
