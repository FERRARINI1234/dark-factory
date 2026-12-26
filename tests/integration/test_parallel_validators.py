"""QA and PR review in parallel (A4 to A8, A11): everyone at the stage decides, everyone must approve, and after the
fixes only who rejected decides again."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from dark_factory.domain.models import SpecStatus, Validator, Verdict
from dark_factory.mcp_server.tools import Refusal
from tests.support.bench import Bench
from tests.support.team import OTTO, RAFA, SOFIA, agent

NINA = "abababab-0000-0000-0000-000000000007"
RUI = "cdcdcdcd-0000-0000-0000-000000000008"


def _team(b: Bench) -> None:
    b.store.save_agent(agent("Rafa", RAFA, SOFIA, title="QA"))
    b.store.save_agent(agent("Nina", NINA, SOFIA, title="QA"))
    b.store.save_agent(agent("Rui", RUI, SOFIA, title="PR reviewer"))
    b.store.save_factory(replace(b.store.load_factory(), qa=(RAFA, NINA), reviewers=(OTTO, RUI)))
    b.store.commit("validators")


def _spec(b: Bench, title: str, **validators: object) -> str:
    s = b.spec(title)
    b.store.save_spec(replace(b.store.get_spec(s), **validators))  # type: ignore[arg-type]
    b.store.commit("spec validators")
    return s


def _to(b: Bench, uuid: str) -> list[str]:
    return [m.text for m in b.mail.messages if m.recipient == uuid]


def _verdicts(validators: tuple[Validator, ...]) -> list[Verdict]:
    return [v.verdict for v in validators]


async def test_two_qas_both_approve_and_after_a_rejection_only_the_rejecter_checks_again(bench: Bench) -> None:
    b = bench
    _team(b)
    s = _spec(b, "Billing", qa=(Validator(RAFA, "billing rules"), Validator(NINA, "code")))
    await b.run(s, b.task(s, "Invoice"), "invoice.py", "total = 1\n")

    assert b.store.get_spec(s).status is SpecStatus.IN_QA
    assert "Your focus on this spec: billing rules" in _to(b, RAFA)[-1]
    assert "Your focus on this spec: code" in _to(b, NINA)[-1]

    assert "every QA" in await b.f.qa_approve(b.store.get_agent(RAFA), s, "rules ok")
    assert b.store.get_spec(s).status is SpecStatus.IN_QA and not b.store.get_spec(s).pr.url
    answer = await b.f.qa_reject(b.store.get_agent(NINA), s, ["no test for zero", "magic number"])
    fixes = [t.id for t in b.store.list_tasks(s) if t.created_by == NINA]
    assert len(fixes) == 2 and all(f in answer for f in fixes)
    assert _verdicts(b.store.get_spec(s).qa) == [Verdict.APPROVED, Verdict.CHANGES]

    rafa_before = len(_to(b, RAFA))
    for fix in fixes:
        b.f.assign_task(b.sofia, "Diego", "fix", s, fix)
        await b.run(s, fix, f"{fix}.py", "x = 1\n")

    assert b.store.get_spec(s).status is SpecStatus.IN_QA
    assert len(_to(b, RAFA)) == rafa_before
    assert "ready for QA" in _to(b, NINA)[-1]
    with pytest.raises(Refusal, match="not awaiting your QA"):
        await b.f.qa_approve(b.store.get_agent(RAFA), s)
    await b.f.qa_approve(b.store.get_agent(NINA), s)
    assert b.store.get_spec(s).status is SpecStatus.IN_REVIEW


async def test_a_spec_without_qa_opens_the_pr_directly(bench: Bench) -> None:
    b = bench
    _team(b)
    s = _spec(b, "Typo", no_qa=True, reviewers=(Validator(OTTO),))
    await b.run(s, b.task(s, "Fix typo"), "typo.py", "x = 1\n")

    assert b.store.get_spec(s).status is SpecStatus.IN_REVIEW
    assert not _to(b, RAFA) and not _to(b, NINA)


async def test_two_reviewers_both_approve_and_only_who_asked_reviews_the_updated_pr(bench: Bench) -> None:
    b = bench
    _team(b)
    s = _spec(b, "Screen", no_qa=True, reviewers=(Validator(OTTO, "backend"), Validator(RUI, "React")))
    await b.run(s, b.task(s, "Form"), "form.py", "x = 1\n")
    assert "Your focus on this spec: React" in _to(b, RUI)[-1]

    await b.f.review_pr(b.otto, s, "approve", "backend ok")
    assert b.store.get_spec(s).status is SpecStatus.IN_REVIEW
    await b.f.review_pr(b.store.get_agent(RUI), s, "request_changes", "the form has no label")
    assert b.store.get_spec(s).status is SpecStatus.IN_PROGRESS

    otto_before = len(_to(b, OTTO))
    fix = b.task(s, "Label")
    await b.run(s, fix, "label.py", "x = 1\n")
    assert b.store.get_spec(s).status is SpecStatus.IN_REVIEW
    assert len(_to(b, OTTO)) == otto_before
    with pytest.raises(Refusal, match="not awaiting your PR review"):
        await b.f.review_pr(b.otto, s, "approve", "again")
    await b.f.review_pr(b.store.get_agent(RUI), s, "approve", "label ok")

    assert b.store.get_spec(s).status is SpecStatus.ARCHIVED
    reviews = [r["comments"] for r in _pr_reviews(b, s)]
    assert len(reviews) == 3 and "Review by Otto" in reviews[0] and "Review by Rui" in reviews[1]


def _pr_reviews(b: Bench, spec_id: str) -> list[dict[str, str]]:
    folder = b.store.runtime / "prs"
    data = [json.loads(p.read_text()) for p in folder.glob("*.json")]
    reviews: list[dict[str, str]] = next(d["reviews"] for d in data if spec_id in json.dumps(d))
    return reviews


async def test_a_spec_from_0_8_in_qa_is_decided_by_the_factory_qa(bench: Bench) -> None:
    b = bench
    _team(b)
    s = b.spec("Old")
    old = replace(b.store.get_spec(s), status=SpecStatus.IN_QA, code_reviewers=(), qa=(), reviewers=())
    b.store.save_spec(old)
    b.store.commit("old spec in QA")

    with pytest.raises(Refusal, match="not awaiting your QA"):
        await b.f.qa_approve(b.otto, s)
    await b.f.qa_reject(b.store.get_agent(RAFA), s, ["broken"])
    assert _verdicts(b.store.get_spec(s).qa) == [Verdict.CHANGES, Verdict.PENDING]
