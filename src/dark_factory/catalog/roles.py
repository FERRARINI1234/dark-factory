from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from pathlib import Path

import frontmatter

from dark_factory.catalog.agent_template import AgentTemplate, refuse_if_not_following
from dark_factory.domain.models import Agent, Factory, slugify
from dark_factory.i18n import t
from dark_factory.store.frontmatter_io import write_md

BUILTIN_FOLDER = Path(__file__).parent / "builtin"
"""Roles that ship with the factory (e.g. librarian). A role with the same name in the factory or a catalog wins."""
TEAM_ROLES_FOLDER = Path(__file__).parent.parent / "admin" / "roles"
"""The roles a new factory copies (supervisor, code-reviewer, qa, reviewer...): also built in, so a factory created
before one of them existed can still hire it."""


LIBRARY_ROLES_FOLDER = Path(__file__).parent / "library" / "roles"
"""Ready-made subagents that ship with Dark Factory: offered as templates until a factory adds one."""

TEMPLATE = "template (Dark Factory)"


class RoleNotFound(LookupError):
    pass


@dataclass(frozen=True, slots=True)
class Role:
    name: str
    path: Path
    source: str
    description: str
    body: str

    @property
    def text(self) -> str:
        return self.path.read_text(encoding="utf-8")


def _read_role(file: Path, source: str) -> Role | None:
    try:
        post = frontmatter.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    name = post.metadata.get("name")
    if not name:
        return None
    description = str(post.metadata.get("description") or "").strip()
    return Role(str(name), file, source, description, post.content)


class Catalog:
    """Roles from the FACTORY.md catalog folders, the factory's roles/ folder or a standalone .md file."""

    def __init__(self, factory: Factory) -> None:
        self.factory = factory

    @property
    def factory_folder(self) -> Path:
        return self.factory.root / "roles"

    def agent_template(self) -> AgentTemplate | None:
        return AgentTemplate.load(self.factory.root)

    def _sources(self) -> Iterable[tuple[Path, str]]:
        """The roles the factory offers: its own (roles/) and those of the catalogs named in FACTORY.md."""
        yield self.factory_folder, "factory (roles/)"
        for cat in self.factory.role_catalogs:
            yield Path(cat.path).expanduser(), f"{cat.provider.value} catalog ({cat.path})"

    def list_all(self) -> list[Role]:
        """The factory's roles. The built-in ones are templates (`templates`), not listed here."""
        return _collect(self._sources())

    def templates(self) -> list[Role]:
        """Ready-made roles that ship with Dark Factory, offered as a starting point for a new role."""
        return _collect(((BUILTIN_FOLDER, TEMPLATE), (TEAM_ROLES_FOLDER, TEMPLATE), (LIBRARY_ROLES_FOLDER, TEMPLATE)))

    def resolver(self, reference: str) -> Role:
        """Accepts the name of a factory role or the path of a .md file. Agents of older factories that use a
        built-in role by name (supervisor, librarian...) still resolve to the template."""
        path = Path(reference).expanduser()
        if reference.endswith(".md") and path.is_file():
            role = _read_role(path, f"file ({path})")
            if role:
                return role
            return Role(path.stem, path, f"file ({path})", "", path.read_text(encoding="utf-8"))
        for role in (*self.list_all(), *self.templates()):
            if role.name == reference:
                return role
        raise RoleNotFound(reference)

    def new_role(self, name: str, description: str = "", body: str = "", template: str | None = None) -> Role:
        """Creates roles/<name>.md, blank or from a template (its body and description, renamed)."""
        name = slugify(name)
        if not name:
            raise ValueError(t("the role needs a name"))
        if any(r.name == name for r in self.list_all()):
            raise ValueError(t("there is already a role named {name}", name=name))
        meta: dict[str, object] = {}
        template_of_agent = self.agent_template()
        if template:
            base = next((r for r in self.templates() if r.name == template), None)
            if base is None:
                raise RoleNotFound(template)
            post = frontmatter.loads(base.text)
            meta, body = dict(post.metadata), body or post.content
            description = description or str(meta.get("description") or "")
        elif not body.strip() and template_of_agent is not None:
            body = template_of_agent.body
        if not body.strip():
            raise ValueError(t("the role needs a body: who the agent is and how it works"))
        if not template:
            refuse_if_not_following(template_of_agent, body)
        meta.update({"name": name, "description": description.strip()})
        destination = self.factory_folder / f"{name}.md"
        write_md(destination, meta, body.strip() + "\n")
        return self.resolver(str(destination))

    def delete(self, role: Role, agents: Iterable[Agent]) -> None:
        users = [a.name for a in self.used_by(role, agents)]
        if users:
            raise ValueError(
                t("{name} is used by {users}: give them another role first", name=role.name, users=", ".join(users))
            )
        if role.path.parent != self.factory_folder:
            raise ValueError(t("{name} is not a role of this factory ({source})", name=role.name, source=role.source))
        role.path.unlink()

    @staticmethod
    def used_by(role: Role, agents: Iterable[Agent]) -> list[Agent]:
        return [p for p in agents if p.role in (role.name, str(role.path))]

    def save_text(self, role: Role, text: str) -> Role:
        """Saves the role's text. A template being edited is first copied into the factory (roles/), so the
        installed package is never written."""
        post = frontmatter.loads(text)
        if role.source == TEMPLATE or role.path.parent == self.factory_folder:
            refuse_if_not_following(self.agent_template(), post.content)
        if role.source == TEMPLATE:
            role = replace(role, path=self.factory_folder / role.path.name)
            role.path.parent.mkdir(parents=True, exist_ok=True)
        role.path.write_text(text, encoding="utf-8")
        return self.resolver(str(role.path)) if role.path.suffix == ".md" else role

    def duplicate(self, role: Role, suffix: str) -> Role:
        new_name = f"{role.name}-{slugify(suffix)}"
        post = frontmatter.loads(role.text)
        refuse_if_not_following(self.agent_template(), post.content)
        meta = dict(post.metadata)
        meta["name"] = new_name
        destination = self.factory_folder / f"{new_name}.md"
        write_md(destination, meta, post.content)
        return self.resolver(str(destination))

    def import_(self, file: Path) -> Role:
        """Copies a role file (e.g. a Claude Code subagent) into the factory. Its name must be new here."""
        return self.import_text(file.read_text(encoding="utf-8"), file.stem)

    def import_text(self, text: str, fallback_name: str) -> Role:
        """Saves an uploaded role (.md text) as roles/<name>.md. The name comes from the front matter."""
        post = frontmatter.loads(text)
        name = slugify(str(post.metadata.get("name") or fallback_name))
        if not name:
            raise ValueError(t("the role needs a name (front matter `name`)"))
        if any(r.name == name for r in self.list_all()):
            raise ValueError(t("there is already a role named {name}", name=name))
        if not post.content.strip():
            raise ValueError(t("the role file has no body"))
        refuse_if_not_following(self.agent_template(), post.content)
        meta = {**post.metadata, "name": name}
        destination = self.factory_folder / f"{name}.md"
        write_md(destination, meta, post.content.strip() + "\n")
        return self.resolver(str(destination))


def _collect(sources: Iterable[tuple[Path, str]]) -> list[Role]:
    seen: dict[str, Role] = {}
    for folder, source in sources:
        if not folder.is_dir():
            continue
        for file in sorted(folder.rglob("*.md")):
            role = _read_role(file, source)
            if role and role.name not in seen:
                seen[role.name] = role
    return sorted(seen.values(), key=lambda a: a.name)
