"""Metrics per agent, per model and per provider, summed from the spans and the specs' timelines.

Everything comes from files in `.runtime`: it works with the factory offline.
- Executor: completed (integrated) tasks and returns (by the checks or by the reviewer).
- Reviewer: decisions made and how many were approvals (task integrated or PR approved).
- Spending: cost, tokens and turn time; cost and time per task divide that spending by the completed tasks.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from dark_factory.domain.models import Agent
from dark_factory.i18n import t
from dark_factory.store import jsonl_io
from dark_factory.telemetry.timeline import Timeline

GROUPINGS = ("agent", "model", "provider")


@dataclass
class Line:
    key: str
    completed: int = 0
    returns: int = 0
    decisions: int = 0
    approvals: int = 0
    cost_usd: float = 0.0
    tokens: int = 0
    seconds: float = 0.0

    @property
    def cost_per_task(self) -> float | None:
        return self.cost_usd / self.completed if self.completed else None

    @property
    def minutes_per_task(self) -> float | None:
        return self.seconds / 60 / self.completed if self.completed else None

    @property
    def approval_rate(self) -> float | None:
        return self.approvals / self.decisions if self.decisions else None

    def as_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "completed": self.completed,
            "returns": self.returns,
            "decisions": self.decisions,
            "approvals": self.approvals,
            "approval_rate": self.approval_rate,
            "cost_usd": round(self.cost_usd, 6),
            "cost_per_task": self.cost_per_task,
            "minutes_per_task": self.minutes_per_task,
            "tokens": self.tokens,
            "seconds": round(self.seconds, 1),
        }


def interval(text: str | None, now: datetime | None = None) -> datetime | None:
    """`7d`, `24h` or `30m` become the cutoff instant; empty means since the beginning."""
    if not text:
        return None
    units = {"d": "days", "h": "hours", "m": "minutes"}
    number, unit = text[:-1], text[-1:].lower()
    if unit not in units or not number.isdigit():
        raise ValueError(f"invalid interval: {text!r} (use 7d, 24h or 30m)")
    return (now or datetime.now().astimezone()) - timedelta(**{units[unit]: int(number)})


class Metrics:
    def __init__(self, runtime: Path, agents: Iterable[Agent]) -> None:
        self.runtime = runtime
        self.agents = {p.uuid: p for p in agents}
        self._by: dict[str, dict[str, Line]] = {a: {} for a in GROUPINGS}
        self._last_model: dict[tuple[str, str], tuple[str, str]] = {}

    def compute(self, since: datetime | None = None) -> dict[str, list[dict[str, Any]]]:
        self._by = {a: {} for a in GROUPINGS}
        self._last_model = {}
        for span in self._spans():
            if _after(span, since):
                self._add_span(span)
        for event in Timeline(self.runtime).all_items():
            if _after(event, since):
                self._add_event(event)
        return {
            a: [line.as_dict() for line in sorted(group.values(), key=lambda x: x.key)] for a, group in self._by.items()
        }

    def _spans(self) -> Iterable[dict[str, Any]]:
        folder = self.runtime / "traces"
        for file in sorted(folder.glob("*.jsonl")) if folder.exists() else []:
            yield from jsonl_io.read(file)

    def _keys(self, uuid: str, model: str | None = None, provider: str | None = None) -> dict[str, str]:
        agent = self.agents.get(uuid)
        return {
            "agent": agent.name if agent else uuid[:8],
            "model": model or (agent.model if agent else "?"),
            "provider": provider or (agent.provider.value if agent else "?"),
        }

    def _lines(self, keys: dict[str, str]) -> list[Line]:
        return [self._by[a].setdefault(keys[a], Line(keys[a])) for a in GROUPINGS]

    def _add_span(self, span: dict[str, Any]) -> None:
        if span.get("task"):
            self._last_model[(span["agent"], span["task"])] = (span.get("model", ""), span.get("provider", ""))
        for line in self._lines(self._keys(span["agent"], span.get("model"), span.get("provider"))):
            line.cost_usd += float(span.get("cost_usd", 0.0))
            line.tokens += int(span.get("tokens_in", 0)) + int(span.get("tokens_out", 0))
            line.seconds += float(span.get("duration_s", 0.0))

    def _of_task(self, uuid: str, task: str | None) -> dict[str, str]:
        """The model the agent used on the task (the one of its last turn there), or the current one."""
        model, provider = self._last_model.get((uuid, task or ""), ("", ""))
        return self._keys(uuid, model or None, provider or None)

    def _add_event(self, ev: dict[str, Any]) -> None:
        action, executor, by = ev.get("action"), ev.get("assignee"), ev.get("by")
        if ev["kind"] == "task" and action in ("integrated", "returned") and executor:
            for line in self._lines(self._of_task(executor, ev.get("task"))):
                if action == "integrated":
                    line.completed += 1
                else:
                    line.returns += 1
            if by and by in self.agents:
                self._decision(by, approved_by=action == "integrated")
        elif ev["kind"] == "review" and ev.get("reviewer"):
            self._decision(ev["reviewer"], approved_by=ev.get("decision") == "approve")

    def _decision(self, reviewer: str, approved_by: bool) -> None:
        for line in self._lines(self._keys(reviewer)):
            line.decisions += 1
            line.approvals += int(approved_by)


def _after(record: dict[str, Any], since: datetime | None) -> bool:
    return since is None or datetime.fromisoformat(record["at"]) >= since


def table(lines: list[dict[str, Any]], title: str) -> str:
    """Text for the CLI and MCP: one line per key, with the numbers that matter."""

    def f(value: float | None, fmt: str) -> str:
        return "—" if value is None else format(value, fmt)

    heads = [t("done"), t("ret."), t("appr."), t("cost US$"), t("US$/task"), t("min/task"), t("tokens")]
    w = [max(width, len(head)) for width, head in zip((7, 7, 9, 11, 11, 11, 10), heads, strict=True)]
    output = [
        "## " + t("By {grouping}", grouping=_grouping_name(title)),
        f"{'':<22}" + "".join(f"{head:>{width}}" for head, width in zip(heads, w, strict=True)),
    ]
    for x in lines:
        approval = f"{x['approvals']}/{x['decisions']}" if x["decisions"] else "—"
        cells = (
            f"{x['completed']}",
            f"{x['returns']}",
            approval,
            f"{x['cost_usd']:.4f}",
            f(x["cost_per_task"], ".4f"),
            f(x["minutes_per_task"], ".1f"),
            f"{x['tokens']}",
        )
        output.append(
            f"{x['key'][:21]:<22}" + "".join(f"{cell:>{width}}" for cell, width in zip(cells, w, strict=True))
        )
    return "\n".join(output)


def _grouping_name(grouping: str) -> str:
    return {"agent": t("agent"), "model": t("model"), "provider": t("provider")}.get(grouping, grouping)


def report(metrics: dict[str, list[dict[str, Any]]]) -> str:
    return "\n\n".join(table(metrics[a], a) for a in GROUPINGS)
