"""Writes to the factory's roles, skills and MCP servers, and imports from the CLIs on this machine. The panel,
the CLI and the admin MCP all go through here, so the rules (unique names, no secret in a file, nothing in use is
deleted) are the same everywhere."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import frontmatter

from dark_factory.catalog.agent_template import TEMPLATE_FILE, AgentTemplate
from dark_factory.catalog.ecosystem import Ecosystem, Found, importable_mcp
from dark_factory.catalog.mcps import McpError, normalize
from dark_factory.catalog.roles import Catalog, Role
from dark_factory.catalog.skill_source import Bundle, fetch
from dark_factory.catalog.skills import Skill, SkillCatalog, SkillError
from dark_factory.domain.models import Agent, slugify
from dark_factory.i18n import t
from dark_factory.store.factory_store import FactoryStore

KINDS = ("role", "skill", "mcp")


@dataclass(frozen=True, slots=True)
class Imported:
    kind: str
    name: str
    variables: tuple[str, ...] = ()
    """MCP only: environment variables to define before the agents use it (secrets were not copied)."""


class CatalogService:
    def __init__(self, store: FactoryStore) -> None:
        self.store = store

    @property
    def roles(self) -> Catalog:
        return Catalog(self.store.load_factory())

    @property
    def skills(self) -> SkillCatalog:
        return SkillCatalog(self.store.load_factory())

    # ---------- roles ----------
    def new_role(self, name: str, description: str = "", body: str = "", template: str | None = None) -> Role:
        role = self.roles.new_role(name, description, body, template)
        self.store.commit(f"role: new {role.name}" + (f" (from template {template})" if template else ""))
        return role

    def agent_template(self) -> AgentTemplate | None:
        return self.roles.agent_template()

    def set_agent_template(self, text: str) -> AgentTemplate:
        template = AgentTemplate(text)
        if not template.sections:
            raise ValueError(t("the agent template needs at least one level-2 section (## ...)"))
        path = self.store.load_factory().root / TEMPLATE_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        self.store.commit("template: agent template set")
        return template

    def clear_agent_template(self) -> None:
        path = self.store.load_factory().root / TEMPLATE_FILE
        if not path.is_file():
            raise ValueError(t("this factory has no agent template"))
        path.unlink()
        self.store.commit("template: agent template cleared")

    def import_role(self, file: Path) -> Role:
        role = self.roles.import_(file)
        self.store.commit(f"role: import {role.name}")
        return role

    def upload_role(self, text: str, filename: str) -> Role:
        role = self.roles.import_text(text, Path(filename).stem)
        self.store.commit(f"role: upload {role.name}")
        return role

    def delete_role(self, name: str, replace_with: str | None = None) -> None:
        """An agent always has a role: the agents using this one take `replace_with` first."""
        catalog = self.roles
        role = catalog.resolver(name)
        if replace_with:
            other = catalog.resolver(replace_with)
            if other.name == role.name:
                raise ValueError(t("pick a different role for its agents"))
            for agent in catalog.used_by(role, self.store.list_agents()):
                self.store.save_agent(replace(agent, role=other.name))
        catalog.delete(role, self.store.list_agents())
        self.store.commit(f"role: delete {name}" + (f" (its agents now use {replace_with})" if replace_with else ""))

    # ---------- skills ----------
    def save_skill(self, name: str, description: str, body: str, new: bool = False) -> Skill:
        skill = self.skills.save(name, description, body, new)
        self.store.commit(f"skill: {'new' if new else 'edit'} {skill.name}")
        return skill

    def add_skill_from_library(self, name: str) -> Skill:
        skill = self.skills.add_from_library(name)
        self.store.commit(f"skill: add {skill.name} from the library")
        return skill

    def upload_skill(self, text: str, filename: str) -> Skill:
        """An uploaded skill file: a SKILL.md (named by its front matter) or any .md (named by the file)."""
        post = frontmatter.loads(text)
        fallback = Path(filename).parent.name if Path(filename).name == "SKILL.md" else Path(filename).stem
        name = slugify(str(post.metadata.get("name") or fallback))
        return self.save_skill(name, str(post.metadata.get("description") or ""), post.content, new=True)

    def import_skill(self, bundle: Bundle, agents: tuple[str, ...] = (), name: str | None = None) -> Skill:
        """A whole skill folder, given to `agents` (uuids) on the way in."""
        chosen = [self.store.get_agent(a) for a in agents]
        skill = self.skills.install(slugify(name or bundle.name), bundle)
        for agent in chosen:
            self.store.save_agent(replace(agent, skills=tuple(dict.fromkeys((*agent.skills, skill.name)))))
        self.store.commit(f"skill: import {skill.name} ({bundle.version[:12]})")
        return skill

    def delete_skill(self, name: str, detach: bool = False) -> None:
        """`detach`: the agents that have it lose it first. A name listed only in FACTORY.md leaves that list."""
        skill = self.skills.get(name)
        if detach:
            self._take_from_agents(lambda a: replace(a, skills=tuple(s for s in a.skills if s != name)))
        if skill.path is None:
            users = [a.name for a in self.store.list_agents() if name in a.skills]
            if users:
                raise SkillError(
                    t("{name} is used by {users}: take it out of them first", name=name, users=", ".join(users))
                )
            factory = self.store.load_factory()
            kept = tuple(s for s in factory.available_skills if s != name)
            self.store.save_factory(replace(factory, available_skills=kept))
        else:
            self.skills.delete(name, self.store.list_agents())
        self.store.commit(f"skill: delete {name}")

    def _take_from_agents(self, change: Callable[[Agent], Agent]) -> None:
        for agent in self.store.list_agents():
            changed = change(agent)
            if changed != agent:
                self.store.save_agent(changed)

    # ---------- MCP servers ----------
    def mcps(self) -> dict[str, dict[str, Any]]:
        return dict(self.store.load_factory().available_mcps)

    def save_mcp(self, name: str, server: dict[str, Any], new: bool = False) -> dict[str, Any]:
        factory = self.store.load_factory()
        name = name.strip()
        if new and name in factory.available_mcps:
            raise McpError(t("there is already an MCP server named {name}", name=name))
        normalized = normalize(name, server)
        self.store.save_factory(replace(factory, available_mcps={**factory.available_mcps, name: normalized}))
        self.store.commit(f"mcp: {'new' if new else 'edit'} {name}")
        return normalized

    def delete_mcp(self, name: str, detach: bool = False) -> None:
        """`detach`: the agents that have it lose it first."""
        if detach and name in self.mcps():
            self._take_from_agents(lambda a: replace(a, mcps=tuple(m for m in a.mcps if m != name)))
        factory = self.store.load_factory()
        users = [a.name for a in self.store.list_agents() if name in a.mcps]
        if users:
            raise McpError(t("{name} is used by {users}: take it out of them first", name=name, users=", ".join(users)))
        if name not in factory.available_mcps:
            raise McpError(t("MCP server {name} does not exist", name=name))
        servers = {k: v for k, v in factory.available_mcps.items() if k != name}
        self.store.save_factory(replace(factory, available_mcps=servers))
        self.store.commit(f"mcp: delete {name}")

    # ---------- what already exists on this machine ----------
    def ecosystem(self) -> Ecosystem:
        return Ecosystem(self.store.load_factory().target_repo)

    def found(self, kind: str) -> list[Found]:
        e = self.ecosystem()
        return {"role": e.roles, "skill": e.skills, "mcp": e.mcps}[kind]()

    def import_found(self, kind: str, name: str, source: str | None = None) -> Imported:
        """Copies an item found on this machine into the factory. `source` picks one when several share the name."""
        if kind not in KINDS:
            raise ValueError(t("kind must be one of {kinds}", kinds=", ".join(KINDS)))
        matches = [f for f in self.found(kind) if f.name == name and (source is None or f.source == source)]
        if not matches:
            raise ValueError(t("no {kind} named {name} was found on this machine", kind=kind, name=name))
        item = matches[0]
        if kind == "role":
            return Imported(kind, self.import_role(Path(item.source)).name)
        if kind == "skill":
            return Imported(kind, self.import_skill(fetch(item.source), name=name).name)
        server, variables = importable_mcp(item)
        self.save_mcp(name, server, new=True)
        return Imported(kind, name, tuple(variables))
