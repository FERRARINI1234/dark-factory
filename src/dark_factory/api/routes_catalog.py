"""Panel routes for the team's building blocks: roles, skills, MCP servers, what exists on this machine, the
Supervisor and removing an agent. Every write goes through CatalogService or AdminService."""

from __future__ import annotations

import asyncio
import json
import os
import re
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from dark_factory.admin.catalog_service import CatalogService
from dark_factory.admin.removal import AgentRemoval, RemovalRefused
from dark_factory.admin.service import AdminService, InvalidManagement
from dark_factory.api.deps import orchestrator
from dark_factory.catalog.mcps import McpError
from dark_factory.catalog.roles import Catalog, RoleNotFound
from dark_factory.catalog.skill_source import Bundle, SourceError, fetch
from dark_factory.catalog.skills import SkillError
from dark_factory.i18n import t
from dark_factory.orchestrator.runtime import Orchestrator
from dark_factory.store.factory_store import NotFound

router = APIRouter(prefix="/api")
Orch = Annotated[Orchestrator, Depends(orchestrator)]
REFUSED = (ValueError, RoleNotFound, SkillError, McpError, InvalidManagement)


class NewRole(BaseModel):
    name: str
    description: str = ""
    body: str = ""
    template: str | None = None


class Upload(BaseModel):
    filename: str
    text: str


class SkillData(BaseModel):
    name: str
    description: str = ""
    body: str


class SkillSource(BaseModel):
    source: str


class SkillImport(BaseModel):
    source: str
    version: str
    agents: list[str] = []


class McpData(BaseModel):
    name: str
    server: dict[str, Any]


class Importing(BaseModel):
    kind: str
    name: str
    source: str | None = None


class AgentChoice(BaseModel):
    agent: str | None = None


def _do(action: Any) -> Any:
    try:
        return action()
    except RoleNotFound as exc:
        raise HTTPException(404, t("role {exc} not found", exc=exc)) from exc
    except REFUSED as exc:
        raise HTTPException(422, str(exc)) from exc


# ---------- roles ----------
class AgentTemplateData(BaseModel):
    text: str


@router.get("/roles/template")
async def agent_template(orch: Orch) -> dict[str, Any]:
    template = CatalogService(orch.store).agent_template()
    if template is None:
        return {"text": "", "body": "", "sections": []}
    return {"text": template.text, "body": template.body, "sections": list(template.sections)}


@router.put("/roles/template")
async def set_agent_template(orch: Orch, d: AgentTemplateData) -> dict[str, Any]:
    template = _do(lambda: CatalogService(orch.store).set_agent_template(d.text))
    return {"sections": list(template.sections)}


@router.delete("/roles/template", status_code=204)
async def clear_agent_template(orch: Orch) -> None:
    _do(lambda: CatalogService(orch.store).clear_agent_template())


@router.get("/roles/templates")
async def role_templates(orch: Orch) -> list[dict[str, str]]:
    return [{"name": r.name, "description": r.description} for r in Catalog(orch.store.load_factory()).templates()]


@router.post("/roles", status_code=201)
async def new_role(orch: Orch, d: NewRole) -> dict[str, str]:
    role = _do(lambda: CatalogService(orch.store).new_role(d.name, d.description, d.body, d.template))
    return {"name": role.name}


@router.post("/roles/upload", status_code=201)
async def upload_role(orch: Orch, d: Upload) -> dict[str, str]:
    return {"name": _do(lambda: CatalogService(orch.store).upload_role(d.text, d.filename)).name}


@router.delete("/roles/{name}", status_code=204)
async def delete_role(orch: Orch, name: str, replace_with: str | None = None) -> None:
    _do(lambda: CatalogService(orch.store).delete_role(name, replace_with))


# ---------- skills ----------
def _skill(s: Any, agents: list[Any]) -> dict[str, Any]:
    return {
        "name": s.name,
        "description": s.description,
        "body": s.body,
        "has_file": s.path is not None,
        "used_by": [a.name for a in agents if s.name in a.skills],
        "files": s.files(),
    }


@router.get("/skills")
async def skills(orch: Orch) -> list[dict[str, Any]]:
    agents = orch.store.list_agents()
    return [_skill(s, agents) for s in CatalogService(orch.store).skills.list_all()]


@router.get("/skills/library")
async def skill_library(orch: Orch) -> list[dict[str, Any]]:
    have = set(CatalogService(orch.store).skills.names())
    return [
        {"name": s.name, "description": s.description, "added": s.name in have}
        for s in CatalogService(orch.store).skills.library()
    ]


@router.post("/skills/library/{name}", status_code=201)
async def add_skill_from_library(orch: Orch, name: str) -> dict[str, str]:
    return {"name": _do(lambda: CatalogService(orch.store).add_skill_from_library(name)).name}


@router.post("/skills", status_code=201)
async def new_skill(orch: Orch, d: SkillData) -> dict[str, str]:
    return {"name": _do(lambda: CatalogService(orch.store).save_skill(d.name, d.description, d.body, new=True)).name}


@router.put("/skills/{name}")
async def edit_skill(orch: Orch, name: str, d: SkillData) -> dict[str, str]:
    return {"name": _do(lambda: CatalogService(orch.store).save_skill(name, d.description, d.body)).name}


@router.post("/skills/upload", status_code=201)
async def upload_skill(orch: Orch, d: Upload) -> dict[str, str]:
    return {"name": _do(lambda: CatalogService(orch.store).upload_skill(d.text, d.filename)).name}


