"""Validator rounds (code review, QA and PR review), the generic pick and the 0.8 format of FACTORY.md."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from dark_factory.domain.models import Factory, Request, Spec, SpecStatus, Task, TaskStatus, Validator, Verdict
from dark_factory.domain.validators import all_approved, decide, next_round, pick
from dark_factory.store.factory_store import FactoryStore, now
from dark_factory.store.frontmatter_io import read_md, write_md

A, B, C = "a", "b", "c"


def test_the_first_round_asks_everyone() -> None:
    validators, notified = next_round((Validator(A, "billing"), Validator(B, "code")))

    assert [v.verdict for v in validators] == [Verdict.PENDING, Verdict.PENDING]
    assert [v.agent for v in notified] == [A, B]
    assert validators[0].focus == "billing"


def test_after_changes_only_who_did_not_approve_is_asked_again() -> None:
    validators, _ = next_round((Validator(A), Validator(B)))
    validators = decide(decide(validators, A, True), B, False)

    validators, notified = next_round(validators)

    assert [v.agent for v in notified] == [B]
    assert validators[0].verdict is Verdict.APPROVED
    assert not all_approved(validators)
    assert all_approved(decide(validators, B, True))


def test_only_a_pending_validator_decides() -> None:
    with pytest.raises(ValueError):
        decide((Validator(A),), A, True)
    validators, _ = next_round((Validator(A),))
    with pytest.raises(ValueError):
        decide(validators, C, True)
    with pytest.raises(ValueError):
        decide(decide(validators, A, True), A, False)


def test_no_validators_is_not_approval() -> None:
    assert not all_approved(())


def test_the_generic_is_the_least_busy_and_ties_go_to_the_first() -> None:
    assert pick((A, B), [A]) == B
    assert pick((A, B), []) == A
    assert pick((A, B), [A, B, B, C]) == A
    assert pick((), []) is None


@pytest.fixture
def store(tmp_path: Path) -> FactoryStore:
    return FactoryStore.create(Factory(root=tmp_path / "fac", name="Test", target_repo="/tmp/df/target.git"))


def test_a_0_8_factory_reads_its_single_qa_and_reviewer_as_groups(store: FactoryStore) -> None:
    meta, body = read_md(store.root / "FACTORY.md")
    meta.pop("reviewers"), meta.pop("qa"), meta.pop("code_reviewers")
    write_md(store.root / "FACTORY.md", {**meta, "reviewer": B, "qa": A}, body)

    f = store.load_factory()

    assert (f.code_reviewers, f.qa, f.reviewers) == ((), (A,), (B,))
    store.save_factory(f)
    saved, _ = read_md(store.root / "FACTORY.md")
    assert "reviewer" not in saved and saved["reviewers"] == [B] and saved["qa"] == [A]


def test_validators_of_specs_tasks_and_requests_read_back_equal(store: FactoryStore) -> None:
    spec_id = store.next_spec_id()
    spec = Spec(
        id=spec_id,
        title="Billing",
        status=SpecStatus.IN_PROGRESS,
        supervisor=None,
        owner=None,
        created_at=now(),
        folder=FactoryStore.folder_for_spec(spec_id, "Billing"),
        code_reviewers=(Validator(C, "SOLID"),),
        qa=(Validator(A, "billing rules", Verdict.APPROVED), Validator(B, "code", Verdict.CHANGES)),
        reviewers=(Validator(B),),
    )
    store.save_spec(spec)
    task = Task("T-01", spec_id, "Invoice", TaskStatus.TODO, code_review=(Validator(C, "SOLID", Verdict.PENDING),))
    store.save_task(task)
    request = store.submit_request(
        Request("", "Billing", "Do it", "cli", now(), qa=(("Ana", "billing"),), no_qa=False, generic=True)
    )

    assert store.get_spec(spec_id) == replace(spec, body=store.get_spec(spec_id).body)
    assert store.get_task(spec_id, "T-01").code_review == task.code_review
    read = next(r for r in store.pending_requests() if r.file == request.file)
    assert (read.qa, read.generic, read.no_qa, read.reviewers) == ((("Ana", "billing"),), True, False, ())


def test_a_spec_without_validators_reads_with_none(store: FactoryStore) -> None:
    spec_id = store.next_spec_id()
    store.save_spec(
        Spec(spec_id, "Old", SpecStatus.IN_PROGRESS, None, None, now(), FactoryStore.folder_for_spec(spec_id, "Old"))
    )
    spec = store.get_spec(spec_id)

    assert (spec.code_reviewers, spec.qa, spec.reviewers, spec.no_qa) == ((), (), (), False)
