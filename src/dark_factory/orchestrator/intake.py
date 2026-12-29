from __future__ import annotations

import uuid

from dark_factory.domain.models import Message, MessageKind, Request
from dark_factory.knowledge.graph import Knowledge
from dark_factory.knowledge.history import empty_knowledge, empty_knowledge_warning
from dark_factory.mcp_server.tools import Mail
from dark_factory.orchestrator.events import EventBus
from dark_factory.store.factory_store import FactoryStore, now


def validators_section(d: Request) -> str:
    """What the owner said about who validates the spec, for the agent that creates it."""
    lines = [
        f"- {label}: " + "; ".join(f"{name} (focus: {focus})" if focus else name for name, focus in getattr(d, kind))
        for kind, label in (("code_reviewers", "Code review"), ("qa", "QA"), ("reviewers", "PR review"))
        if getattr(d, kind)
    ]
    if d.no_qa:
        lines.append("- QA: none (no_qa=true)")
    if d.generic:
        lines.append("- Use the generic validator wherever none is named (generic=true)")
    if not lines:
        return (
            "\n\nThe owner did not say who validates this spec. If the factory has validators, ask them with ask_owner "
            "before create_spec and recommend the code reviewer, the QA (or no QA) and the PR reviewer, each with a "
            "focus; if it has none, create the spec without validators."
        )
    return "\n\nValidators requested by the owner (pass them to create_spec):\n" + "\n".join(lines)


class Intake:
    """Delivers the requests in requests/inbox/ (chat, UI, CLI, file, admin MCP) to whoever takes each one: its
    spec writer, its assignee or, when nobody was named, the Supervisor."""

    def __init__(self, store: FactoryStore, mail: Mail, events: EventBus | None = None) -> None:
        self.store = store
        self.mail = mail
        self.events = events

    def deliver_pending(self) -> int:
        supervisor = self.store.load_factory().supervisor
        pending_ones = [d for d in self.store.pending_requests() if d.writer or d.assignee or supervisor]
        curator = self.store.active_curator()
        bootstrap = (
            f"\n\n{empty_knowledge_warning(curator.name if curator else None)}"
            if pending_ones and self._empty_knowledge()
            else ""
        )
        for d in pending_ones:
            recipient = d.writer or d.assignee or supervisor
            assert recipient is not None
            text = f"New request ({d.source}, priority {d.priority}): {d.title}\n\n{d.text}\n\n{self._instruction(d)}"
            self.mail.deliver(
                Message(str(uuid.uuid4()), "owner", recipient, MessageKind.SYSTEM, text + bootstrap, now())
            )
            self.store.accept_request(d)
            if self.events is not None:
                self.events.publish("request", title=d.title, source=d.source, to=recipient)
        if pending_ones:
            self.store.commit(f"requests: {len(pending_ones)} accepted")
        return len(pending_ones)

    def _instruction(self, d: Request) -> str:
        issue_link = (
            f'\n\nIt came from issue {d.issue}: pass issue="{d.issue}" to create_spec so the PR closes it.'
            if d.issue
            else ""
        )
        if d.writer:
            owner = self.store.get_agent(d.assignee).name if d.assignee else "yourself"
            return (
                "You are the spec writer for this request. Draft the spec with create_spec: a clear goal, the "
                "definition of done, what is out of scope and the priority in the goal or the request text"
                + (f', and owner="{owner}"' if d.assignee else "")
                + ". It stays a draft until the factory owner starts it; do not create tasks."
                f"{validators_section(d)}{issue_link}"
            )
        return (
            "Turn it into a spec (create_spec). If you have reports, break it into tasks and assign them; otherwise "
            "create the tasks for yourself and do them."
            f"{validators_section(d)}{issue_link}"
        )

    def _empty_knowledge(self) -> bool:
        factory = self.store.load_factory()
        return empty_knowledge(Knowledge(self.store.root, factory.external_knowledge, factory.base_branch).reload())