PREVIEW_LIMIT = 100_000


async def _fetch(source: str, version: str | None = None) -> Bundle:
    try:
        return await asyncio.to_thread(fetch, source, version)
    except (SourceError, OSError) as exc:
        raise HTTPException(422, str(exc)) from exc


def _text(content: bytes) -> str | None:
    try:
        return content[:PREVIEW_LIMIT].decode("utf-8")
    except UnicodeDecodeError:
        return None


@router.post("/skills/preview")
async def preview_skill(orch: Orch, d: SkillSource) -> dict[str, Any]:
    """What importing this would bring, with the text of each file so that it can be read first."""
    bundle = await _fetch(d.source)
    return {
        "name": bundle.name,
        "description": bundle.description,
        "version": bundle.version,
        "exists": bundle.name in CatalogService(orch.store).skills.names(),
        "files": [
            {"path": path, "size": len(content), "script": _is_script(path, content), "text": _text(content)}
            for path, content in sorted(bundle.files.items(), key=lambda f: (f[0] != "SKILL.md", f[0]))
        ],
    }


def _is_script(path: str, content: bytes) -> bool:
    return content.startswith(b"#!") or path.startswith("scripts/") or path.endswith(SCRIPT_SUFFIXES)


SCRIPT_SUFFIXES = (".py", ".sh", ".js", ".mjs", ".ts", ".ps1", ".rb", ".pl", ".bat", ".cmd")


@router.post("/skills/import", status_code=201)
async def import_skill(orch: Orch, d: SkillImport) -> dict[str, str]:
    bundle = await _fetch(d.source, d.version)
    return {"name": _do(lambda: CatalogService(orch.store).import_skill(bundle, tuple(d.agents))).name}


@router.delete("/skills/{name}", status_code=204)
async def delete_skill(orch: Orch, name: str, detach: bool = False) -> None:
    _do(lambda: CatalogService(orch.store).delete_skill(name, detach))


# ---------- MCP servers ----------
@router.get("/mcps")
async def mcps(orch: Orch) -> list[dict[str, Any]]:
    agents = orch.store.list_agents()
    return [
        {"name": n, "server": s, "used_by": [a.name for a in agents if n in a.mcps], "variables": _variables(s)}
        for n, s in sorted(CatalogService(orch.store).mcps().items())
    ]


@router.post("/mcps", status_code=201)
async def new_mcp(orch: Orch, d: McpData) -> dict[str, Any]:
    return _do(lambda: CatalogService(orch.store).save_mcp(d.name, d.server, new=True))  # type: ignore[no-any-return]


@router.put("/mcps/{name}")
async def edit_mcp(orch: Orch, name: str, d: McpData) -> dict[str, Any]:
    return _do(lambda: CatalogService(orch.store).save_mcp(name, d.server))  # type: ignore[no-any-return]


@router.delete("/mcps/{name}", status_code=204)
async def delete_mcp(orch: Orch, name: str, detach: bool = False) -> None:
    _do(lambda: CatalogService(orch.store).delete_mcp(name, detach))


# ---------- what already exists on this machine ----------
@router.get("/ecosystem")
async def ecosystem(orch: Orch) -> dict[str, list[dict[str, Any]]]:
    service = CatalogService(orch.store)
    have = {
        "role": {r.name for r in service.roles.list_all()},
        "skill": set(service.skills.names()),
        "mcp": set(service.mcps()),
    }
    found = service.ecosystem().all()
    return {
        group: [
            {
                "name": f.name,
                "description": f.description,
                "provider": f.provider,
                "source": f.source,
                "in_factory": f.name in have[f.kind],
            }
            for f in items
        ]
        for group, items in found.items()
    }


@router.post("/ecosystem/import", status_code=201)
async def import_found(orch: Orch, d: Importing) -> dict[str, Any]:
    done = _do(lambda: CatalogService(orch.store).import_found(d.kind, d.name, d.source))
    return {"kind": done.kind, "name": done.name, "variables": list(done.variables)}


# ---------- team ----------
@router.put("/factory/supervisor")
async def set_supervisor(orch: Orch, d: AgentChoice) -> dict[str, str | None]:
    return {"supervisor": _do(lambda: AdminService(orch.store).set_supervisor(d.agent))}


@router.put("/factory/curator")
async def set_curator(orch: Orch, d: AgentChoice) -> dict[str, str | None]:
    return {"curator": _do(lambda: AdminService(orch.store).set_curator(d.agent))}


@router.delete("/agents/{agent_uuid}", status_code=204)
async def remove_agent(orch: Orch, agent_uuid: str) -> None:
    try:
        agent = await AgentRemoval(orch.store, orch.supervisor.close).remove(agent_uuid)
    except NotFound as exc:
        raise HTTPException(404, t("agent not found")) from exc
    except RemovalRefused as exc:
        raise HTTPException(422, str(exc)) from exc
    orch.events.publish("agent", agent=agent.uuid, action="removed", by="owner")


_PLACEHOLDER = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


def _variables(server: dict[str, Any]) -> list[dict[str, Any]]:
    """The ${NAME} the server needs and whether each is defined where the factory runs."""
    names = sorted(set(_PLACEHOLDER.findall(json.dumps(server))))
    return [{"name": n, "defined": n in os.environ} for n in names]
