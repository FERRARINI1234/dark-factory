"""Who validates a spec (A1 to A3, A9, A10): named in the request or by the agent, checked against the factory groups,
the generic one only when the owner said so, and a refusal that sends the agent to the owner."""

from __future__ import annotations

from dataclasses import replace

import pytest

from dark_factory.admin.service import AdminService
from dark_factory.admin.validator_choice import RequestedValidators
from dark_factory.domain.models import Validator, Verdict
from dark_factory.mcp_server.tools import Refusal
from dark_factory.orchestrator.intake import validators_section
from tests.support.bench import Bench
from tests.support.team import OTTO, RAFA, SOFIA, agent

NINA = "abababab-0000-0000-0000-000000000007"


def _qas(b: Bench) -> None:
    b.store.save_agent(agent("Rafa", RAFA, SOFIA, title="QA"))
    b.store.save_agent(agent("Nina", NINA, SOFIA, title="QA"))
    b.store.save_factory(replace(b.store.load_factory(), qa=(RAFA, NINA)))
    b.store.commit("QAs")


def test_a_spec_nobody_said_who_validates_is_refused_with_the_way_to_ask_the_owner(bench: Bench) -> None:
    with pytest.raises(Refusal, match="ask_owner"):
        bench.f.create_spec(bench.sofia, "Login", "r", "g", "d")
    assert bench.store.list_specs() == []


def test_named_validators_keep_their_focus_and_must_be_in_the_group(bench: Bench) -> None:
    b = bench
    _qas(b)
    answer = b.f.create_spec(
        b.sofia,
        "Billing",
        "r",
        "g",
        "d",
        code_reviewers=[{"agent": "Otto", "focus": "SOLID"}],
        qa=["Nina: billing rules", {"agent": RAFA, "focus": "code"}],
        reviewers=[{"agent": "otto"}],
    )
    spec = b.store.list_specs()[-1]
    assert spec.code_reviewers == (Validator(OTTO, "SOLID"),)
    assert spec.qa == (Validator(NINA, "billing rules"), Validator(RAFA, "code"))
    assert spec.reviewers == (Validator(OTTO),) and all(v.verdict is Verdict.WAITING for v in spec.qa)
    assert "Nina [billing rules]" in answer
    with pytest.raises(Refusal, match="not one of the factory's QA"):
        b.f.create_spec(b.sofia, "Other", "r", "g", "d", qa=["Otto: anything"], generic=True)


def test_the_generic_validator_is_the_least_busy_member_and_no_qa_skips_it(bench: Bench) -> None:
    b = bench
    _qas(b)
    b.f.create_spec(b.sofia, "One", "r", "g", "d", generic=True)
    b.f.create_spec(b.sofia, "Two", "r", "g", "d", generic=True)
    one, two = b.store.list_specs()
    assert one.qa == (Validator(RAFA),) and two.qa == (Validator(NINA),)
    b.f.create_spec(b.sofia, "Typo", "r", "g", "d", no_qa=True)
    typo = b.store.list_specs()[-1]
    assert typo.no_qa and typo.qa == () and typo.code_reviewers == (Validator(OTTO),)


def test_a_factory_without_validators_creates_the_spec_without_them(bench: Bench) -> None:
    b = bench
    b.store.save_factory(replace(b.store.load_factory(), code_reviewers=(), qa=(), reviewers=()))
    b.store.commit("no validators")
    b.f.create_spec(b.sofia, "Login", "r", "g", "d")
    spec = b.store.list_specs()[-1]
    assert spec.code_reviewers == () and spec.reviewers == ()


def test_validators_change_only_before_their_stage(bench: Bench) -> None:
    b = bench
    _qas(b)
    s = b.spec("Login")
    answer = b.f.set_spec_validators(b.sofia, s, "qa", ["Nina: accessibility"])
    assert b.store.get_spec(s).qa == (Validator(NINA, "accessibility"),) and "Nina [accessibility]" in answer
    with pytest.raises(Refusal, match="Only who created"):
        b.f.set_spec_validators(b.diego, s, "qa", ["Rafa"])
    b.f.set_spec_validators(b.sofia, s, "qa", [])
    assert b.store.get_spec(s).no_qa
    b.store.save_spec(replace(b.store.get_spec(s), reviewers=(Validator(OTTO, verdict=Verdict.PENDING),)))
    with pytest.raises(Refusal, match="already started"):
        b.f.set_spec_validators(b.sofia, s, "reviewers", ["Otto"])


def test_a_hire_for_a_validator_group_joins_it(bench: Bench) -> None:
    b = bench
    answer = b.f.hire_agent(b.sofia, "Vera", "QA", "claude", "claude-haiku-5-5", "python-developer", validator_of="qa")
    vera = next(a for a in b.store.list_agents() if a.name == "Vera")
    assert b.store.load_factory().qa == (vera.uuid,) and "added to the factory's qa" in answer
    with pytest.raises(Refusal, match="validator_of"):
        b.f.hire_agent(b.sofia, "X", "Y", "claude", "claude-haiku-5-5", "python-developer", validator_of="boss")


def test_a_request_carries_the_validators_and_the_supervisor_reads_them(bench: Bench) -> None:
    b = bench
    _qas(b)
    admin = AdminService(b.store)
    asked = RequestedValidators(qa=(("nina", "rules"),), reviewers=(("Otto", ""),))
    request = admin.submit_request("Billing", "text", source="cli", validators=asked)
    stored = b.store.pending_requests()[-1]
    assert stored.qa == (("Nina", "rules"),) and stored.reviewers == (("Otto", ""),)
    text = validators_section(stored)
    assert "Validators requested by the owner" in text and "Nina (focus: rules)" in text and "- PR review: Otto" in text
    assert request.file
    with pytest.raises(ValueError, match="not one of the factory's PR reviewers"):
        admin.submit_request("Bad", "t", source="cli", validators=RequestedValidators(reviewers=(("Nina", ""),)))
    nothing = admin.submit_request("Plain", "t", source="cli")
    assert "ask them with ask_owner" in validators_section(replace(nothing))
