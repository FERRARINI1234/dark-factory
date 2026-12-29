from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from dark_factory.domain.models import (
    APPROVAL_MODES,
    DESTINATION_KINDS,
    Agent,
    AssistantSettings,
    BoardItem,
    Checks,
    Destination,
    Factory,
    Message,
    MessageKind,
    Provider,
    PullRequest,
    Question,
    Request,
    RoleCatalog,
    Sandbox,
    Spec,
    SpecStatus,
    Task,
    TaskStatus,
    Validator,
    Verdict,
)
from dark_factory.domain.validators import KINDS
from dark_factory.i18n import t


def _datetime(value: Any) -> datetime:
    return value if isinstance(value, datetime) else datetime.fromisoformat(str(value))


def agent_to_meta(p: Agent) -> dict[str, Any]:
    return {
        "uuid": p.uuid,
        "name": p.name,
        "title": p.title,
        "manager": p.manager,
        "provider": p.provider.value,
        "model": p.model,
        "role": p.role,
        "skills": list(p.skills),
        "mcps": list(p.mcps),
        "context_window_max": p.context_window_max,
        "can_hire": p.can_hire,
        "max_reports": p.max_reports,
        "created_by": p.created_by,
        "active": p.active,
    }


def agent_from_meta(meta: dict[str, Any], about: str = "", personality: str = "") -> Agent:
    return Agent(
        uuid=str(meta["uuid"]),
        name=meta["name"],
        title=meta["title"],
        manager=meta.get("manager"),
        provider=Provider(meta["provider"]),
        model=meta["model"],
        role=meta["role"],
        skills=tuple(meta.get("skills") or ()),
        mcps=tuple(meta.get("mcps") or ()),
        context_window_max=int(meta.get("context_window_max", 120_000)),
        can_hire=bool(meta.get("can_hire", False)),
        max_reports=int(meta.get("max_reports", 5)),
        created_by=meta.get("created_by"),
        active=bool(meta.get("active", True)),
        about=about,
        personality=personality,
    )


def factory_to_meta(f: Factory) -> dict[str, Any]:
    return {
        "name": f.name,
        "target_repo": f.target_repo,
        "base_branch": f.base_branch,
        "host": f.host,
        "supervisor": f.supervisor,
        "curator": f.curator,
        "code_reviewers": list(f.code_reviewers),
        "qa": list(f.qa),
        "reviewers": list(f.reviewers),
        "approval": f.approval,
        "qa_command": f.qa_command,
        "role_catalogs": [{"provider": c.provider.value, "path": c.path} for c in f.role_catalogs],
        "external_knowledge": list(f.external_knowledge),
        "compaction_pct": f.compaction_pct,
        "max_parallel": f.max_parallel,
        "budget_usd": f.budget_usd,
        "budget_per_spec_usd": f.budget_per_spec_usd,
        "prices_usd_per_mtok": f.prices_usd_per_mtok,
        "available_mcps": f.available_mcps,
        "available_skills": list(f.available_skills),
        "sandbox": {
            "deny": list(f.sandbox.deny),
            "deny_read": list(f.sandbox.deny_read),
            "readable": list(f.sandbox.readable),
        },
        "notifications": [{"kind": d.kind, "url_env": d.url_env, "events": list(d.events)} for d in f.notifications],
        "isolation": f.isolation,
        "turn_timeout_s": f.turn_timeout_s,
        "provider_retries": list(f.provider_retries),
        "memory_max_lines": f.memory_max_lines,
        "idle_max_hours": f.idle_max_hours,
        "language": f.language,
        "removed_agents": dict(f.removed_agents),
        "assistant": {"provider": f.assistant.provider, "model": f.assistant.model, "mode": f.assistant.mode},
        "checks": None
        if f.checks is None
        else {
            "command": f.checks.command,
            "timeout_s": f.checks.timeout_s,
            "integration": f.checks.integration,
            "merge": f.checks.merge,
            **({"env": list(f.checks.env)} if f.checks.env else {}),
        },
    }


def _checks(raw: Any) -> Checks | None:
    if not isinstance(raw, dict) or not raw.get("command"):
        return None
    return Checks(
        command=str(raw["command"]),
        timeout_s=int(raw.get("timeout_s", 600)),
        integration=bool(raw.get("integration", True)),
        merge=bool(raw.get("merge", True)),
        env=tuple(str(v) for v in raw.get("env") or ()),
    )


