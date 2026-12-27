"""Factory overview as text: what is happening right now, for the admin MCP and the CLI."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from dark_factory.domain.models import Spec, SpecStatus, TaskStatus, Verdict
from dark_factory.i18n import t
from dark_factory.orchestrator.idle import has_open_task
from dark_factory.orchestrator.session_state import SessionStates
from dark_factory.providers.isolation import IsolationLevel, effective_level
from dark_factory.store.factory_store import FactoryStore
from dark_factory.telemetry.status_words import agent_state, pr_status, spec_status, task_status
from dark_factory.telemetry.timeline import timeline_text

CLOSED = {SpecStatus.MERGED}


@dataclass(frozen=True, slots=True)
class Live:
    """What only the serve knows. When it is not running, the overview comes from the files alone."""

    paused: bool = False
    reason: str | None = None
    total_cost_usd: float = 0.0
    agents: dict[str, dict[str, Any]] = field(default_factory=dict)


def overview(store: FactoryStore, live: Live | None = None, all_specs: bool = False) -> str:
    f = store.load_factory()
    lines = [
        f"# {f.name}",
        t("Target repository: {repo} (base {base})", repo=f.target_repo, base=f.base_branch),
    ]
    if live is None:
        lines.append(t("Situation: not running (start it with `dark-factory serve`)"))
    else:
        situation = t("paused ({reason})", reason=live.reason) if live.paused else t("running")
        limit_usd = " · " + t("no budget")
        if f.budget_usd:
            limit_usd = " " + t("of US$ {amount} (budget)", amount=f"{f.budget_usd:.2f}")
        lines.append(
            t(
                "Situation: {situation} · spent US$ {spent}{limit}",
                situation=situation,
                spent=f"{live.total_cost_usd:.2f}",
                limit=limit_usd,
            )
        )

    specs = store.list_specs()
    doing: dict[str, str] = {}
    for s in specs:
        for task in store.list_tasks(s.id):
            if task.status is TaskStatus.DOING and task.assignee:
                doing[task.assignee] = f"{s.id}/{task.id} {task.title}"

    stuck_items = SessionStates(store.runtime).stuck_items()
    level = IsolationLevel(store.load_committed_factory().isolation)
    lines.append("\n## " + t("Team"))
    names = {p.uuid: p.name for p in store.list_agents()}
    for p in store.list_agents():
        if not p.active:
            continue
        state = (live.agents.get(p.uuid, {}) if live else {}).get("status") or "idle"
        awaiting = state == "idle" and not has_open_task(store, p.uuid)
        state = t("awaiting orders") if awaiting else agent_state(state)
        if p.uuid in stuck_items:
            state = t("STUCK: {reason}", reason=stuck_items[p.uuid] or t("no response"))
        manager = " · " + t("manager {name}", name=names.get(p.manager, "—")) if p.manager else ""
        isolation = t("isolation {level}", level=effective_level(level, p.provider.value).value)
        lines.append(
            f"- {p.name} ({p.title}{manager}) · {p.provider.value}/{p.model} · {state}"
            f" · {doing.get(p.uuid, t('no task'))} · {isolation}"
        )

    visible = [s for s in specs if all_specs or s.status not in CLOSED]
    lines.append("\n## " + (t("Specs") if all_specs else t("Open specs")))
    if not visible:
        lines.append("- " + t("none"))
    for s in visible:
        lines.append(_spec_line(store, s, names))
    pending_ones = store.pending_requests()
    if pending_ones:
        lines.append(
            "\n"
            + t(
                "{count} request(s) waiting for the Supervisor: {titles}",
                count=len(pending_ones),
                titles=", ".join(d.title for d in pending_ones),
            )
        )
    questions = [q for q in store.list_questions() if q.open]
    if questions:
        lines.append("\n## " + t("Questions for you") + " (answer_question)")
        lines.extend(
            "- " + t("{id} from {agent}: {message}", id=q.id, agent=names.get(q.agent, q.agent), message=q.text)
            for q in questions
        )
    return "\n".join(lines)


def _spec_line(store: FactoryStore, s: Spec, names: dict[str, str]) -> str:
    count = Counter(task.status.value for task in store.list_tasks(s.id))
    tasks = " ".join(f"{task_status(st)} {count[st]}" for st in ("todo", "doing", "blocked", "done") if count[st])
    pr = ""
    if s.pr.status:
        pr = " · " + t("PR {status}", status=pr_status(s.pr.status)) + (f" {s.pr.url}" if s.pr.url else "")
    budget = " · " + t("BLOCKED BY THE BUDGET (dark-factory spec raise-budget)") if s.budget_blocked else ""
    waiting = [
        f"{label} {', '.join(names.get(v.agent, v.agent) for v in validators if v.verdict is Verdict.PENDING)}"
        for label, validators in ((t("QA"), s.qa), (t("PR review"), s.reviewers))
        if any(v.verdict is Verdict.PENDING for v in validators)
    ]
    pending = " · " + t("waiting on {who}", who="; ".join(waiting)) if waiting else ""
    return f"- {s.id} {s.title} · {spec_status(s.status.value)} · {tasks or t('no tasks')}{pr}{pending}{budget}"


def spec_detail(store: FactoryStore, spec_id: str) -> str:
    s = store.get_spec(spec_id)
    names = {p.uuid: p.name for p in store.list_agents()}
    lines = [_spec_line(store, s, names).removeprefix("- "), ""]
    for task in store.list_tasks(s.id):
        extra = " · " + t("blocker: {blocker}", blocker=task.blocker) if task.blocker else ""
        extra += " · " + t("awaiting review") if task.awaiting_review else ""
        extra += " · " + t("commit {sha}", sha=task.commit[:8]) if task.commit else ""
        who = names.get(task.assignee or "", "—")
        lines.append(f"- {task.id} [{task_status(task.status.value)}] {task.title} · {who}{extra}")
    return "\n".join(lines)


def timeline(store: FactoryStore, spec_id: str) -> str:
    store.get_spec(spec_id)
    names = {p.uuid: p.name for p in store.list_agents()}
    return "## " + t("Timeline of {spec}", spec=spec_id) + "\n" + timeline_text(store.runtime, spec_id, names)
