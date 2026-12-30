"""Factory catalogs: roles (own + templates), skills, MCP servers and what exists on this machine."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dark_factory.catalog.ecosystem import Ecosystem, importable_mcp
from dark_factory.catalog.mcps import McpError, expand, normalize
from dark_factory.catalog.roles import Catalog
from dark_factory.catalog.skills import SkillCatalog, SkillError
from dark_factory.domain.models import Agent, Factory, Provider
from dark_factory.prompting.compose import SessionContext, compose_context


def _factory(tmp_path: Path, **kw: object) -> Factory:
    return Factory(root=tmp_path, name="F", target_repo=str(tmp_path / "target"), **kw)  # type: ignore[arg-type]


def _agent(**kw: object) -> Agent:
    base: dict[str, object] = {"uuid": "u1", "name": "Ana", "title": "Dev", "provider": Provider.CLAUDE, "model": "m"}
    return Agent(**{**base, "role": "dev", **kw})  # type: ignore[arg-type]


def test_a_clean_factory_lists_no_role_but_offers_the_templates(tmp_path: Path) -> None:
    cat = Catalog(_factory(tmp_path))
    assert cat.list_all() == []
    assert {"supervisor", "dev", "spec-specialist", "curador"} <= {r.name for r in cat.templates()}
    assert cat.resolver("supervisor").name == "supervisor"


def test_new_role_from_a_template_or_blank_and_delete_only_when_unused(tmp_path: Path) -> None:
    cat = Catalog(_factory(tmp_path))
    lead = cat.new_role("Tech Lead", template="supervisor")
    assert lead.name == "tech-lead" and "Supervisor" in lead.body
    blank = cat.new_role("writer", "Writes docs", "You write docs.")
    assert [r.name for r in cat.list_all()] == ["tech-lead", "writer"]
    with pytest.raises(ValueError, match="already a role"):
        cat.new_role("writer", body="x")
    with pytest.raises(ValueError, match="needs a body"):
        cat.new_role("empty")
    with pytest.raises(ValueError, match="used by Ana"):
        cat.delete(blank, [_agent(role="writer")])
    cat.delete(blank, [])
    assert [r.name for r in cat.list_all()] == ["tech-lead"]


def test_editing_a_template_copies_it_into_the_factory(tmp_path: Path) -> None:
    cat = Catalog(_factory(tmp_path))
    role = cat.resolver("dev")
    cat.save_text(role, "---\nname: dev\n---\nMine.\n")
    assert (tmp_path / "roles" / "dev.md").exists() and cat.resolver("dev").body.strip() == "Mine."
    assert "Mine." not in Catalog(_factory(tmp_path / "other")).resolver("dev").body


def test_skills_are_files_and_their_body_goes_into_the_context(tmp_path: Path) -> None:
    skills = SkillCatalog(_factory(tmp_path, available_skills=("legacy",)))
    skills.save("sql", "SQL style", "Always use CTEs.", new=True)
    with pytest.raises(SkillError, match="already a skill"):
        skills.save("sql", "", "x", new=True)
    with pytest.raises(SkillError, match="invalid name"):
        skills.save("Bad Name", "", "x")
    assert skills.names() == ["legacy", "sql"]
    # a described skill is only listed; one without a description goes into the context whole
    skills.save("rules", "", "Small commits.", new=True)
    assert skills.texts(["sql", "rules", "legacy"]) == {"rules": "Small commits."}
    assert skills.index(["sql", "rules", "legacy"]) == {"sql": "SQL style"}
    assert skills.read("sql") == "Always use CTEs."
    with pytest.raises(SkillError, match="used by Ana"):
        skills.delete("sql", [_agent(skills=("sql",))])
    agent = _agent(skills=("sql", "rules"))
    ctx = SessionContext(
        agent,
        Catalog(_factory(tmp_path)).resolver("dev"),
        "",
        None,
        (),
        skills=skills.texts(agent.skills),
        skill_index=skills.index(agent.skills),
    )
    text = compose_context(ctx)
    assert "- `sql`: SQL style" in text and "Always use CTEs." not in text
    assert "# Skill: rules\n\nSmall commits." in text


def test_mcp_servers_refuse_literal_secrets_and_expand_references() -> None:
    server = normalize("ctx", {"url": "https://x.dev/mcp", "headers": {"Authorization": "${CTX_TOKEN}"}})
    assert server == {"type": "http", "url": "https://x.dev/mcp", "headers": {"Authorization": "${CTX_TOKEN}"}}
    with pytest.raises(McpError, match=r"\$\{GH_GITHUB_TOKEN\}"):
        normalize("gh", {"command": "gh-mcp", "env": {"GITHUB_TOKEN": "ghp_literal"}})
    with pytest.raises(McpError, match="needs a command"):
        normalize("x", {"type": "stdio"})
    assert expand(server, {"CTX_TOKEN": "s3cret"})["headers"]["Authorization"] == "s3cret"


def test_the_machine_ecosystem_is_found_and_imported_without_secrets(tmp_path: Path) -> None:
    home, repo = tmp_path / "home", tmp_path / "repo"
    (home / ".claude" / "agents").mkdir(parents=True)
    (home / ".claude" / "agents" / "reviewer.md").write_text("---\nname: rev\ndescription: Reviews\n---\nReview.\n")
    (home / ".claude" / "skills" / "pdf").mkdir(parents=True)
    (home / ".claude" / "skills" / "pdf" / "SKILL.md").write_text("---\nname: pdf\ndescription: PDFs\n---\nRead.\n")
    (repo / ".cursor").mkdir(parents=True)
    servers = {"mcpServers": {"gh": {"command": "gh-mcp", "env": {"GITHUB_TOKEN": "ghp_x", "MODE": "ro"}}}}
    (repo / ".cursor" / "mcp.json").write_text(json.dumps(servers))
    e = Ecosystem(str(repo), home)
    assert [(f.name, f.provider) for f in e.roles()] == [("rev", "claude")]
    assert [f.name for f in e.skills()] == ["pdf"]
    [gh] = e.mcps()
    server, variables = importable_mcp(gh)
    assert server["env"] == {"GITHUB_TOKEN": "${GH_GITHUB_TOKEN}", "MODE": "ro"} and variables == ["GH_GITHUB_TOKEN"]
    assert "ghp_x" not in json.dumps(server)


def test_secrets_in_a_url_query_are_refused_or_scrubbed_and_own_servers_are_hidden(tmp_path: Path) -> None:
    with pytest.raises(McpError, match="api_key"):
        normalize("search", {"url": "https://s.example/mcp?api_key=abc&region=eu"})
    assert normalize("search", {"url": "https://s.example/mcp?api_key=${SEARCH_API_KEY}"})["url"].endswith("KEY}")
    home = tmp_path / "home"
    home.mkdir()
    servers = {
        "dark-factory-admin": {"type": "http", "url": "http://127.0.0.1:7800/admin/secret-token"},
        "search": {"type": "http", "url": "https://s.example/mcp?api_key=abc&region=eu"},
    }
    (home / ".claude.json").write_text(json.dumps({"mcpServers": servers}))
    found = Ecosystem(None, home).mcps()
    assert [f.name for f in found] == ["search"]
    assert found[0].description == "https://s.example/mcp"
    server, variables = importable_mcp(found[0])
    assert server["url"] == "https://s.example/mcp?api_key=${SEARCH_API_KEY}&region=eu"
    assert variables == ["SEARCH_API_KEY"]
