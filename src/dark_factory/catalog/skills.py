"""The factory's skills: one `skills/<name>.md` each (front matter `name` and `description`, body = the skill).
The body of every skill an agent has goes into its context. Names listed only in the legacy `available_skills`
of FACTORY.md show up as skills without a file, so old factories keep working without a migration."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import frontmatter

from dark_factory.domain.models import Agent, Factory
from dark_factory.i18n import t
from dark_factory.store.frontmatter_io import write_md

NAME = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
LIBRARY_FOLDER = Path(__file__).parent / "library" / "skills"
"""Ready-made skills that ship with Dark Factory. They are not part of a factory until added (`add_from_library`)."""


class SkillError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Skill:
    name: str
    description: str
    body: str
    path: Path | None
    """None: a legacy name from `available_skills` with no file yet."""


def check_name(name: str) -> str:
    name = name.strip()
    if not NAME.match(name):
        raise SkillError(t("invalid name {name!r}: use lowercase letters, digits, '-', '_' or '.'", name=name))
    return name


def _read_folder(folder: Path) -> list[Skill]:
    if not folder.is_dir():
        return []
    return [skill for file in sorted(folder.glob("*.md")) if (skill := read_skill(file))]


def read_skill(file: Path) -> Skill | None:
    try:
        post = frontmatter.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    name = str(post.metadata.get("name") or file.stem)
    return Skill(name, str(post.metadata.get("description") or "").strip(), post.content.strip(), file)


class SkillCatalog:
    def __init__(self, factory: Factory) -> None:
        self.factory = factory

    @property
    def folder(self) -> Path:
        return self.factory.root / "skills"

    def list_all(self) -> list[Skill]:
        found: dict[str, Skill] = {}
        if self.folder.is_dir():
            for file in sorted(self.folder.glob("*.md")):
                skill = read_skill(file)
                if skill:
                    found.setdefault(skill.name, skill)
        for name in self.factory.available_skills:
            found.setdefault(name, Skill(name, "", "", None))
        return sorted(found.values(), key=lambda s: s.name)

    def names(self) -> list[str]:
        return [s.name for s in self.list_all()]

    def library(self) -> list[Skill]:
        """The ready-made skills that come with the installation, whether or not this factory has them yet."""
        return [s for s in _read_folder(LIBRARY_FOLDER) if s.body]

    def add_from_library(self, name: str) -> Skill:
        ready = next((s for s in self.library() if s.name == name), None)
        if ready is None:
            raise SkillError(t("{name} is not in the library of Dark Factory", name=name))
        if name in self.names():
            raise SkillError(t("there is already a skill named {name}", name=name))
        return self.save(name, ready.description, ready.body, new=True)

    def get(self, name: str) -> Skill:
        for skill in self.list_all():
            if skill.name == name:
                return skill
        raise SkillError(t("skill {name!r} does not exist", name=name))

    def texts(self, names: Iterable[str]) -> dict[str, str]:
        """The body of each named skill that has one (for the agent's context)."""
        bodies = {s.name: s.body for s in self.list_all() if s.body}
        return {n: bodies[n] for n in names if n in bodies}

    def save(self, name: str, description: str, body: str, new: bool = False) -> Skill:
        name = check_name(name)
        if new and name in self.names():
            raise SkillError(t("there is already a skill named {name}", name=name))
        if not body.strip():
            raise SkillError(t("the skill needs a body: the instructions the agent follows"))
        write_md(self.folder / f"{name}.md", {"name": name, "description": description.strip()}, body.strip() + "\n")
        return self.get(name)

    def delete(self, name: str, agents: Iterable[Agent]) -> None:
        users = [a.name for a in agents if name in a.skills]
        if users:
            raise SkillError(
                t("{name} is used by {users}: take it out of them first", name=name, users=", ".join(users))
            )
        skill = self.get(name)
        if skill.path is None:
            raise SkillError(t("{name} is listed in available_skills of FACTORY.md: remove it there", name=name))
        skill.path.unlink()
