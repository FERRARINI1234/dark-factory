"""The single conversation: the assistant (a CLI session), @mentions, questions, notices and permissions."""

from __future__ import annotations

from dataclasses import replace

from dark_factory.admin.questions import Questions
from dark_factory.chat.permissions import TOOL
from dark_factory.domain.models import Agent
from dark_factory.orchestrator.runtime import Orchestrator
from dark_factory.providers.base import AdapterEvent, SessionSpec
from dark_factory.store.factory_store import FactoryStore
from tests.support.orchestration import BuildScene, Scene
from tests.support.team import DIEGO, OTTO


def _kinds(scene: Scene, kind: str) -> list[dict]:  # type: ignore[type-arg]
    return [e for e in scene.orch.chat.log.read() if e["kind"] == kind]


async def _answers(orch: Orchestrator, spec: SessionSpec, msg: str) -> list[AdapterEvent]:
    return [
        AdapterEvent("tool", {"name": "mcp__dark-factory-admin__admin_status"}),
        AdapterEvent("text", {"text": f"got: {msg}"}),
    ]


async def test_without_mentions_the_owner_talks_to_the_assistant_which_resumes_its_session(
    cloned_factory: FactoryStore, build_scene: BuildScene
) -> None:
    scene = build_scene(cloned_factory, assistant=_answers)
    await scene.orch.chat.post("How is the factory?")
    await scene.until(lambda: bool(_kinds(scene, "assistant")))
    assert _kinds(scene, "assistant")[0]["text"] == "got: How is the factory?"
    assert _kinds(scene, "tool")[0]["text"].endswith("admin_status")
    first = scene.sessions["assistant"][0]
    assert first._spec is not None and first._spec.cwd == cloned_factory.root and first._spec.resume_id is None
    await scene.orch.assistant.configure("claude", "opus", "plan")
    await scene.orch.chat.post("again")
    await scene.until(lambda: len(_kinds(scene, "assistant")) == 2)
    second = scene.sessions["assistant"][1]
    assert second._spec is not None and second._spec.resume_id == "fake-assistant"
    assert second._spec.mode == "plan" and second._spec.model == "opus"
    await scene.orch.history.start()
    await scene.orch.chat.post("fresh")
    await scene.until(lambda: len(_kinds(scene, "assistant")) == 1)
    assert scene.sessions["assistant"][2]._spec.resume_id is None  # type: ignore[union-attr]


async def test_a_mention_goes_straight_to_the_agent_and_its_answer_comes_back_to_the_stream(
    cloned_factory: FactoryStore, build_scene: BuildScene
) -> None:
    async def diego(orch: Orchestrator, me: Agent, msg: str) -> list[AdapterEvent]:
        return [AdapterEvent("text", {"text": "On it."})]

    scene = build_scene(cloned_factory, {"Diego": diego}, assistant=_answers)
    await scene.orch.chat.post("@diego please look at the export")
    await scene.until(lambda: bool(_kinds(scene, "agent")))
    reply = _kinds(scene, "agent")[0]
    assert reply["agent"] == DIEGO and reply["text"] == "On it."
    assert "please look at the export" in scene.sessions["Diego"][0].received[0]
    assert "assistant" not in scene.sessions and _kinds(scene, "owner")[0]["data"]["to"] == [DIEGO]
    await scene.wait_quiet()
    assert DIEGO not in scene.orch.chat.following


def test_mentions_prefer_the_longer_name_and_ignore_inactive_agents(cloned_factory: FactoryStore) -> None:
    from tests.support.orchestration import build

    store = cloned_factory
    store.save_agent(replace(store.get_agent(OTTO), name="Diego Lima"))
    room = build(store, {}).orch.chat
    assert [a.uuid for a in room.mentioned("@Diego Lima and @diego, check")] == [OTTO, DIEGO]
    assert room.mentioned("mail diego@example.com") == []
    store.save_agent(replace(store.get_agent(DIEGO), active=False))
    assert [a.uuid for a in room.mentioned("@Diego Lima and @Diego")] == [OTTO]


async def test_an_agents_question_shows_in_the_stream_and_the_answer_reaches_it(
    cloned_factory: FactoryStore, build_scene: BuildScene
) -> None:
    async def diego(orch: Orchestrator, me: Agent, msg: str) -> list[AdapterEvent]:
        if "Which format?" not in msg and "JSON" not in msg:
            orch.tools.ask_owner(me, "Which format?")
        return []

    scene = build_scene(cloned_factory, {"Diego": diego})
    await scene.orch.chat.post("@Diego export the trace")
    await scene.until(lambda: bool(_kinds(scene, "question")))
    question = _kinds(scene, "question")[0]
    assert question["agent"] == DIEGO and question["text"] == "Which format?"
    q = Questions(scene.orch.store, scene.orch.mailbox).answer(question["data"]["question"], "JSON")
    scene.orch.events.publish("question", question=q.id, agent=q.agent, spec=q.spec, open=False)
    await scene.until(lambda: any("JSON" in m for m in scene.sessions["Diego"][-1].received))
    assert _kinds(scene, "answered")


