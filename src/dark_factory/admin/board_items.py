"""Board items that are not spec tasks: cards and epics. Agents and the owner create, move and edit them; the
board shows them next to the spec tasks. Changing a status never starts an agent."""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from dataclasses import replace
from typing import Any, Protocol

from dark_factory.admin.service import InvalidManagement
from dark_factory.domain.models import BOARD_KINDS, Agent, BoardItem, Message, MessageKind, TaskStatus
from dark_factory.i18n import t
from dark_factory.orchestrator.events import EventBus
from dark_factory.store.factory_store import FactoryStore, NotFound, now

OWNER = "owner"
EDITABLE = ("title", "body", "status", "assignee", "epic", "spec", "blocker")
CLEARABLE = ("assignee", "epic", "spec", "blocker")


class Mail(Protocol):
    def deliver(self, message: Message) -> None: ...


class BoardItems:
    def __init__(self, store: FactoryStore, mail: Mail, events: EventBus) -> None:
        self.store = store
        self.mail = mail
        self.events = events

    def create(
        self,
        actor: str,
        kind: str,
        title: str,
        body: str = "",
        status: str = TaskStatus.TODO.value,
        assignee: str | None = None,
        epic: str | None = None,
        spec: str | None = None,
    ) -> BoardItem:
        if kind not in BOARD_KINDS:
            raise InvalidManagement(t("kind must be one of: {kinds}", kinds=", ".join(BOARD_KINDS)))
        item = BoardItem(
            id=self.store.next_board_item_id(kind), kind=kind, title="", body="", created_by=actor, updated_at=now()
        )
        item = self._apply(
            item, {"title": title, "body": body, "status": status, "assignee": assignee, "epic": epic, "spec": spec}
        )
        self._save(item, f"board: {item.id} created")
        self._notify(actor, item)
        return item

    def update(self, actor: str, item_id: str, changes: Mapping[str, str | None]) -> BoardItem:
        before = self._item(item_id)
        item = self._apply(before, changes)
        self._save(item, f"board: {item.id} updated")
        if item.assignee != before.assignee:
            self._notify(actor, item)
        return item

    def items(self, kind: str | None = None, status: str | None = None) -> list[BoardItem]:
        wanted = _status(status) if status else None
        return [
            i
            for i in self.store.list_board_items()
            if (kind is None or i.kind == kind) and (wanted is None or i.status == wanted)
        ]

    def _item(self, item_id: str) -> BoardItem:
        try:
            return self.store.get_board_item(item_id)
        except NotFound as exc:
            raise InvalidManagement(t("board item {item_id} does not exist", item_id=item_id)) from exc

    def _apply(self, item: BoardItem, changes: Mapping[str, str | None]) -> BoardItem:
        unknown = sorted(set(changes) - set(EDITABLE))
        if unknown:
            raise InvalidManagement(t("cannot change {fields}", fields=", ".join(unknown)))
        values: dict[str, Any] = {}
        for key, raw in changes.items():
            if raw is None:
                continue
            value = raw.strip()
            values[key] = None if key in CLEARABLE and not value else value
        if "title" in values and not values["title"]:
            raise InvalidManagement(t("a board item needs a title"))
        if "status" in values:
            values["status"] = _status(str(values["status"]))
        if values.get("assignee"):
            values["assignee"] = self._agent(str(values["assignee"])).uuid
        if values.get("epic"):
            values["epic"] = self._epic_for(item, str(values["epic"]))
        if values.get("spec"):
            values["spec"] = self._spec(str(values["spec"]))
        return replace(item, **values, updated_at=now())

    def _epic_for(self, item: BoardItem, epic_id: str) -> str:
        epic = self._item(epic_id)
        if epic.kind != "epic":
            raise InvalidManagement(t("{item_id} is not an epic", item_id=epic.id))
        if item.kind == "epic":
            raise InvalidManagement(t("an epic cannot belong to another epic"))
        return epic.id

    def _agent(self, ref: str) -> Agent:
        target = ref.strip().lower()
        for agent in self.store.list_agents():
            if agent.active and target in (agent.uuid.lower(), agent.name.lower()):
                return agent
        raise InvalidManagement(t("{agent_uuid} is not an active agent of the factory", agent_uuid=ref))

    def _spec(self, spec_id: str) -> str:
        try:
            return self.store.get_spec(spec_id.upper()).id
        except NotFound as exc:
            raise InvalidManagement(t("spec {spec_id} does not exist", spec_id=spec_id)) from exc

    def _save(self, item: BoardItem, message: str) -> None:
        self.store.save_board_item(item)
        self.store.commit(message)
        self.events.publish("board", item=item.id, status=item.status.value, action="saved")

    def _notify(self, actor: str, item: BoardItem) -> None:
        if not item.assignee or item.assignee == actor:
            return
        text = f"{item.id} is yours: {item.title}" + (f"\n\n{item.body}" if item.body else "")
        self.mail.deliver(
            Message(
                id=str(uuid.uuid4()),
                sender=actor,
                recipient=item.assignee,
                kind=MessageKind.ASSIGNMENT,
                text=text,
                created_at=now(),
                spec=item.spec,
            )
        )


def _status(value: str) -> TaskStatus:
    try:
        return TaskStatus(value.strip().lower())
    except ValueError as exc:
        raise InvalidManagement(
            t("status must be one of: {statuses}", statuses=", ".join(s.value for s in TaskStatus))
        ) from exc
