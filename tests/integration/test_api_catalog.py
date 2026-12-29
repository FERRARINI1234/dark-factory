"""Panel API for building the team: roles, skills, MCP servers, importing from this machine, the Supervisor,
removing agents and the Files labels."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from dataclasses import replace
from pathlib import Path

import httpx
import pytest

from dark_factory.api.app import create_app
from dark_factory.store.factory_store import FactoryStore
from tests.support.orchestration import BuildScene, Scene, echo
from tests.support.team import DIEGO, OTTO, SOFIA


@pytest.fixture
def scene(cloned_factory: FactoryStore, build_scene: BuildScene) -> Scene:
    return build_scene(cloned_factory, default=echo)


@pytest.fixture
async def api(scene: Scene) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=create_app(scene.orch))
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
        yield c


async def test_roles_are_created_from_a_template_uploaded_and_deleted(api: httpx.AsyncClient) -> None:
    assert "spec-specialist" in {t["name"] for t in (await api.get("/api/roles/templates")).json()}
    assert (await api.post("/api/roles", json={"name": "Writer", "template": "spec-specialist"})).json() == {
        "name": "writer"
    }
    upload = {"filename": "ops.md", "text": "---\nname: ops\ndescription: Ops\n---\nYou run deploys.\n"}
    assert (await api.post("/api/roles/upload", json=upload)).status_code == 201
    assert (await api.post("/api/roles/upload", json=upload)).status_code == 422
    names = {r["name"] for r in (await api.get("/api/roles")).json()}
    assert {"writer", "ops"} <= names
    assert (await api.delete("/api/roles/ops")).status_code == 204
    assert (await api.delete("/api/roles/python-developer")).status_code == 422


async def test_skills_and_mcps_are_registered_and_offered(api: httpx.AsyncClient) -> None:
    body = {"name": "sql", "description": "SQL style", "body": "Use CTEs."}
    assert (await api.post("/api/skills", json=body)).status_code == 201
    upload = {"filename": "pdf/SKILL.md", "text": "---\ndescription: PDFs\n---\nRead PDFs.\n"}
    assert (await api.post("/api/skills/upload", json=upload)).json() == {"name": "pdf"}
    assert [s["name"] for s in (await api.get("/api/skills")).json()] == ["pdf", "sql"]
    literal = {"name": "gh", "server": {"command": "gh-mcp", "env": {"GITHUB_TOKEN": "ghp_x"}}}
    assert (await api.post("/api/mcps", json=literal)).status_code == 422
    safe = {"name": "gh", "server": {"command": "gh-mcp", "env": {"GITHUB_TOKEN": "${GH_TOKEN}"}}}
    assert (await api.post("/api/mcps", json=safe)).status_code == 201
    [gh] = (await api.get("/api/mcps")).json()
    assert gh["name"] == "gh" and gh["variables"] == [{"name": "GH_TOKEN", "defined": False}]
    assert (await api.delete("/api/mcps/gh")).status_code == 204


async def test_the_library_ships_with_dark_factory_and_adds_on_demand(api: httpx.AsyncClient) -> None:
    library = {s["name"]: s for s in (await api.get("/api/skills/library")).json()}
    assert {"airflow-rest-api", "dbt-medallion", "skill-creator"} <= library.keys()
    assert library["airflow-rest-api"]["added"] is False
    assert (await api.post("/api/skills/library/airflow-rest-api")).status_code == 201
    assert "airflow-rest-api" in [s["name"] for s in (await api.get("/api/skills")).json()]
    assert (await api.post("/api/skills/library/airflow-rest-api")).status_code == 422
    assert (await api.post("/api/skills/library/not-in-library")).status_code == 422
    templates = [r["name"] for r in (await api.get("/api/roles/templates")).json()]
    assert "tdd-specialist" in templates and "rag-specialist" in templates
    made = await api.post("/api/roles", json={"name": "tdd-specialist", "template": "tdd-specialist"})
    assert made.status_code == 201, made.text
    again = await api.post("/api/roles", json={"name": "tdd-specialist", "template": "tdd-specialist"})
    assert again.status_code == 422


async def test_found_on_this_machine_is_listed_and_imported(
    api: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    home = tmp_path / "home"
    (home / ".claude" / "agents").mkdir(parents=True)
    (home / ".claude" / "agents" / "auditor.md").write_text("---\nname: auditor\n---\nAudit.\n")
    (home / ".claude.json").write_text(json.dumps({"mcpServers": {"docs": {"type": "http", "url": "https://d/mcp"}}}))
    monkeypatch.setattr("dark_factory.catalog.ecosystem.Path.home", lambda: home)
    found = (await api.get("/api/ecosystem")).json()
    assert [r["name"] for r in found["roles"]] == ["auditor"] and not found["roles"][0]["in_factory"]
    assert (await api.post("/api/ecosystem/import", json={"kind": "role", "name": "auditor"})).status_code == 201
    r = await api.post("/api/ecosystem/import", json={"kind": "mcp", "name": "docs"})
    assert r.json() == {"kind": "mcp", "name": "docs", "variables": []}
    assert (await api.get("/api/ecosystem")).json()["roles"][0]["in_factory"]


async def test_curator_is_set_through_the_api(api: httpx.AsyncClient, scene: Scene) -> None:
    assert (await api.put("/api/factory/curator", json={"agent": "ghost"})).status_code == 422
    assert (await api.put("/api/factory/curator", json={"agent": SOFIA})).json() == {"curator": SOFIA}
    assert (await api.get("/api/factory")).json()["curator"] == SOFIA
    assert (await api.put("/api/factory/curator", json={"agent": None})).json() == {"curator": None}


async def test_supervisor_is_set_and_an_agent_is_removed_keeping_its_name(api: httpx.AsyncClient, scene: Scene) -> None:
    assert (await api.put("/api/factory/supervisor", json={"agent": "ghost"})).status_code == 422
    assert (await api.put("/api/factory/supervisor", json={"agent": SOFIA})).json() == {"supervisor": SOFIA}
    assert (await api.delete(f"/api/agents/{SOFIA}")).status_code == 422  # manages Diego and Otto
    assert (await api.delete(f"/api/agents/{DIEGO}")).status_code == 204
    factory = (await api.get("/api/factory")).json()
    assert factory["removed_agents"] == {DIEGO: "Diego"} and OTTO in factory["reviewers"]
    tree = (await api.get("/api/files?depth=2")).json()
    agents = next(i for i in tree if i["name"] == "agents")
    assert {c["label"] for c in agents["children"]} == {"Sofia", "Otto"}


async def test_what_agents_use_is_deleted_after_they_get_another_role_or_lose_it(
    api: httpx.AsyncClient, scene: Scene
) -> None:
    store = scene.orch.store
    users = [a for a in store.list_agents() if a.role == "python-developer"]
    assert users
    assert (await api.post("/api/roles", json={"name": "backend", "template": "dev"})).status_code == 201
    assert (await api.delete("/api/roles/python-developer?replace_with=python-developer")).status_code == 422
    assert (await api.delete("/api/roles/python-developer?replace_with=backend")).status_code == 204
    assert {store.get_agent(a.uuid).role for a in users} == {"backend"}

    await api.post("/api/skills", json={"name": "sql", "description": "", "body": "Use CTEs."})
    await api.post("/api/mcps", json={"name": "docs", "server": {"type": "http", "url": "https://d/mcp"}})
    otto = store.get_agent(OTTO)
    store.save_agent(replace(otto, skills=("sql",), mcps=("docs",)))
    assert (await api.delete("/api/skills/sql")).status_code == 422
    assert (await api.delete("/api/skills/sql?detach=true")).status_code == 204
    assert (await api.delete("/api/mcps/docs?detach=true")).status_code == 204
    assert store.get_agent(OTTO).skills == () and store.get_agent(OTTO).mcps == ()
    assert (await api.get("/api/skills")).json() == [] and (await api.get("/api/mcps")).json() == []


async def test_the_error_of_deleting_a_role_in_use_comes_in_the_language_the_panel_sent(
    api: httpx.AsyncClient,
) -> None:
    english = await api.delete("/api/roles/python-developer")
    portuguese = await api.delete("/api/roles/python-developer", headers={"X-Language": "pt-BR"})
    assert english.status_code == portuguese.status_code == 422
    assert "give them another role first" in english.json()["detail"]
    assert "dê outra Role a eles primeiro" in portuguese.json()["detail"]


async def test_a_skill_listed_only_in_factory_md_is_deleted_from_there(api: httpx.AsyncClient, scene: Scene) -> None:
    store = scene.orch.store
    store.save_factory(replace(store.load_factory(), available_skills=("legacy",)))
    assert (await api.delete("/api/skills/legacy")).status_code == 204
    assert store.load_factory().available_skills == ()
