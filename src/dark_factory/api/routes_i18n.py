"""The panel's language: which ones exist, the default for this machine and factory, and each catalog."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from starlette.types import ASGIApp, Receive, Scope, Send

from dark_factory import i18n
from dark_factory.api.deps import orchestrator
from dark_factory.i18n import t
from dark_factory.orchestrator.runtime import Orchestrator

router = APIRouter(prefix="/api")
HEADER = b"x-language"


Orch = Annotated[Orchestrator, Depends(orchestrator)]


def panel_default(factory_language: str) -> str:
    """The machine's choice if it made one; else the factory's language when there is a catalog for it."""
    if i18n.machine_language() != i18n.BASE:
        return i18n.machine_language()
    return i18n.normalize(factory_language) or i18n.BASE


@router.get("/i18n")
async def languages(orch: Orch) -> dict[str, Any]:
    return {"languages": i18n.available(), "default": panel_default(orch.store.load_factory().language)}


@router.get("/i18n/{code}")
async def language_catalog(code: str) -> dict[str, str]:
    if code not in i18n.available():
        raise HTTPException(404, t("unknown language"))
    return i18n.catalog(code)


class LanguageMiddleware:
    """Each request runs in the language the panel sent (X-Language), so the errors of the rules come back in it."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        code = dict(scope.get("headers") or []).get(HEADER) if scope["type"] == "http" else None
        if not code:
            await self.app(scope, receive, send)
            return
        token = i18n.language.set(i18n.normalize(code.decode("latin-1")))
        try:
            await self.app(scope, receive, send)
        finally:
            i18n.language.reset(token)