def _choice(value: Any, field_name: str, options: tuple[str, ...]) -> str:
    if value not in options:
        raise ValueError(
            t(
                "{field_name}: invalid value {value!r} (use {options})",
                field_name=field_name,
                value=value,
                options=", ".join(options),
            )
        )
    return str(value)


def _destination(raw: Any) -> Destination:
    if not isinstance(raw, dict) or raw.get("kind") not in DESTINATION_KINDS or not raw.get("url_env"):
        raise ValueError(
            t(
                "notifications: each destination needs a kind ({destination_kinds}) and url_env; got {raw!r}",
                destination_kinds=", ".join(DESTINATION_KINDS),
                raw=raw,
            )
        )
    return Destination(raw["kind"], str(raw["url_env"]), tuple(raw.get("events") or ()))


def _sandbox(raw: Any) -> Sandbox:
    if not isinstance(raw, dict):
        return Sandbox()
    deny = tuple(str(c).strip() for c in raw["deny"] or () if str(c).strip()) if "deny" in raw else Sandbox().deny
    deny_read = tuple(str(c).strip() for c in raw.get("deny_read") or () if str(c).strip())
    readable = tuple(str(c).strip() for c in raw.get("readable") or () if str(c).strip())
    return Sandbox(deny=deny, deny_read=deny_read, readable=readable)


def factory_from_meta(root: Path, meta: dict[str, Any], description: str = "") -> Factory:
    return Factory(
        root=root,
        name=meta["name"],
        target_repo=meta["target_repo"],
        base_branch=meta.get("base_branch", "main"),
        host=meta.get("host", "auto"),
        supervisor=meta.get("supervisor"),
        curator=meta.get("curator"),
        code_reviewers=_group(meta.get("code_reviewers")),
        qa=_group(meta.get("qa")),
        reviewers=_group(meta.get("reviewers", meta.get("reviewer"))),
        approval=_choice(meta.get("approval", "auto"), "approval", APPROVAL_MODES),
        qa_command=meta.get("qa_command"),
        role_catalogs=tuple(RoleCatalog(Provider(c["provider"]), c["path"]) for c in meta.get("role_catalogs") or ()),
        external_knowledge=tuple(meta.get("external_knowledge") or ()),
        compaction_pct=int(meta.get("compaction_pct", 80)),
        max_parallel=int(meta.get("max_parallel", 6)),
        budget_usd=meta.get("budget_usd"),
        budget_per_spec_usd=_optional_float(meta.get("budget_per_spec_usd")),
        prices_usd_per_mtok=dict(meta.get("prices_usd_per_mtok") or {}),
        available_mcps=dict(meta.get("available_mcps") or {}),
        available_skills=tuple(meta.get("available_skills") or ()),
        checks=_checks(meta.get("checks")),
        sandbox=_sandbox(meta.get("sandbox")),
        notifications=tuple(_destination(d) for d in meta.get("notifications") or ()),
        isolation=_isolation(meta.get("isolation", "rules")),
        turn_timeout_s=int(meta.get("turn_timeout_s", 1800)),
        provider_retries=tuple(float(x) for x in meta.get("provider_retries", (10, 60, 300))),
        memory_max_lines=int(meta.get("memory_max_lines", 200)),
        idle_max_hours=_optional_float(meta.get("idle_max_hours", 4)),
        language=str(meta.get("language") or "en"),
        description=description,
        removed_agents={str(k): str(v) for k, v in (meta.get("removed_agents") or {}).items()},
        assistant=AssistantSettings(**{k: str(v) for k, v in (meta.get("assistant") or {}).items() if v}),
    )


def spec_to_meta(s: Spec) -> dict[str, Any]:
    return {
        "id": s.id,
        "title": s.title,
        "status": s.status.value,
        "supervisor": s.supervisor,
        "owner": s.owner,
        "created_at": s.created_at.isoformat(),
        "branch": s.branch,
        "pr": {"url": s.pr.url, "status": s.pr.status},
        "cost_usd": round(s.cost_usd, 6),
        "tokens": s.tokens,
        "extra_budget_usd": s.extra_budget_usd,
        "budget_blocked": s.budget_blocked,
        "issue": s.issue,
        "code_reviewers": validators_to_meta(s.code_reviewers),
        "qa": validators_to_meta(s.qa),
        "reviewers": validators_to_meta(s.reviewers),
        **({"no_qa": True} if s.no_qa else {}),
        **({"drafted_by": s.drafted_by} if s.drafted_by else {}),
    }


