"""Rounds of the spec validators (code review per task, QA and PR review per spec).

Everyone decides in parallel and everyone must approve. After a round with changes, only those who asked for
changes (and those who have not decided yet) are asked again; earlier approvals stand.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import replace

from dark_factory.domain.models import Validator, Verdict

KINDS = ("code_reviewers", "qa", "reviewers")


def next_round(validators: Sequence[Validator]) -> tuple[tuple[Validator, ...], list[Validator]]:
    """The validators of the new round and those to notify (everyone who has not approved)."""
    updated = tuple(v if v.verdict is Verdict.APPROVED else replace(v, verdict=Verdict.PENDING) for v in validators)
    return updated, [v for v in updated if v.verdict is Verdict.PENDING]


def all_approved(validators: Sequence[Validator]) -> bool:
    return bool(validators) and all(v.verdict is Verdict.APPROVED for v in validators)


def decide(validators: Sequence[Validator], agent: str, approved: bool) -> tuple[Validator, ...]:
    """Record `agent`'s decision. Only a pending validator decides."""
    if not any(v.agent == agent and v.verdict is Verdict.PENDING for v in validators):
        raise ValueError("no pending decision of yours")
    verdict = Verdict.APPROVED if approved else Verdict.CHANGES
    return tuple(replace(v, verdict=verdict) if v.agent == agent else v for v in validators)


def pending(validators: Sequence[Validator], agent: str) -> bool:
    return any(v.agent == agent and v.verdict is Verdict.PENDING for v in validators)


def pick(pool: Sequence[str], busy: Iterable[str]) -> str | None:
    """The generic validator: the pool member in the fewest open specs (`busy` repeats an agent once per open
    spec they validate). Ties go to the first in the pool."""
    if not pool:
        return None
    load = {agent: 0 for agent in pool}
    for agent in busy:
        if agent in load:
            load[agent] += 1
    return min(pool, key=lambda agent: load[agent])


def from_pool(pool: Sequence[str]) -> tuple[Validator, ...]:
    """Validators for a spec that predates per-spec validators: the factory's whole group, no focus."""
    return tuple(Validator(agent) for agent in pool)
