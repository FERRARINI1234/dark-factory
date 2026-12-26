"""Code review per task (A12, A13, A15): every task with a commit waits for the spec's code reviewers before the
manager integrates it; after changes, only who asked for them reviews again."""

from __future__ import annotations

from dataclasses import replace

import pytest

from dark_factory.domain.models import Agent, TaskStatus, Validator, Verdict
from dark_factory.mcp_server.tools import Refusal
from tests.support.bench import Bench
from tests.support.git import commit_all
from tests.support.team import SOFIA, agent

CLARA = "eeeeeeee-0000-0000-0000-000000000005"
CAIO = "ffffffff-0000-0000-0000-000000000006"


def _code_reviewers(b: Bench, spec_id: str, *validators: Validator) -> None:
    b.store.save_agent(agent("Clara", CLARA, SOFIA, title="Code reviewer"))
    b.store.save_agent(agent("Caio", CAIO, SOFIA, title="Code reviewer"))
    b.store.save_factory(replace(b.store.load_factory(), code_reviewers=(CLARA, CAIO)))
    b.store.save_spec(replace(b.store.get_spec(spec_id), code_reviewers=validators))
    b.store.commit("code reviewers")


def _who(b: Bench, uuid: str) -> Agent:
    return b.store.get_agent(uuid)


def _to(b: Bench, uuid: str) -> list[str]:
    return [m.text for m in b.mail.messages if m.recipient == uuid]


async def _report(b: Bench, spec_id: str, task_id: str, content: str) -> None:
    commit_all(await b.start(spec_id, task_id), "entry.py", content)
    await b.f.report_done(b.diego, spec_id, task_id, "done")


async def test_a_task_waits_for_every_code_reviewer_before_it_is_integrated(bench: Bench) -> None:
    b = bench
    s = b.spec("App")
    _code_reviewers(b, s, Validator(CLARA, "SOLID"), Validator(CAIO))
    t = b.task(s, "Entry point")
    await _report(b, s, t, "print('hi')\n")

    assert any("Your focus: SOLID" in m and "code_review" in m for m in _to(b, CLARA))
    assert any("code_review" in m for m in _to(b, CAIO))
    assert "in code review with Clara, Caio" in _to(b, SOFIA)[-1]
    assert "+print('hi')" in await b.f.task_diff(_who(b, CLARA), s, t)
    with pytest.raises(Refusal, match="still in code review"):
        await b.f.integrate_task(b.sofia, s, t)

    assert "waiting for the other" in await b.f.code_review(_who(b, CLARA), s, t, "approve", "")
    assert "ready to integrate" in await b.f.code_review(_who(b, CAIO), s, t, "approve", "")
    assert "ready to integrate" in _to(b, SOFIA)[-1]
    assert "integrated" in await b.f.integrate_task(b.sofia, s, t)
    assert b.store.get_task(s, t).status is TaskStatus.DONE


async def test_changes_go_back_to_the_dev_and_only_who_asked_reviews_again(bench: Bench) -> None:
    b = bench
    s = b.spec("App")
    _code_reviewers(b, s, Validator(CLARA), Validator(CAIO))
    t = b.task(s, "Entry point")
    await _report(b, s, t, "x=1\n")
    await b.f.code_review(_who(b, CLARA), s, t, "approve", "")
    await b.f.code_review(_who(b, CAIO), s, t, "request_changes", "app.py: name x says nothing; call it count")

    task = b.store.get_task(s, t)
    assert not task.awaiting_review and "call it count" in task.body
    assert "call it count" in _to(b, b.diego.uuid)[-1]
    with pytest.raises(Refusal, match="not awaiting your code review"):
        await b.f.code_review(_who(b, CAIO), s, t, "approve", "")

    clara_before = len(_to(b, CLARA))
    commit_all(b.owner_worktree(s), "entry.py", "count = 1\n")
    await b.f.report_done(b.diego, s, t, "renamed")

    assert len(_to(b, CLARA)) == clara_before
    assert [v.verdict for v in b.store.get_task(s, t).code_review] == [Verdict.APPROVED, Verdict.PENDING]
    with pytest.raises(Refusal, match="not awaiting your code review"):
        await b.f.code_review(_who(b, CLARA), s, t, "approve", "")
    await b.f.code_review(_who(b, CAIO), s, t, "approve", "")
    assert "integrated" in await b.f.integrate_task(b.sofia, s, t)


async def test_requesting_changes_needs_comments_and_outsiders_cannot_decide(bench: Bench) -> None:
    b = bench
    s = b.spec("App")
    _code_reviewers(b, s, Validator(CLARA))
    t = b.task(s, "Entry point")
    await _report(b, s, t, "x = 1\n")

    with pytest.raises(Refusal, match="needs comments"):
        await b.f.code_review(_who(b, CLARA), s, t, "request_changes", " ")
    with pytest.raises(Refusal, match="not awaiting your code review"):
        await b.f.code_review(b.otto, s, t, "approve", "")
    with pytest.raises(Refusal, match="decision must be"):
        await b.f.code_review(_who(b, CLARA), s, t, "maybe", "")


async def test_a_task_without_changes_and_a_spec_without_code_reviewers_skip_code_review(bench: Bench) -> None:
    b = bench
    s = b.spec("Analysis")
    _code_reviewers(b, s, Validator(CLARA))
    t = b.task(s, "Map the modules")
    await b.start(s, t)
    await b.f.report_done(b.diego, s, t, "mapped in the knowledge base")
    assert b.store.get_task(s, t).code_review == ()
    assert not _to(b, CLARA)
    assert "without repository changes" in await b.f.integrate_task(b.sofia, s, t, without_changes=True)

    legacy = b.spec("Old spec")
    t2 = b.task(legacy, "Change")
    assert "integrated" in await b.run(legacy, t2, "old.py", "x = 1\n")