def spec_from_meta(meta: dict[str, Any], folder: str, body: str) -> Spec:
    pr = meta.get("pr") or {}
    return Spec(
        id=meta["id"],
        title=meta["title"],
        status=SpecStatus(meta["status"]),
        supervisor=meta.get("supervisor"),
        owner=meta.get("owner"),
        created_at=_datetime(meta["created_at"]),
        folder=folder,
        pr=PullRequest(url=pr.get("url"), status=pr.get("status")),
        cost_usd=float(meta.get("cost_usd", 0.0)),
        tokens=int(meta.get("tokens", 0)),
        body=body,
        extra_budget_usd=float(meta.get("extra_budget_usd", 0.0)),
        budget_blocked=bool(meta.get("budget_blocked", False)),
        issue=_optional_text(meta.get("issue")),
        code_reviewers=validators_from_meta(meta.get("code_reviewers")),
        qa=validators_from_meta(meta.get("qa")),
        reviewers=validators_from_meta(meta.get("reviewers")),
        no_qa=bool(meta.get("no_qa", False)),
        drafted_by=meta.get("drafted_by"),
    )


def task_to_meta(t: Task) -> dict[str, Any]:
    return {
        "id": t.id,
        "spec": t.spec,
        "title": t.title,
        "assignee": t.assignee,
        "reviewer": t.reviewer,
        "created_by": t.created_by,
        "depends_on": list(t.depends_on),
        "awaiting_review": t.awaiting_review,
        "blocker": t.blocker,
        "commit": t.commit,
        "system": t.system,
        **({"without_changes": True} if t.without_changes else {}),
        **({"code_review": validators_to_meta(t.code_review)} if t.code_review else {}),
    }


def task_from_meta(meta: dict[str, Any], status: TaskStatus, body: str) -> Task:
    return Task(
        id=meta["id"],
        spec=meta["spec"],
        title=meta["title"],
        status=status,
        assignee=meta.get("assignee"),
        reviewer=meta.get("reviewer"),
        created_by=meta.get("created_by"),
        depends_on=tuple(meta.get("depends_on") or ()),
        awaiting_review=bool(meta.get("awaiting_review", False)),
        blocker=meta.get("blocker"),
        commit=meta.get("commit"),
        body=body,
        system=meta.get("system"),
        without_changes=bool(meta.get("without_changes", False)),
        code_review=validators_from_meta(meta.get("code_review")),
    )


def message_to_dict(m: Message) -> dict[str, Any]:
    return {
        "id": m.id,
        "sender": m.sender,
        "recipient": m.recipient,
        "kind": m.kind.value,
        "text": m.text,
        "created_at": m.created_at.isoformat(),
        "urgent": m.urgent,
        "spec": m.spec,
        "task": m.task,
    }


def message_from_dict(d: dict[str, Any]) -> Message:
    return Message(
        id=d["id"],
        sender=d["sender"],
        recipient=d["recipient"],
        kind=MessageKind(d["kind"]),
        text=d["text"],
        created_at=_datetime(d["created_at"]),
        urgent=bool(d.get("urgent", False)),
        spec=d.get("spec"),
        task=d.get("task"),
    )


def question_to_meta(q: Question) -> dict[str, Any]:
    return {
        "id": q.id,
        "agent": q.agent,
        "spec": q.spec,
        "created_at": q.created_at.isoformat(),
        "answered_at": q.answered_at.isoformat() if q.answered_at else None,
    }


def question_from_meta(meta: dict[str, Any], body: str) -> Question:
    """The body holds the question, then the answer after a `## Answer` heading."""
    text, _, answer = body.partition(ANSWER_HEADING)
    answered_at = meta.get("answered_at")
    return Question(
        id=str(meta["id"]),
        agent=str(meta["agent"]),
        text=text.strip(),
        created_at=_datetime(meta["created_at"]),
        spec=meta.get("spec") or None,
        answer=answer.strip() if answered_at else None,
        answered_at=_datetime(answered_at) if answered_at else None,
    )


