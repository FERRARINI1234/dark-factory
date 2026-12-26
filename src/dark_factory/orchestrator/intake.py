from __future__ import annotations

import uuid

from dark_factory.domain.models import Message, MessageKind, Request
from dark_factory.knowledge.graph import Knowledge
from dark_factory.knowledge.history import EMPTY_KNOWLEDGE_WARNING, empty_knowledge
from dark_factory.mcp_server.tools import Mail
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
            "\n\nThe owner did not say who validates this spec. Before create_spec, ask them with ask_owner and "
            "recommend the code reviewer, the QA (or no QA) and the PR reviewer, each with a focus."
        )
    return "\n\nValidators requested by the owner (pass them to create_spec):\n" + "\n".join(lines)


class Intake:
    """Delivers the requests in requests/inbox/ (UI, CLI, chat, file, admin MCP) to the Supervisor."""

    def __init__(self, store: FactoryStore, mail: Mail) -> None:
        self.store = store
        self.mail = mail

    def deliver_pending(self) -> int:
        supervisor = self.store.load_factory().supervisor
        if not supervisor:
            return 0
        delivered_items = 0
        pending_ones = self.store.pending_requests()
        bootstrap = f"\n\n{EMPTY_KNOWLEDGE_WARNING}" if pending_ones and self._empty_knowledge() else ""
        for d in pending_ones:
            issue_link = (
                f'\n\nIt came from issue {d.issue}: pass issue="{d.issue}" to create_spec so the PR closes it.'
                if d.issue
                else ""
            )
            text = (
                f"New request ({d.source}, priority {d.priority}): {d.title}\n\n{d.text}\n\n"
                "Turn it into a spec (create_spec), break it into tasks and assign them to the team."
                f"{validators_section(d)}{issue_link}{bootstrap}"
            )
            self.mail.deliver(Message(str(uuid.uuid4()), "owner", supervisor, MessageKind.SYSTEM, text, now()))
            self.store.accept_request(d)
            delivered_items += 1
        if delivered_items:
            self.store.commit(f"requests: {delivered_items} accepted")
        return delivered_items

    def _empty_knowledge(self) -> bool:
        factory = self.store.load_factory()
        return empty_knowledge(Knowledge(self.store.root, factory.external_knowledge, factory.base_branch).reload())
