from __future__ import annotations

import uuid
from dataclasses import replace
from typing import Any

from dark_factory.admin.validator_choice import RequestedValidators, ValidatorChoice
from dark_factory.catalog.roles import Catalog
from dark_factory.domain.models import Agent, Priority, Provider, Request
from dark_factory.domain.validators import KINDS
from dark_factory.i18n import t
from dark_factory.store.factory_store import FactoryStore, now


class InvalidManagement(ValueError):
    pass


EDITABLE_FIELDS = {
    "name",
    "title",
    "manager",
    "provider",
    "model",
    "role",
    "skills",
    "mcps",
    "context_window_max",
    "can_hire",
    "max_reports",
    "active",
    "about",
    "personality",
}


class AdminService:
    """Management of agents, roles and requests. Used by the CLI, the API, the admin MCP and the agents' own
    hire_agent tool."""

    def __init__(self, store: FactoryStore) -> None:
        self.store = store

    @property
    def catalog(self) -> Catalog:
        return Catalog(self.store.load_factory())

    def _validate(self, agent: Agent) -> None:
        if not agent.name.strip() or not agent.title.strip():
            raise InvalidManagement(t("name and title are required"))
        others = [p for p in self.store.list_agents() if p.uuid != agent.uuid]
        if any(p.name.strip().casefold() == agent.name.strip().casefold() for p in others):
            raise InvalidManagement(
                t("there is already an agent named {name}: names are unique", name=agent.name.strip())
            )
        if agent.manager and agent.manager not in {p.uuid for p in others}:
            raise InvalidManagement(t("manager {manager} does not exist", manager=agent.manager))
        if agent.manager == agent.uuid:
            raise InvalidManagement(t("an agent cannot be its own manager"))
        self.catalog.resolver(agent.role)

    def hire_agent(self, created_by: str | None = None, **fields: Any) -> Agent:
        fields.setdefault("uuid", str(uuid.uuid4()))
        fields["provider"] = Provider(fields["provider"])
        fields["skills"] = tuple(fields.get("skills") or ())
        fields["mcps"] = tuple(fields.get("mcps") or ())
        agent = Agent(created_by=created_by, **fields)
        self._validate(agent)
        self.store.save_agent(agent)
        self.store.commit(f"agent: hire {agent.name} ({agent.title})")
        return agent

    def edit_agent(self, agent_uuid: str, **changes: Any) -> Agent:
        invalid = set(changes) - EDITABLE_FIELDS
        if invalid:
            raise InvalidManagement(t("fields not editable: {invalid}", invalid=", ".join(sorted(invalid))))
        if "provider" in changes:
            changes["provider"] = Provider(changes["provider"])
        for field_name in ("skills", "mcps"):
            if field_name in changes:
                changes[field_name] = tuple(changes[field_name])
        agent = replace(self.store.get_agent(agent_uuid), **changes)
        self._validate(agent)
        self.store.save_agent(agent)
        self.store.commit(f"agent: edit {agent.name}")
        return agent

    def reports(self, agent_uuid: str) -> list[Agent]:
        return [p for p in self.store.list_agents() if p.manager == agent_uuid and p.active]

    def set_validator_group(self, kind: str, members: list[str]) -> tuple[str, ...]:
        """Replaces a validator group of the factory (code_reviewers, qa or reviewers) with active agents."""
        if kind not in KINDS:
            raise InvalidManagement(t("unknown group {kind!r}: use {kinds}", kind=kind, kinds=", ".join(KINDS)))
        active = {a.uuid for a in self.store.list_agents() if a.active}
        unknown = [m for m in members if m not in active]
        if unknown:
            raise InvalidManagement(t("not active agents of the factory: {unknown}", unknown=", ".join(unknown)))
        group = tuple(dict.fromkeys(members))
        self.store.save_factory(replace(self.store.load_factory(), **{kind: group}))  # type: ignore[arg-type]
        self.store.commit(f"factory: {kind} = {len(group)} agent(s)")
        return group

    def set_supervisor(self, agent_uuid: str | None) -> str | None:
        """Who receives the requests and coordinates the team. None leaves the factory without one."""
        return self._set_factory_agent("supervisor", agent_uuid, "Supervisor")

    def set_curator(self, agent_uuid: str | None) -> str | None:
        """Who curates the knowledge base after each merge. None: nobody is notified."""
        return self._set_factory_agent("curator", agent_uuid, "Curator")

    def _set_factory_agent(self, field: str, agent_uuid: str | None, label: str) -> str | None:
        if agent_uuid and agent_uuid not in {a.uuid for a in self.store.list_agents() if a.active}:
            raise InvalidManagement(t("{agent_uuid} is not an active agent of the factory", agent_uuid=agent_uuid))
        self.store.save_factory(replace(self.store.load_factory(), **{field: agent_uuid or None}))  # type: ignore[arg-type]
        self.store.commit(f"factory: {label} " + (self.store.get_agent(agent_uuid).name if agent_uuid else "none"))
        return agent_uuid or None

    def _active_agent(self, ref: str) -> Agent:
        for a in self.store.list_agents():
            if a.active and ref.strip().casefold() in (a.uuid.casefold(), a.name.casefold()):
                return a
        raise InvalidManagement(t("There is no active agent named {ref}.", ref=ref))

    def submit_request(
        self,
        title: str,
        text: str,
        source: str,
        priority: str = "normal",
        issue: str | None = None,
        validators: RequestedValidators | None = None,
        assignee: str | None = None,
        writer: str | None = None,
    ) -> Request:
        """`validators`: who the owner wants validating the spec. Each name must be in its factory group.
        `assignee`: who takes the request (name or uuid); without it, the Supervisor. `writer`: who drafts the spec
        for the assignee."""
        taker = self._active_agent(assignee) if assignee else None
        drafter = self._active_agent(writer) if writer else None
        if taker is None and not self.store.load_factory().supervisor:
            raise InvalidManagement(
                t(
                    "Say who takes this request (to): the factory has no Supervisor to receive it. Pick the "
                    "agent whose role or about covers it, or their manager."
                )
            )
        if priority not in set(Priority):
            raise ValueError(
                t("unknown priority {priority!r}: use {priorities}", priority=priority, priorities=", ".join(Priority))
            )
        v = validators or RequestedValidators()
        choice = ValidatorChoice(self.store)
        names = {a.uuid: a.name for a in self.store.list_agents()}
        chosen = {
            kind: tuple((names[c.agent], c.focus) for c in choice.resolve(kind, getattr(v, kind))) for kind in KINDS
        }
        if v.no_qa and chosen["qa"]:
            raise ValueError(t("Pass either QA validators or no QA, not both."))
        request = self.store.submit_request(
            Request(
                file="",
                title=title,
                text=text,
                source=source,
                created_at=now(),
                priority=priority,
                issue=issue,
                code_reviewers=chosen["code_reviewers"],
                qa=chosen["qa"],
                reviewers=chosen["reviewers"],
                no_qa=v.no_qa,
                generic=v.generic,
                assignee=taker.uuid if taker else None,
                writer=drafter.uuid if drafter else None,
            )
        )
        self.store.commit(f"request: {title}")
        return request
