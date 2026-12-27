"""Writes to the factory's roles, skills and MCP servers, and imports from the CLIs on this machine. The panel,
the CLI and the admin MCP all go through here, so the rules (unique names, no secret in a file, nothing in use is
deleted) are the same everywhere."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import frontmatter

from dark_factory.catalog.ecosystem import Ecosystem, Found, importable_mcp, skill_parts
from dark_factory.catalog.mcps import McpError, normalize
from dark_factory.catalog.roles import Catalog, Role
from dark_factory.catalog.skills import Skill, SkillCatalog
from dark_factory.domain.models import slugify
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

    def import_role(self, file: Path) -> Role:
        role = self.roles.import_(file)
        self.store.commit(f"role: import {role.name}")
        return role

    def upload_role(self, text: str, filename: str) -> Role:
        role = self.roles.import_text(text, Path(filename).stem)
        self.store.commit(f"role: upload {role.name}")
        return role

    def delete_role(self, name: str) -> None:
        catalog = self.roles
        catalog.delete(catalog.resolver(name), self.store.list_agents())
        self.store.commit(f"role: delete {name}")

    # ---------- skills ----------
    def save_skill(self, name: str, description: str, body: str, new: bool = False) -> Skill:
        skill = self.skills.save(name, description, body, new)
        self.store.commit(f"skill: {'new' if new else 'edit'} {skill.name}")
        return skill

    def upload_skill(self, text: str, filename: str) -> Skill:
        """An uploaded skill file: a SKILL.md (named by its front matter) or any .md (named by the file)."""
        post = frontmatter.loads(text)
        fallback = Path(filename).parent.name if Path(filename).name == "SKILL.md" else Path(filename).stem
        name = slugify(str(post.metadata.get("name") or fallback))
        return self.save_skill(name, str(post.metadata.get("description") or ""), post.content, new=True)

    def delete_skill(self, name: str) -> None:
        self.skills.delete(name, self.store.list_agents())
        self.store.commit(f"skill: delete {name}")

    # ---------- MCP servers ----------
    def mcps(self) -> dict[str, dict[str, Any]]:
        return dict(self.store.load_factory().available_mcps)

    def save_mcp(self, name: str, server: dict[str, Any], new: bool = False) -> dict[str, Any]:
        factory = self.store.load_factory()
        name = name.strip()
        if new and name in factory.available_mcps:
            raise McpError(f"there is already an MCP server named {name}")
        normalized = normalize(name, server)
        self.store.save_factory(replace(factory, available_mcps={**factory.available_mcps, name: normalized}))
        self.store.commit(f"mcp: {'new' if new else 'edit'} {name}")
        return normalized

    def delete_mcp(self, name: str) -> None:
        factory = self.store.load_factory()
        users = [a.name for a in self.store.list_agents() if name in a.mcps]
        if users:
            raise McpError(f"{name} is used by {', '.join(users)}: take it out of them first")
        if name not in factory.available_mcps:
            raise McpError(f"MCP server {name} does not exist")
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
            raise ValueError(f"kind must be one of {', '.join(KINDS)}")
        matches = [f for f in self.found(kind) if f.name == name and (source is None or f.source == source)]
        if not matches:
            raise ValueError(f"no {kind} named {name} was found on this machine")
        item = matches[0]
        if kind == "role":
            return Imported(kind, self.import_role(Path(item.source)).name)
        if kind == "skill":
            description, body = skill_parts(item)
            return Imported(kind, self.save_skill(slugify(name), description, body, new=True).name)
        server, variables = importable_mcp(item)
        self.save_mcp(name, server, new=True)
        return Imported(kind, name, tuple(variables))
