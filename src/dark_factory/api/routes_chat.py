"""The chat: the single conversation with the factory, the assistant's settings and the Allow/Deny answers."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from dark_factory.api.deps import orchestrator
from dark_factory.chat.history import UnknownConversation
from dark_factory.chat.permissions import UnknownPermission
from dark_factory.i18n import t
from dark_factory.orchestrator.runtime import Orchestrator

router = APIRouter(prefix="/api")
Orch = Annotated[Orchestrator, Depends(orchestrator)]


class Said(BaseModel):
    text: str


class Decision(BaseModel):
    allow: bool


class Settings(BaseModel):
    provider: str
    model: str
    mode: str


@router.get("/chat")
async def conversation(orch: Orch, limit: int = 400) -> dict[str, Any]:
    return {"entries": orch.chat.log.read(limit), "assistant": orch.assistant.describe()}


@router.post("/chat", status_code=202)
async def say(orch: Orch, s: Said) -> dict[str, Any]:
    try:
        return await orch.chat.post(s.text)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/chat/permissions/{key}")
async def decide(orch: Orch, key: str, d: Decision) -> dict[str, bool]:
    try:
        orch.permissions.decide(key, d.allow)
    except UnknownPermission as exc:
        raise HTTPException(409, str(exc)) from exc
    return {"allow": d.allow}


@router.get("/assistant")
async def assistant(orch: Orch) -> dict[str, Any]:
    return orch.assistant.describe()


@router.put("/assistant")
async def configure(orch: Orch, s: Settings) -> dict[str, Any]:
    try:
        await orch.assistant.configure(s.provider, s.model, s.mode)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return orch.assistant.describe()


@router.get("/chat/conversations")
async def conversations(orch: Orch) -> list[dict[str, Any]]:
    return orch.history.conversations()


@router.post("/chat/conversations", status_code=201)
async def start(orch: Orch) -> list[dict[str, Any]]:
    await orch.history.start()
    return orch.history.conversations()


@router.post("/chat/conversations/{conversation}/open")
async def open_conversation(orch: Orch, conversation: str) -> list[dict[str, Any]]:
    try:
        await orch.history.open(conversation)
    except UnknownConversation as exc:
        raise HTTPException(404, t("Conversation not found.")) from exc
    return orch.history.conversations()


@router.delete("/chat/conversations/{conversation}")
async def delete_conversation(orch: Orch, conversation: str) -> list[dict[str, Any]]:
    try:
        await orch.history.delete(conversation)
    except UnknownConversation as exc:
        raise HTTPException(404, t("Conversation not found.")) from exc
    return orch.history.conversations()
