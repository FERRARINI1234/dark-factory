"""Questions from the agents to the owner: list them and answer one."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from dark_factory.admin.questions import QuestionClosed, Questions
from dark_factory.api.deps import orchestrator
from dark_factory.domain.models import Question
from dark_factory.orchestrator.runtime import Orchestrator
from dark_factory.store.factory_store import NotFound

router = APIRouter(prefix="/api")
Orch = Annotated[Orchestrator, Depends(orchestrator)]


class Answer(BaseModel):
    text: str


def question_view(orch: Orchestrator, q: Question) -> dict[str, Any]:
    names = {a.uuid: a.name for a in orch.store.list_agents()}
    return {
        "id": q.id,
        "agent": q.agent,
        "agent_name": names.get(q.agent, q.agent),
        "spec": q.spec,
        "text": q.text,
        "created_at": q.created_at.isoformat(),
        "answer": q.answer,
        "answered_at": q.answered_at.isoformat() if q.answered_at else None,
    }


@router.get("/questions")
async def questions(orch: Orch, open: bool = False) -> list[dict[str, Any]]:
    found = [q for q in orch.store.list_questions() if q.open or not open]
    return [question_view(orch, q) for q in found]


@router.post("/questions/{question_id}/answer")
async def answer(orch: Orch, question_id: str, a: Answer) -> dict[str, Any]:
    try:
        q = Questions(orch.store, orch.mailbox).answer(question_id, a.text)
    except NotFound as exc:
        raise HTTPException(404, str(exc)) from exc
    except QuestionClosed as exc:
        raise HTTPException(409, str(exc)) from exc
    orch.events.publish("question", question=q.id, agent=q.agent, spec=q.spec, open=False)
    return question_view(orch, q)
