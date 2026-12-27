"""Who validates a spec: the code reviewers, QAs and PR reviewers named by the owner (or the agent), checked
against the factory groups, and the generic one picked when the owner allowed it."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from dark_factory.domain.models import Agent, Factory, SpecStatus, Validator
from dark_factory.domain.validators import KINDS, pick
from dark_factory.i18n import t
from dark_factory.store.factory_store import FactoryStore

LABELS = {"code_reviewers": "code reviewers", "qa": "QA", "reviewers": "PR reviewers"}
CLOSED = (SpecStatus.MERGED, SpecStatus.ARCHIVED)


class InvalidValidators(ValueError):
    """A named validator is not in the factory group, or the spec cannot get the validators it needs."""


@dataclass(frozen=True, slots=True)
class RequestedValidators:
    """What the owner said in the request: (name or id, focus) per kind, 'no QA' and 'use the generic ones'."""

    code_reviewers: tuple[tuple[str, str], ...] = ()
    qa: tuple[tuple[str, str], ...] = ()
    reviewers: tuple[tuple[str, str], ...] = ()
    no_qa: bool = False
    generic: bool = False


@dataclass(frozen=True, slots=True)
class Chosen:
    code_reviewers: tuple[Validator, ...]
    qa: tuple[Validator, ...]
    reviewers: tuple[Validator, ...]
    no_qa: bool


class ValidatorChoice:
    def __init__(self, store: FactoryStore) -> None:
        self.store = store

    def resolve(self, kind: str, entries: Iterable[tuple[str, str]]) -> tuple[Validator, ...]:
        """(name or id, focus) → validators of the group `kind`. Refused when someone is not in the group."""
        group = self._group(kind)
        agents = {a.uuid: a for a in self.store.list_agents()}
        chosen: list[Validator] = []
        for ref, focus in entries:
            agent = _find(agents.values(), ref)
            if agent is None or agent.uuid not in group:
                members = ", ".join(agents[u].name for u in group if u in agents) or "nobody"
                raise InvalidValidators(
                    t(
                        "'{ref}' is not one of the factory's {label} ({members}).",
                        ref=ref,
                        label=LABELS[kind],
                        members=members,
                    )
                )
            if agent.uuid not in {v.agent for v in chosen}:
                chosen.append(Validator(agent.uuid, focus.strip()))
        return tuple(chosen)

    def choose(
        self, named: Mapping[str, Sequence[tuple[str, str]]], no_qa: bool = False, generic: bool = False
    ) -> Chosen:
        """The spec's validators. What was not named gets the generic one only if the owner said so (`generic`) or
        named some other validator (or 'no QA'); with nothing said, the agent must ask the owner. Validators are
        optional: a factory with no validator at all creates the spec without them (the checks still gate each task
        and, with no PR reviewer, the owner approves the merge)."""
        factory = self.store.load_factory()
        resolved = {kind: self.resolve(kind, named.get(kind) or ()) for kind in KINDS}
        if no_qa and resolved["qa"]:
            raise InvalidValidators(t("Pass either QA validators or no_qa, not both."))
        said_something = no_qa or any(resolved.values())
        has_groups = any(self._group(kind, factory) for kind in KINDS)
        if not generic and not said_something and has_groups:
            raise InvalidValidators(
                t(
                    "Nobody said who validates this spec. Ask the owner with ask_owner: recommend the code "
                    "reviewer, the QA (or 'no QA' for a simple task) and the PR reviewer, each with a focus, or "
                    "hiring a specialist; "
                    "or create it with generic=true if the owner said to use the generic ones."
                )
            )
        busy = self._busy()
        for kind in KINDS:
            if resolved[kind] or (kind == "qa" and no_qa):
                continue
            agent = pick(self._group(kind, factory), busy[kind])
            resolved[kind] = (Validator(agent),) if agent else ()
        return Chosen(resolved["code_reviewers"], resolved["qa"], resolved["reviewers"], no_qa)

    def _group(self, kind: str, factory: Factory | None = None) -> tuple[str, ...]:
        group: tuple[str, ...] = getattr(factory or self.store.load_factory(), kind)
        return group

    def _busy(self) -> dict[str, list[str]]:
        """For each kind, the agents once per open spec they validate."""
        busy: dict[str, list[str]] = {kind: [] for kind in KINDS}
        for spec in self.store.list_specs():
            if spec.status in CLOSED:
                continue
            for kind in KINDS:
                busy[kind].extend(v.agent for v in getattr(spec, kind))
        return busy


def parse_entries(raw: Iterable[object]) -> list[tuple[str, str]]:
    """Entries from MCP or a form: `{"agent": ..., "focus": ...}` or the text `Name: focus`."""
    entries: list[tuple[str, str]] = []
    for item in raw:
        if isinstance(item, Mapping):
            ref, focus = str(item.get("agent") or "").strip(), str(item.get("focus") or "")
        else:
            ref, _, focus = str(item).partition(":")
            ref = ref.strip()
        if ref:
            entries.append((ref, focus.strip()))
    return entries


def _find(agents: Iterable[Agent], ref: str) -> Agent | None:
    target = ref.strip().lower()
    return next((a for a in agents if target in (a.uuid.lower(), a.name.lower()) and a.active), None)
