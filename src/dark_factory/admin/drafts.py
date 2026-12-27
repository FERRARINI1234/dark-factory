"""Drafts written by a spec writer for another agent: the owner reads them in the chat and starts them or asks for
changes."""

from __future__ import annotations

import uuid
from dataclasses import replace

from dark_factory.domain.models import Message, MessageKind, Spec, SpecStatus
from dark_factory.i18n import t
from dark_factory.mcp_server.tools import Mail
from dark_factory.orchestrator.events import EventBus
from dark_factory.store.factory_store import FactoryStore, now


class NotADraft(ValueError):
    """The spec is not waiting as a draft."""


class Drafts:
    def __init__(self, store: FactoryStore, mail: Mail, events: EventBus) -> None:
        self.store = store
        self.mail = mail
        self.events = events

    def _draft(self, spec_id: str) -> Spec:
        spec = self.store.get_spec(spec_id)
        if spec.status is not SpecStatus.DRAFT:
            raise NotADraft(t("{spec_id} is not a draft (it is {value}).", spec_id=spec_id, value=spec.status.value))
        return spec

    def start(self, spec_id: str) -> Spec:
        """The owner's ok: the spec goes to work and its owner is told to plan it."""
        spec = replace(self._draft(spec_id), status=SpecStatus.IN_PROGRESS)
        self.store.save_spec(spec)
        self.store.commit(f"{spec_id}: started by the owner")
        self.events.publish("spec", spec=spec_id, status=spec.status.value, action="started")
        if spec.owner:
            self._tell(
                spec.owner,
                f"The factory owner started {spec_id} ({spec.title}). It is yours: read it with get_spec, then break "
                "it into tasks with create_task and assign them, or create them for yourself and do them.",
                spec_id,
            )
        if spec.drafted_by and spec.drafted_by != spec.owner:
            self._tell(spec.drafted_by, f"The factory owner started your draft {spec_id}. Thanks!", spec_id)
        return spec

    def send_back(self, spec_id: str, changes: str) -> Spec:
        """The owner asked for changes: the writer revises the draft (revise_draft)."""
        if not changes.strip():
            raise ValueError(t("Say what should change."))
        spec = self._draft(spec_id)
        writer = spec.drafted_by or spec.owner
        if writer:
            self._tell(
                writer,
                f"The factory owner asked for changes to the draft {spec_id} ({spec.title}):\n{changes.strip()}\n\n"
                "Rewrite it with revise_draft; it stays a draft until the owner starts it.",
                spec_id,
            )
        self.events.publish("spec", spec=spec_id, status=spec.status.value, action="changes", changes=changes)
        return spec

    def _tell(self, agent: str, text: str, spec_id: str) -> None:
        self.mail.deliver(Message(str(uuid.uuid4()), "owner", agent, MessageKind.SYSTEM, text, now(), spec=spec_id))