def question_body(q: Question) -> str:
    return q.text if q.answer is None else f"{q.text}\n\n{ANSWER_HEADING}\n\n{q.answer}"


ANSWER_HEADING = "## Answer"


def request_to_meta(d: Request) -> dict[str, Any]:
    return {
        "title": d.title,
        "priority": d.priority,
        "source": d.source,
        "created_at": d.created_at.isoformat(),
        "spec": d.spec,
        "issue": d.issue,
        **{kind: [{"agent": a, "focus": f} for a, f in getattr(d, kind)] for kind in KINDS if getattr(d, kind)},
        **({"no_qa": True} if d.no_qa else {}),
        **({"generic": True} if d.generic else {}),
        **({"assignee": d.assignee} if d.assignee else {}),
        **({"writer": d.writer} if d.writer else {}),
    }


def request_from_meta(file: str, meta: dict[str, Any], text: str) -> Request:
    return Request(
        file=file,
        title=meta.get("title") or Path(file).stem,
        text=text,
        source=meta.get("source", "file"),
        created_at=_datetime(meta["created_at"]) if meta.get("created_at") else datetime.now().astimezone(),
        priority=meta.get("priority", "normal"),
        spec=meta.get("spec"),
        issue=_optional_text(meta.get("issue")),
        code_reviewers=_choices(meta.get("code_reviewers")),
        qa=_choices(meta.get("qa")),
        reviewers=_choices(meta.get("reviewers")),
        no_qa=bool(meta.get("no_qa", False)),
        generic=bool(meta.get("generic", False)),
        assignee=_optional_text(meta.get("assignee")),
        writer=_optional_text(meta.get("writer")),
    )


def validators_to_meta(validators: tuple[Validator, ...]) -> list[dict[str, str]]:
    return [{"agent": v.agent, "focus": v.focus, "verdict": v.verdict.value} for v in validators]


def validators_from_meta(raw: Any) -> tuple[Validator, ...]:
    return tuple(
        Validator(str(v["agent"]), str(v.get("focus") or ""), Verdict(v.get("verdict", "waiting")))
        for v in raw or ()
        if isinstance(v, dict) and v.get("agent")
    )


def _group(raw: Any) -> tuple[str, ...]:
    """A factory group: the 0.8 format had a single id (`qa: <id>`, `reviewer: <id>`)."""
    if not raw:
        return ()
    items = [raw] if isinstance(raw, str) else list(raw)
    return tuple(dict.fromkeys(str(a) for a in items if a))


def _choices(raw: Any) -> tuple[tuple[str, str], ...]:
    return tuple(
        (str(c["agent"]), str(c.get("focus") or "")) for c in raw or () if isinstance(c, dict) and c.get("agent")
    )


def _optional_text(value: Any) -> str | None:
    return None if value in (None, "") else str(value)


def _optional_float(value: Any) -> float | None:
    return None if value is None else float(value)


def _isolation(value: Any) -> str:
    level = str(value or "rules").strip().lower()
    if level not in ("none", "rules", "sandbox"):
        raise ValueError(t("invalid isolation '{value}': use none, rules or sandbox", value=value))
    return level


def board_item_to_meta(item: BoardItem) -> dict[str, Any]:
    return {
        "id": item.id,
        "kind": item.kind,
        "title": item.title,
        "status": item.status.value,
        "assignee": item.assignee,
        "epic": item.epic,
        "spec": item.spec,
        "blocker": item.blocker,
        "created_by": item.created_by,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
    }


def board_item_from_meta(meta: dict[str, Any], body: str) -> BoardItem:
    updated = meta.get("updated_at")
    return BoardItem(
        id=str(meta["id"]),
        kind=str(meta["kind"]),
        title=str(meta["title"]),
        status=TaskStatus(meta.get("status", "todo")),
        body=body.strip(),
        assignee=meta.get("assignee"),
        epic=meta.get("epic"),
        spec=meta.get("spec"),
        blocker=meta.get("blocker"),
        created_by=meta.get("created_by"),
        updated_at=_datetime(updated) if updated else None,
    )
