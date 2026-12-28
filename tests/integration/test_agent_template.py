"""The factory's agent template is used by everyone who creates or changes a subagent: the panel and API, the CLI and
the admin MCP all go through the same catalog. The packaged library is copied as it is."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
from typer.testing import CliRunner

from dark_factory.catalog.roles import Catalog
from dark_factory.cli import app
from dark_factory.store.factory_store import FactoryStore
from tests.support.orchestration import BuildScene, Scene, echo

TEMPLATE = """---
name: {name}
description: "One line."
---

# {Name}

## Purpose

## Procedure

## Quality checklist

## Changelog (optional)
"""
VALID = "# Reviewer\n\n## Purpose\nWhat it is for.\n\n## Procedure\n1. Do it.\n\n## Quality checklist\n- [ ] Checked.\n"
LACKS_PROCEDURE = "# Reviewer\n\n## Purpose\nWhat it is for.\n\n## Quality checklist\n- [ ] Checked.\n"


@pytest.fixture
def scene(cloned_factory: FactoryStore, build_scene: BuildScene) -> Scene:
    return build_scene(cloned_factory, default=echo)


@pytest.fixture
async def api(scene: Scene) -> AsyncIterator[httpx.AsyncClient]:
    from dark_factory.api.app import create_app

    transport = httpx.ASGITransport(app=create_app(scene.orch))
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
        yield c


async def _set_template(api: httpx.AsyncClient) -> None:
    assert (await api.put("/api/roles/template", json={"text": TEMPLATE})).status_code == 200


async def test_the_template_is_set_read_and_removed(api: httpx.AsyncClient) -> None:
    assert (await api.get("/api/roles/template")).json() == {"text": "", "body": "", "sections": []}
    put = await api.put("/api/roles/template", json={"text": TEMPLATE})
    assert put.json()["sections"] == ["Purpose", "Procedure", "Quality checklist"]
    assert (await api.get("/api/roles/template")).json()["text"] == TEMPLATE
    assert (await api.get("/api/roles/template")).json()["body"].startswith("# {Name}")
    assert (await api.delete("/api/roles/template")).status_code == 204
    assert (await api.get("/api/roles/template")).json()["text"] == ""


async def test_a_template_needs_at_least_one_section(api: httpx.AsyncClient) -> None:
    assert (await api.put("/api/roles/template", json={"text": "no sections here"})).status_code == 422


async def test_a_new_subagent_without_a_body_starts_from_the_template(api: httpx.AsyncClient, scene: Scene) -> None:
    await _set_template(api)
    created = await api.post("/api/roles", json={"name": "reviewer-a", "description": "Reviews."})
    assert created.status_code == 201
    assert "## Quality checklist" in Catalog(scene.orch.store.load_factory()).resolver("reviewer-a").body


async def test_a_new_subagent_missing_a_section_is_refused(api: httpx.AsyncClient) -> None:
    await _set_template(api)
    refused = await api.post("/api/roles", json={"name": "reviewer-b", "description": "x", "body": LACKS_PROCEDURE})
    assert refused.status_code == 422
    assert "Procedure" in refused.json()["detail"]


async def test_an_uploaded_subagent_is_checked(api: httpx.AsyncClient) -> None:
    await _set_template(api)
    refused = await api.post(
        "/api/roles/upload", json={"filename": "r.md", "text": "---\nname: r\n---\n" + LACKS_PROCEDURE}
    )
    assert refused.status_code == 422
    ok = await api.post(
        "/api/roles/upload", json={"filename": "r.md", "text": "---\nname: r\ndescription: x\n---\n" + VALID}
    )
    assert ok.status_code == 201


async def test_an_edited_subagent_is_checked(api: httpx.AsyncClient) -> None:
    created = await api.post("/api/roles", json={"name": "reviewer-c", "description": "x", "body": VALID})
    assert created.status_code == 201
    await _set_template(api)
    refused = await api.put(
        "/api/roles/reviewer-c", json={"text": "---\nname: reviewer-c\ndescription: x\n---\n" + LACKS_PROCEDURE}
    )
    assert refused.status_code == 422
    ok = await api.put("/api/roles/reviewer-c", json={"text": "---\nname: reviewer-c\ndescription: x\n---\n" + VALID})
    assert ok.status_code == 200


async def test_a_duplicate_of_a_subagent_that_does_not_follow_the_template_is_refused(api: httpx.AsyncClient) -> None:
    assert (
        await api.post("/api/roles", json={"name": "legacy", "description": "x", "body": LACKS_PROCEDURE})
    ).status_code == 201
    await _set_template(api)
    assert (await api.post("/api/roles/legacy/duplicate", json={"suffix": "copy"})).status_code == 422


async def test_ready_made_library_entries_are_copied_as_they_are(api: httpx.AsyncClient) -> None:
    await _set_template(api)
    added = await api.post("/api/roles", json={"name": "tdd-specialist", "template": "tdd-specialist"})
    assert added.status_code == 201


async def test_clearing_the_template_stops_the_checks(api: httpx.AsyncClient) -> None:
    await _set_template(api)
    assert (await api.delete("/api/roles/template")).status_code == 204
    assert (
        await api.post("/api/roles", json={"name": "free", "description": "x", "body": "just text"})
    ).status_code == 201


def test_the_cli_sets_shows_and_clears_the_template(
    factory: FactoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("dark_factory.cli.shutil.which", lambda _: None)
    file = tmp_path / "agent.md"
    file.write_text(TEMPLATE, encoding="utf-8")
    runner = CliRunner()
    assert runner.invoke(app, ["role", "template", "set", str(file), "--factory", str(factory.root)]).exit_code == 0
    shown = runner.invoke(app, ["role", "template", "show", "--factory", str(factory.root)])
    assert shown.exit_code == 0 and "Purpose, Procedure, Quality checklist" in shown.output
    assert runner.invoke(app, ["role", "template", "clear", "--factory", str(factory.root)]).exit_code == 0
    assert (
        "no agent template" in runner.invoke(app, ["role", "template", "show", "--factory", str(factory.root)]).output
    )
