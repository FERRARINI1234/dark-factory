"""Clean factory and team building: unique names, the explicit Supervisor, optional validators and removal."""

from __future__ import annotations

from dataclasses import replace

import pytest

from dark_factory.admin.removal import AgentRemoval, RemovalRefused
from dark_factory.admin.service import AdminService, InvalidManagement
from dark_factory.domain.models import SpecStatus
from tests.support.bench import Bench
from tests.support.team import DIEGO, OTTO


def test_agent_names_are_unique_ignoring_case(bench: Bench) -> None:
    admin = AdminService(bench.store)
    with pytest.raises(InvalidManagement, match="already an agent named"):
        admin.hire_agent(name="diego", title="Dev", provider="claude", model="m", role="supervisor")
    with pytest.raises(InvalidManagement, match="already an agent named"):
        admin.edit_agent(OTTO, name="DIEGO")


def test_requests_are_refused_without_a_supervisor_and_accepted_after_setting_one(bench: Bench) -> None:
    admin = AdminService(bench.store)
    supervisor = bench.store.load_factory().supervisor
    admin.set_supervisor(None)
    with pytest.raises(InvalidManagement, match="no Supervisor"):
        admin.submit_request("Export", "as JSON", source="cli")
    with pytest.raises(InvalidManagement, match="not an active agent"):
        admin.set_supervisor("ghost")
    admin.set_supervisor(supervisor)
    assert admin.submit_request("Export", "as JSON", source="cli").title == "Export"


async def test_without_a_pr_reviewer_the_owner_approves_the_merge_even_in_auto_mode(bench: Bench) -> None:
    b = bench
    b.store.save_factory(replace(b.store.load_factory(), reviewers=()))
    b.store.commit("no PR reviewer")
    s = b.spec("Report")
    await b.run(s, b.task(s, "A"), "a.py", "a = 1\n")
    assert b.store.get_spec(s).status is SpecStatus.AWAITING_OWNER
    assert "T-01: A" not in b.remote_log()
    await b.flow.after_owner_decision(s, True, [])
    assert b.store.get_spec(s).status is SpecStatus.ARCHIVED and "T-01: A" in "\n".join(b.remote_log())


async def test_removal_is_refused_while_the_agent_has_work_and_then_keeps_the_name(bench: Bench) -> None:
    b = bench
    s = b.spec("Report")
    b.task(s, "A")
    removal = AgentRemoval(b.store)
    with pytest.raises(RemovalRefused, match="has the open task"):
        await removal.remove(DIEGO)
    otto = b.store.get_agent(OTTO)
    with pytest.raises(RemovalRefused, match="validates"):
        await removal.remove(OTTO)
    b.store.save_spec(replace(b.store.get_spec(s), status=SpecStatus.MERGED))
    b.store.commit("merged")
    (b.worktrees.agent_folder("otto-" + OTTO[:8]) / "leftover").mkdir(parents=True)
    await removal.remove(OTTO)
    f = b.store.load_factory()
    assert not b.store.agent_exists(OTTO) and OTTO not in f.reviewers and f.removed_agents[OTTO] == otto.name
    assert not b.worktrees.agent_folder("otto-" + OTTO[:8]).exists()
