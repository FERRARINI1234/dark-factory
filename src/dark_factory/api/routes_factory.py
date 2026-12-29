from __future__ import annotations

from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from dark_factory.admin.service import AdminService, InvalidManagement
from dark_factory.admin.validator_choice import RequestedValidators, parse_entries
from dark_factory.api.deps import orchestrator
from dark_factory.domain.models import Priority
from dark_factory.i18n import t
from dark_factory.orchestrator.budget import InvalidBudget
from dark_factory.orchestrator.runtime import Orchestrator
from dark_factory.orchestrator.spec_flow import InvalidDecision
from dark_factory.store.codec import spec_to_meta, task_to_meta
from dark_factory.store.factory_store import NotFound
from dark_factory.store.frontmatter_io import read_md
from dark_factory.telemetry.metrics import Metrics, interval
from dark_factory.telemetry.pricing import suggested_models
from dark_factory.telemetry.timeline import line_with_cost

router = APIRouter(prefix="/api")
Orch = Annotated[Orchestrator, Depends(orchestrator)]
HIDDEN = {".git", ".runtime", "repo", "__pycache__"}


class NewRequest(BaseModel):
    title: str
    text: str
    priority: Priority = Priority.NORMAL
    code_reviewers: list[str] = []
    qa: list[str] = []
    reviewers: list[str] = []
    """Each 'Name: focus'."""
    no_qa: bool = False
    generic: bool = False
    to: str | None = None
    """Agent who takes it; empty means the Supervisor."""
    writer: str | None = None


class DraftDecision(BaseModel):
    start: bool
    changes: str = ""


@router.get("/factory")
async def factory(orch: Orch) -> dict[str, Any]:
    f = orch.store.load_factory()
    return {
        "name": f.name,
        "description": f.description,
        "target_repo": f.target_repo,
        "base_branch": f.base_branch,
        "supervisor": f.supervisor,
        "curator": f.curator,
        "removed_agents": dict(f.removed_agents),
        "code_reviewers": list(f.code_reviewers),
        "qa": list(f.qa),
        "reviewers": list(f.reviewers),
        "approval": f.approval,
        "qa_command": f.qa_command,
        "max_parallel": f.max_parallel,
        "budget_usd": orch.brakes.budget_usd,
        "paused": orch.brakes.paused,
        "reason": orch.brakes.reason,
        "total_cost_usd": round(orch.telemetry.total_cost, 4),
        "available_skills": list(f.available_skills),
        "available_mcps": sorted(f.available_mcps),
        "suggested_models": suggested_models(f.prices_usd_per_mtok),
    }


@router.get("/specs/{spec_id}/timeline")
async def timeline(orch: Orch, spec_id: str) -> list[dict[str, Any]]:
    """The spec's events in order, with the cumulative cost up to each one."""
    try:
        orch.store.get_spec(spec_id.upper())
    except NotFound as exc:
        raise HTTPException(404, t("spec {spec_id} does not exist", spec_id=spec_id)) from exc
    return line_with_cost(orch.store.runtime, spec_id.upper())


class OwnerDecision(BaseModel):
    approve: bool
    reasons: list[str] = []


@router.post("/specs/{spec_id}/approval")
async def approval(orch: Orch, spec_id: str, d: OwnerDecision) -> dict[str, Any]:
    """`owner` approval mode: approve (merge) or reject (each reason becomes a task)."""
    try:
        orch.store.get_spec(spec_id.upper())
        created_items = await orch.flow.after_owner_decision(spec_id.upper(), d.approve, d.reasons)
    except NotFound as exc:
        raise HTTPException(404, t("spec {spec_id} does not exist", spec_id=spec_id)) from exc
    except InvalidDecision as exc:
        raise HTTPException(409, str(exc)) from exc
    return {"status": orch.store.get_spec(spec_id.upper()).status.value, "tasks": created_items}


class BudgetRaise(BaseModel):
    more_usd: float


@router.post("/specs/{spec_id}/raise-budget")
async def raise_budget(orch: Orch, spec_id: str, d: BudgetRaise) -> dict[str, Any]:
    """Adds to the spec's budget; below the new budget, the spec moves again."""
    try:
        limit_usd = orch.budget.raise_budget(spec_id.upper(), d.more_usd)
    except NotFound as exc:
        raise HTTPException(404, t("spec {spec_id} does not exist", spec_id=spec_id)) from exc
    except InvalidBudget as exc:
        raise HTTPException(409, str(exc)) from exc
    spec = orch.store.get_spec(spec_id.upper())
    return {"budget_usd": limit_usd, "budget_blocked": spec.budget_blocked}


