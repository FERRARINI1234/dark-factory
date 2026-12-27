"""Requests without a fixed Supervisor: who takes each one, drafts by a spec writer and an agent doing its own spec."""

from __future__ import annotations

from dataclasses import replace

import pytest

from dark_factory.admin.drafts import Drafts, NotADraft
from dark_factory.admin.service import AdminService, InvalidManagement
from dark_factory.domain.models import SpecStatus, TaskStatus
from dark_factory.mcp_server.tools import Refusal
from dark_factory.orchestrator.events import EventBus
from dark_factory.orchestrator.intake import Intake
from tests.support.bench import Bench
from tests.support.git import commit_all, work_folder
from tests.support.team import DIEGO, OTTO


def _no_supervisor(b: Bench) -> None:
    b.store.save_factory(replace(b.store.load_factory(), supervisor=None))
    b.store.commit("no Supervisor")


def test_a_request_goes_to_who_takes_it_and_without_anyone_named_it_is_refused(bench: Bench) -> None:
    b = bench
    _no_supervisor(b)
    admin = AdminService(b.store)
    with pytest.raises(InvalidManagement, match="Say who takes this request"):
        admin.submit_request("Export", "as JSON", source="chat")
    admin.submit_request("Export", "as JSON", source="chat", assignee="diego")
    assert Intake(b.store, b.mail).deliver_pending() == 1
    message = b.mail.messages[-1]
    assert message.recipient == DIEGO and "create the tasks for yourself" in message.text
    assert b.store.open_request_of(DIEGO) is not None


async def test_an_agent_given_a_request_owns_the_spec_and_does_it_alone(bench: Bench) -> None:
    b = bench
    _no_supervisor(b)
    b.store.save_factory(replace(b.store.load_factory(), code_reviewers=(), reviewers=()))
    b.store.commit("no validators")
    with pytest.raises(Refusal, match="Only an agent at the top"):
        b.f.create_spec(b.diego, "Export", "r", "g", "d")
    AdminService(b.store).submit_request("Export", "as JSON", source="chat", assignee="Diego")
    Intake(b.store, b.mail).deliver_pending()
    b.f.create_spec(b.diego, "Export", "as JSON", "goal", "done")
    spec = b.store.list_specs()[-1]
    assert spec.owner == DIEGO and spec.status is SpecStatus.IN_PROGRESS
    assert b.store.accepted_requests()[-1].spec == spec.id and b.store.open_request_of(DIEGO) is None
    with pytest.raises(Refusal, match="not below you"):
        b.f.create_task(b.diego, spec.id, "A", "d", "done", assignee="Otto")
    b.f.create_task(b.diego, spec.id, "A", "do it", "done")
    task = b.store.list_tasks(spec.id)[-1]
    assert task.assignee == DIEGO and task.reviewer == DIEGO
    commit_all(work_folder(await b.f.start_task(b.diego, spec.id, task.id)), "a.py", "a = 1\n")
    assert "You are its reviewer" in await b.f.report_done(b.diego, spec.id, task.id, "done")
    await b.f.integrate_task(b.diego, spec.id, task.id)
    assert b.store.list_tasks(spec.id)[-1].status is TaskStatus.DONE


def test_a_spec_writer_drafts_for_the_assignee_and_the_owner_starts_it(bench: Bench) -> None:
    b = bench
    drafts = Drafts(b.store, b.mail, EventBus())
    AdminService(b.store).submit_request("Export", "as JSON", source="chat", assignee="Diego", writer="Otto")
    Intake(b.store, b.mail).deliver_pending()
    assert b.mail.messages[-1].recipient == OTTO and 'owner="Diego"' in b.mail.messages[-1].text
    assert "Draft" in b.f.create_spec(b.otto, "Export", "as JSON", "goal", "done", generic=True, owner="Diego")
    spec = b.store.list_specs()[-1]
    assert spec.status is SpecStatus.DRAFT and spec.owner == DIEGO and spec.drafted_by == OTTO
    with pytest.raises(Refusal, match="still a draft"):
        b.f.create_task(b.sofia, spec.id, "A", "d", "done", assignee="Diego")
    drafts.send_back(spec.id, "Add CSV too")
    assert b.mail.messages[-1].recipient == OTTO and "Add CSV too" in b.mail.messages[-1].text
    with pytest.raises(Refusal, match="not a draft of yours"):
        b.f.revise_draft(b.sofia, spec.id, "Export", "r", "g", "d")
    b.f.revise_draft(b.otto, spec.id, "Export JSON and CSV", "as JSON and CSV", "goal", "done")
    started = drafts.start(spec.id)
    assert started.status is SpecStatus.IN_PROGRESS and started.title == "Export JSON and CSV"
    assert {m.recipient for m in b.mail.messages[-2:]} == {DIEGO, OTTO}
    with pytest.raises(NotADraft):
        drafts.start(spec.id)


def test_the_writer_and_the_owner_of_a_draft_talk_and_the_owner_learns_where_the_code_is(bench: Bench) -> None:
    b = bench
    b.store.save_agent(replace(b.store.get_agent(OTTO), manager=None))
    b.store.commit("Otto at the top")
    with pytest.raises(Refusal, match="none of them"):
        b.f.send_message(b.otto, "Diego", "hi")
    b.f.create_spec(b.otto, "Export", "as JSON", "goal", "done", generic=True, owner="Diego")
    spec = b.store.list_specs()[-1]
    assert b.f.send_message(b.otto, "Diego", "The owner said: standard library only.") == "Message sent to Diego."
    assert b.f.send_message(b.diego, "Otto", "Thanks") == "Message sent to Otto."
    assert f"git -C {b.store.root / 'repo'} show main:<file>" in b.f.get_spec(b.diego, spec.id)
