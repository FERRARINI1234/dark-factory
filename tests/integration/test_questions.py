"""ask_owner (A13, A14): an agent asks, the owner answers in the panel, the CLI or the admin MCP, and the answer
wakes the agent as a message from the owner. An agent with an open question is not idle."""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import replace
from datetime import datetime, timedelta

import httpx
import pytest
from typer.testing import CliRunner

from dark_factory.admin.overview import overview
from dark_factory.api.app import create_app
from dark_factory.cli import app as cli
from dark_factory.mcp_server.tools import Refusal
from dark_factory.notify.notifier import EVENTS
from dark_factory.orchestrator.events import Event
from dark_factory.store.factory_store import FactoryStore
from tests.support.orchestration import BuildScene, Scene, echo
from tests.support.team import DIEGO, SOFIA

START = datetime(2026, 12, 26, 9, 0).astimezone()


@pytest.fixture
def scene(cloned_factory: FactoryStore, build_scene: BuildScene) -> Scene:
    return build_scene(cloned_factory, default=echo)


@pytest.fixture
async def api(scene: Scene) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=create_app(scene.orch))
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
        yield c


def _ask(scene: Scene, text: str = "Who reviews the billing code? I recommend Otto, focus SOLID.") -> str:
    sofia = scene.orch.store.get_agent(SOFIA)
    answer = scene.orch.tools.ask_owner(sofia, text)
    assert "Question Q-" in answer
    return scene.orch.store.list_questions()[-1].id


async def test_the_answer_in_the_panel_reaches_the_agent_as_an_owner_message(
    scene: Scene, api: httpx.AsyncClient
) -> None:
    qid = _ask(scene)
    listed = (await api.get("/api/questions?open=1")).json()
    assert [(q["id"], q["agent_name"]) for q in listed] == [(qid, "Sofia")]

    r = await api.post(f"/api/questions/{qid}/answer", json={"text": "Otto, focus SOLID."})
    assert r.status_code == 200 and r.json()["answer"] == "Otto, focus SOLID."
    assert (await api.get("/api/questions?open=1")).json() == []
    inbox = (scene.orch.store.runtime / "inboxes" / f"{SOFIA}.jsonl").read_text()
    assert f"Answer to your question {qid}" in inbox and "Otto, focus SOLID." in inbox and '"owner"' in inbox
    assert (await api.post(f"/api/questions/{qid}/answer", json={"text": "again"})).status_code == 409
    assert (await api.post("/api/questions/Q-999/answer", json={"text": "x"})).status_code == 404


async def test_a_question_is_stored_with_its_answer_and_an_empty_one_is_refused(scene: Scene) -> None:
    qid = _ask(scene)
    with pytest.raises(Refusal, match="empty"):
        scene.orch.tools.ask_owner(scene.orch.store.get_agent(DIEGO), "  ")
    store = scene.orch.store
    assert store.get_question(qid).open and (store.root / "questions" / f"{qid}.md").exists()


def test_the_cli_answers_with_the_factory_stopped(cloned_factory: FactoryStore, build_scene: BuildScene) -> None:
    scene = build_scene(cloned_factory, default=echo)
    qid = _ask(scene)
    result = CliRunner().invoke(cli, ["questions", "-f", str(cloned_factory.root)])
    assert qid in result.output and "Sofia" in result.output
    result = CliRunner().invoke(cli, ["answer", qid, "Use Otto.", "-f", str(cloned_factory.root)])
    assert result.exit_code == 0, result.output
    assert cloned_factory.get_question(qid).answer == "Use Otto."
    assert any("Use Otto." in m.text for m in scene.orch.mailbox.pending_ones(SOFIA))


async def test_an_agent_with_an_open_question_is_not_counted_as_idle(scene: Scene) -> None:
    orch = scene.orch
    orch.store.save_factory(replace(orch.store.load_factory(), idle_max_hours=1))
    diego = orch.store.get_agent(DIEGO)
    orch.tools.ask_owner(diego, "Should the export include archived items?")
    orch.idleness.check(START)
    assert DIEGO not in orch.idleness.check(START + timedelta(hours=3))


def test_an_open_question_becomes_a_notification(scene: Scene) -> None:
    assert "question" in EVENTS
    notice = scene.orch.notifier.classify(
        Event("question", {"question": "Q-001", "agent": SOFIA, "text": "Who reviews?", "open": True})
    )
    assert notice is not None and notice.event == "question" and "Sofia asks you" in notice.title
    assert scene.orch.notifier.classify(Event("question", {"question": "Q-001", "open": False})) is None


async def test_the_validator_groups_are_edited_from_the_panel(scene: Scene, api: httpx.AsyncClient) -> None:
    r = await api.put("/api/factory/validators/qa", json={"members": [DIEGO, DIEGO]})
    assert r.status_code == 200 and r.json() == {"qa": [DIEGO]}
    assert (await api.get("/api/factory")).json()["qa"] == [DIEGO]
    assert (await api.put("/api/factory/validators/reviewers", json={"members": []})).json() == {"reviewers": []}
    assert (await api.put("/api/factory/validators/boss", json={"members": [DIEGO]})).status_code == 400
    assert (await api.put("/api/factory/validators/qa", json={"members": ["ghost"]})).status_code == 400


def test_the_admin_overview_lists_open_questions(scene: Scene) -> None:
    qid = _ask(scene, "Hire a React reviewer?")
    text = overview(scene.orch.store)
    assert "Questions for you" in text and f"{qid} from Sofia: Hire a React reviewer?" in text