@router.get("/metrics")
async def metrics(orch: Orch, since: str | None = None) -> dict[str, list[dict[str, Any]]]:
    """By agent, model and provider; `since` like 7d, 24h or 30m."""
    try:
        cut_off = interval(since)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return Metrics(orch.store.runtime, orch.store.list_agents()).compute(cut_off)


class ValidatorGroup(BaseModel):
    members: list[str]


@router.put("/factory/validators/{kind}")
async def set_validators(orch: Orch, kind: str, g: ValidatorGroup) -> dict[str, list[str]]:
    try:
        group = AdminService(orch.store).set_validator_group(kind, g.members)
    except InvalidManagement as exc:
        raise HTTPException(400, str(exc)) from exc
    orch.events.publish("factory", validators=kind)
    return {kind: list(group)}


@router.post("/pause")
async def pause(orch: Orch) -> dict[str, bool]:
    orch.pause()
    return {"paused": True}


@router.post("/resume")
async def resume(orch: Orch) -> dict[str, bool]:
    orch.resume()
    return {"paused": False}


@router.post("/requests", status_code=201)
async def new_request(orch: Orch, d: NewRequest) -> dict[str, Any]:
    validators = RequestedValidators(
        tuple(parse_entries(d.code_reviewers)),
        tuple(parse_entries(d.qa)),
        tuple(parse_entries(d.reviewers)),
        d.no_qa,
        d.generic,
    )
    try:
        request = AdminService(orch.store).submit_request(
            d.title,
            d.text,
            source="ui",
            priority=d.priority.value,
            validators=validators,
            assignee=d.to or None,
            writer=d.writer or None,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    delivered = orch.intake.deliver_pending()
    return {"file": request.file, "delivered": delivered}


@router.post("/specs/{spec_id}/draft")
async def draft_decision(orch: Orch, spec_id: str, d: DraftDecision) -> dict[str, str]:
    """The owner starts a draft written by a spec writer, or asks for changes."""
    try:
        spec = orch.drafts.start(spec_id) if d.start else orch.drafts.send_back(spec_id, d.changes)
    except NotFound as exc:
        raise HTTPException(404, t("spec not found")) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"spec": spec.id, "status": spec.status.value}


@router.get("/specs")
async def specs(orch: Orch) -> list[dict[str, Any]]:
    output = []
    for s in orch.store.list_specs():
        tasks = orch.store.list_tasks(s.id)
        output.append(
            {
                **spec_to_meta(s),
                "tasks": [{**task_to_meta(t), "status": t.status.value, "body": t.body} for t in tasks],
            }
        )
    return output


def _inside(root: Path, relative: str) -> Path:
    target = (root / relative).resolve()
    if not target.is_relative_to(root.resolve()):
        raise HTTPException(400, t("path outside the factory"))
    return target


def _tree(folder: Path, root: Path, depth: int) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for p in sorted(folder.iterdir(), key=lambda x: (x.is_file(), x.name)):
        if p.name in HIDDEN or p.name == ".gitkeep":
            continue
        item: dict[str, Any] = {"name": p.name, "path": str(p.relative_to(root)), "folder": p.is_dir()}
        if p.is_dir() and p.parent.name == "agents" and (p / "AGENT.md").exists():
            item["label"] = str(read_md(p / "AGENT.md")[0].get("name") or p.name)
        if p.is_dir() and depth > 0:
            item["children"] = _tree(p, root, depth - 1)
        items.append(item)
    return items


@router.get("/files")
async def files(orch: Orch, path: str = "", depth: int = 3) -> list[dict[str, Any]]:
    root = orch.store.root
    return _tree(_inside(root, path), root, min(depth, 6))


@router.get("/file")
async def file(orch: Orch, path: str) -> dict[str, str]:
    target = _inside(orch.store.root, path)
    if not target.is_file() or target.suffix not in {".md", ".jsonl", ".json", ".yaml", ".yml", ".txt"}:
        raise HTTPException(404, t("file not found or not a viewable type"))
    return {"path": path, "content": target.read_text(encoding="utf-8")}
