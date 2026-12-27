"""The single conversation: the owner's messages, the assistant's answers, replies of the agents mentioned with
@Name, the agents' questions and short notices of what happens in the factory."""

from __future__ import annotations

import asyncio
import re
import uuid
from collections.abc import Callable, Coroutine
from typing import Any

from dark_factory.chat.assistant import Assistant
from dark_factory.chat.log import ChatLog
from dark_factory.domain.models import Agent, Message, MessageKind
from dark_factory.i18n import mark, t
from dark_factory.orchestrator.events import Event
from dark_factory.store.factory_store import FactoryStore, NotFound, now

MergeDecision = Callable[[str, bool, list[str]], Coroutine[Any, Any, object]]

SPEC_NOTICES = {
    "pr_open": mark("{spec} ({title}): pull request opened."),
    "merged": mark("{spec} ({title}) was merged."),
    "stuck": mark("{spec} ({title}) is stuck."),
    "awaiting_policy": mark("{spec} ({title}) was approved, but the host held the merge back: merge it there."),
}


class ChatRoom:
    def __init__(
        self,
        store: FactoryStore,
        log: ChatLog,
        assistant: Assistant,
        deliver: Callable[[Message], None],
        decide_merge: MergeDecision,
    ) -> None:
        self.store = store
        self.log = log
        self.assistant = assistant
        self.deliver = deliver
        self.decide_merge = decide_merge
        self.following: set[str] = set()
        """Agents mentioned whose turn has not ended yet: their answers go to the main stream."""
        self._decisions: set[asyncio.Task[object]] = set()

    async def post(self, text: str) -> dict[str, Any]:
        """A message from the owner: to the agents it mentions or, without mentions, to the assistant."""
        if not text.strip():
            raise ValueError(t("Write something."))
        mentioned = self.mentioned(text)
        entry = self.log.add("owner", text, to=[a.uuid for a in mentioned])
        for agent in mentioned:
            self.following.add(agent.uuid)
            self.deliver(Message(str(uuid.uuid4()), "owner", agent.uuid, MessageKind.MESSAGE, text, now()))
        if not mentioned:
            await self.assistant.say(text)
        return entry

    def mentioned(self, text: str) -> list[Agent]:
        """Active agents named with @Name (any case; longer names first, so @Ana Paula is not @Ana)."""
        found: list[Agent] = []
        rest = text
        for agent in sorted((a for a in self.store.list_agents() if a.active), key=lambda a: len(a.name), reverse=True):
            pattern = re.compile(rf"@{re.escape(agent.name)}(?![\w-])", re.IGNORECASE)
            if pattern.search(rest):
                found.append(agent)
                rest = pattern.sub(" ", rest)
        return found

    # ---------- what happens in the factory ----------
    def listen(self, ev: Event) -> None:
        handler = getattr(self, f"_on_{ev.kind}", None)
        if handler is not None:
            handler(ev.data)

    def _on_trace(self, d: dict[str, Any]) -> None:
        if d.get("agent") in self.following and d.get("event") == "text":
            text = str((d.get("data") or {}).get("text", "")).strip()
            if text:
                self.log.add("agent", text, agent=d["agent"])

    def _on_agent(self, d: dict[str, Any]) -> None:
        if d.get("turn_end"):
            self.following.discard(d.get("agent", ""))
        if d.get("status") == "stuck":
            values = {"agent": self._name(d.get("agent")), "reason": d.get("reason", "")}
            self._notice("stuck", mark("{agent} is stuck: {reason}"), values, agent=d.get("agent"))

    def _on_question(self, d: dict[str, Any]) -> None:
        if d.get("open"):
            self.log.add(
                "question", str(d.get("text", "")), agent=d.get("agent"), question=d.get("question"), spec=d.get("spec")
            )
        else:
            self.log.add("answered", "", question=d.get("question"))

    def _on_request(self, d: dict[str, Any]) -> None:
        values = {"title": d.get("title"), "source": d.get("source"), "agent": self._name(d.get("to"))}
        self._notice("request", mark('Request "{title}" ({source}) went to {agent}.'), values)

    def _on_spec(self, d: dict[str, Any]) -> None:
        spec_id, status, action = str(d.get("spec")), d.get("status"), d.get("action")
        values = {"spec": spec_id, "title": self._title(spec_id)}
        if action is None and status == "draft":
            values |= {"writer": self._name(d.get("by")), "owner": self._name(d.get("owner"))}
            text = mark("Draft {spec} ({title}) by {writer} for {owner}: start it or ask for changes.")
            self._notice("draft", text, values, spec=spec_id)
        elif action == "revised":
            text = mark("Draft {spec} ({title}) was revised: start it or ask for changes.")
            self._notice("draft", text, values, spec=spec_id)
        elif action == "started":
            self._notice("spec", mark("{spec} ({title}) started."), values, spec=spec_id)
        elif action is None and status == "in_progress" and d.get("by"):
            values["agent"] = self._name(d.get("by"))
            self._notice("spec", mark("{agent} opened {spec} ({title})."), values, spec=spec_id)
        elif status in SPEC_NOTICES and action is None:
            self._notice(str(status), SPEC_NOTICES[str(status)], values, spec=spec_id, pr=d.get("pr"))

    def _on_task(self, d: dict[str, Any]) -> None:
        if d.get("action") == "integrated":
            values = {"spec": d.get("spec"), "task": d.get("task")}
            self._notice("task", mark("{spec} {task} was delivered."), values, spec=d.get("spec"), task=d.get("task"))

    def _on_stuck(self, d: dict[str, Any]) -> None:
        values = {"spec": d.get("spec"), "task": d.get("task") or "", "reason": d.get("reason")}
        self._notice("blocked", mark("{spec} {task} is blocked: {reason}"), values, spec=d.get("spec"))

    def _on_budget(self, d: dict[str, Any]) -> None:
        if d.get("reached"):
            text = mark("{spec} reached its budget (US$ {budget}); raise it to go on.")
            self._notice("budget", text, {"spec": d.get("spec"), "budget": d.get("budget_usd")}, spec=d.get("spec"))

    def _on_approval(self, d: dict[str, Any]) -> None:
        spec_id = str(d.get("spec"))
        if d.get("decision") != "awaiting_owner":
            text = (
                mark("{spec}: merge approved.") if d.get("decision") == "approve" else mark("{spec}: merge rejected.")
            )
            self._notice("decided", text, {"spec": spec_id}, spec=spec_id)
            return
        values = {"spec": spec_id, "title": self._title(spec_id)}
        if self.assistant.unattended and not self.store.load_factory().reviewers:
            text = mark(
                "{spec} ({title}) has no PR reviewer; approved automatically (the assistant runs without asking)."
            )
            self._notice("auto", text, values, spec=spec_id)
            task: asyncio.Task[object] = asyncio.get_running_loop().create_task(self.decide_merge(spec_id, True, []))
            self._decisions.add(task)
            task.add_done_callback(self._decisions.discard)
            return
        values["reasons"] = "; ".join(str(r) for r in d.get("reasons") or [])
        self._notice(
            "awaiting_owner", mark("{spec} ({title}) waits for your approval to merge. {reasons}"), values, spec=spec_id
        )

    def _notice(self, event: str, template: str, values: dict[str, Any], **data: Any) -> None:
        """The text is kept in English; `tpl` and `vals` let the panel show it in the owner's language."""
        text = template.format(**values).strip()
        extra = {k: v for k, v in data.items() if v is not None}
        self.log.add("notice", text, event=event, tpl=template, vals=values, **extra)

    def _name(self, ref: object) -> str:
        if not ref:
            return "nobody"
        try:
            return self.store.get_agent(str(ref)).name
        except NotFound:
            return self.store.load_factory().removed_agents.get(str(ref), str(ref))

    def _title(self, spec_id: str) -> str:
        try:
            return self.store.get_spec(spec_id).title
        except NotFound:
            return spec_id