async def test_the_assistant_waits_for_allow_or_deny_unless_it_runs_without_asking(
    cloned_factory: FactoryStore, build_scene: BuildScene
) -> None:
    async def edits(orch: Orchestrator, spec: SessionSpec, msg: str) -> list[AdapterEvent]:
        if spec.ask is None:
            return [AdapterEvent("text", {"text": "edited without asking"})]
        allowed = await spec.ask({"tool_name": "Write", "input": {"file_path": "a.py"}})
        return [AdapterEvent("text", {"text": "edited" if allowed else "not edited"})]

    scene = build_scene(cloned_factory, assistant=edits)
    await scene.orch.assistant.configure("antigravity", "gemini", "default")
    await scene.orch.chat.post("edit a.py")
    await scene.until(lambda: bool(_kinds(scene, "permission")))
    asked = _kinds(scene, "permission")[0]
    assert asked["data"]["tool"] == "Write" and not _kinds(scene, "assistant") and scene.orch.assistant.busy
    scene.orch.permissions.decide(asked["data"]["permission"], True)
    await scene.until(lambda: bool(_kinds(scene, "assistant")))
    assert _kinds(scene, "assistant")[0]["text"] == "edited"

    scene.orch.assistant.connect("http://127.0.0.1:1/admin/t", "http://127.0.0.1:1/assistant/t")
    await scene.orch.assistant.configure("claude", "sonnet", "manual")
    await scene.orch.chat.post("again")
    await scene.until(lambda: len(_kinds(scene, "assistant")) == 2)
    claude = scene.sessions["assistant"][-1]._spec
    assert claude is not None and claude.permission_tool == TOOL and "dark-factory-admin" in claude.mcp_servers
    await scene.orch.assistant.configure("claude", "sonnet", "bypassPermissions")
    await scene.orch.chat.post("and again")
    await scene.until(lambda: len(_kinds(scene, "assistant")) == 3)
    assert scene.sessions["assistant"][-1]._spec.permission_tool is None  # type: ignore[union-attr]


async def test_a_spec_without_pr_reviewer_waits_for_the_owner_unless_the_assistant_runs_unattended(
    cloned_factory: FactoryStore, build_scene: BuildScene
) -> None:
    store = cloned_factory
    store.save_factory(replace(store.load_factory(), reviewers=()))
    scene = build_scene(store)
    scene.orch.events.publish("approval", spec="SPEC-001", decision="awaiting_owner", reasons=["no PR reviewer"])
    notice = _kinds(scene, "notice")[-1]
    assert notice["data"]["event"] == "awaiting_owner" and scene.orch.flow.reviews == []  # type: ignore[attr-defined]
    await scene.orch.assistant.configure("claude", "sonnet", "bypassPermissions")
    scene.orch.events.publish("approval", spec="SPEC-002", decision="awaiting_owner", reasons=["no PR reviewer"])
    await scene.until(lambda: bool(scene.orch.flow.reviews))  # type: ignore[attr-defined]
    assert scene.orch.flow.reviews == [("SPEC-002", True, "")]  # type: ignore[attr-defined]
    assert _kinds(scene, "notice")[-1]["data"]["event"] == "auto"


async def test_requests_and_drafts_show_as_notices(cloned_factory: FactoryStore, build_scene: BuildScene) -> None:
    from dark_factory.admin.service import AdminService

    scene = build_scene(cloned_factory)
    AdminService(scene.orch.store).submit_request("Export", "as JSON", source="cli", assignee="Diego", writer="Otto")
    scene.orch.intake.deliver_pending()
    assert 'Request "Export" (cli) went to Otto.' in _kinds(scene, "notice")[-1]["text"]
    otto = scene.orch.store.get_agent(OTTO)
    scene.orch.tools.create_spec(otto, "Export", "as JSON", "goal", "done", generic=True, owner="Diego")
    draft = _kinds(scene, "notice")[-1]
    assert draft["data"]["event"] == "draft" and "by Otto for Diego" in draft["text"]


async def test_conversations_start_open_and_delete_each_with_its_own_session(
    cloned_factory: FactoryStore, build_scene: BuildScene
) -> None:
    scene = build_scene(cloned_factory, assistant=_answers)
    history = scene.orch.history
    assert history.conversations() == []
    await scene.orch.chat.post("first topic")
    await scene.until(lambda: bool(_kinds(scene, "assistant")))
    await history.start()
    assert scene.orch.chat.log.read() == []
    [old] = history.conversations()
    assert old["id"] != "current" and old["title"] == "first topic" and old["count"] == 3
    await scene.orch.chat.post("second topic")
    await scene.until(lambda: bool(_kinds(scene, "assistant")))
    assert [c["title"] for c in history.conversations()] == ["second topic", "first topic"]
    await history.open(old["id"])
    assert scene.orch.chat.log.read()[0]["text"] == "first topic"
    await scene.orch.chat.post("back")
    await scene.until(lambda: len(_kinds(scene, "assistant")) == 2)
    assert scene.sessions["assistant"][-1]._spec.resume_id == "fake-assistant"  # type: ignore[union-attr]
    [current, other] = history.conversations()
    assert current["id"] == "current" and other["title"] == "second topic"
    await history.delete(other["id"])
    await history.delete("current")
    assert history.conversations() == [] and scene.orch.chat.log.read() == []


async def test_the_assistant_answers_in_the_panels_language(
    cloned_factory: FactoryStore, build_scene: BuildScene
) -> None:
    from dark_factory.i18n import language

    scene = build_scene(cloned_factory, assistant=_answers)
    token = language.set("pt-BR")
    try:
        await scene.orch.chat.post("oi")
        await scene.until(lambda: bool(_kinds(scene, "assistant")))
    finally:
        language.reset(token)
    context = scene.sessions["assistant"][0]._spec.context_md.read_text()  # type: ignore[union-attr]
    assert "Always answer the owner in Brazilian Portuguese" in context
    await scene.orch.chat.post("hello")
    await scene.until(lambda: len(_kinds(scene, "assistant")) == 2)
    assert len(scene.sessions["assistant"]) == 2  # the language changed: a new process on the same session
    assert scene.sessions["assistant"][1]._spec.resume_id == "fake-assistant"  # type: ignore[union-attr]
