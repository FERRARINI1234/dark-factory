"""The factory's skills: `skills/<name>.md` (front matter `name` and `description`, body = the skill), or a folder
`skills/<name>/` with `SKILL.md` and the references and scripts it uses. An agent's context carries only the name and
description of each of its skills; it reads the rest with the `skill_read` tool. A skill without a description goes
into the context whole, since nothing tells the agent when to open it. Names listed only in the
legacy `available_skills`
of FACTORY.md show up as skills without a file, so old factories keep working without a migration."""

from __future__ import annotations

import json
import re
import shutil
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import frontmatter

from dark_factory.catalog.skill_source import SKILL_FILE, SOURCE_FILE, Bundle, wanted
from dark_factory.domain.models import Agent, Factory
from dark_factory.i18n import t
from dark_factory.store.frontmatter_io import write_md

NAME = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
READ_LIMIT = 100_000
"""Most characters one `skill_read` returns."""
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
    """None: a legacy name from `available_skills` with no file yet. A folder skill points at its SKILL.md."""

    @property
    def folder(self) -> Path | None:
        return self.path.parent if self.path and self.path.name == SKILL_FILE else None

    def files(self) -> list[str]:
        """The other files of a folder skill, relative to it."""
        root = self.folder
        if root is None:
            return []
        found = (f.relative_to(root).as_posix() for f in root.rglob("*") if f.is_file() and not f.is_symlink())
        return sorted(f for f in found if f != SKILL_FILE and wanted(f))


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
    if file.name == SKILL_FILE:
        name = file.parent.name  # a folder skill is named by its folder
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
            for file in [*sorted(self.folder.glob(f"*/{SKILL_FILE}")), *sorted(self.folder.glob("*.md"))]:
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
        """The body of each named skill that goes whole into the context (it has no description)."""
        bodies = {s.name: s.body for s in self.list_all() if s.body and not s.description}
        return {n: bodies[n] for n in names if n in bodies}

    def index(self, names: Iterable[str]) -> dict[str, str]:
        """The description of each named skill the agent opens on demand."""
        found = {s.name: s.description for s in self.list_all() if s.body and s.description}
        return {n: found[n] for n in names if n in found}

    def read(self, name: str, file: str = SKILL_FILE) -> str:
        skill = self.get(name)
        others = skill.files()
        if file in ("", SKILL_FILE):
            if not others:
                return skill.body
            listing = "\n".join(f"- {f}" for f in others)
            return f"{skill.body}\n\n## Other files of this skill (skill_read with `file`)\n{listing}"
        if skill.folder is None or file not in others:
            raise SkillError(t("the skill {name} has no file {file}", name=name, file=file))
        try:
            text = (skill.folder / PurePosixPath(file)).read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise SkillError(t("{file} is not a text file", file=file)) from exc
        return text if len(text) <= READ_LIMIT else text[:READ_LIMIT] + "\n\n(cut: the file is longer)"

    def install(self, name: str, bundle: Bundle) -> Skill:
        """Writes a fetched skill folder into the factory, remembering where it came from."""
        name = check_name(name)
        if name in self.names():
            raise SkillError(t("there is already a skill named {name}", name=name))
        root = self.folder / name
        for relative, content in bundle.files.items():
            if wanted(relative):
                target = root / PurePosixPath(relative)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
        origin = {"source": bundle.source, "version": bundle.version}
        (root / SOURCE_FILE).write_text(json.dumps(origin, indent=2) + "\n", encoding="utf-8")
        return self.get(name)

    def save(self, name: str, description: str, body: str, new: bool = False) -> Skill:
        name = check_name(name)
        if new and name in self.names():
            raise SkillError(t("there is already a skill named {name}", name=name))
        if not body.strip():
            raise SkillError(t("the skill needs a body: the instructions the agent follows"))
        existing = next((s for s in self.list_all() if s.name == name), None)
        metadata: dict[str, object] = {"name": name, "description": description.strip()}
        target = self.folder / f"{name}.md"
        if existing and existing.folder and existing.path:
            target = existing.path  # keeps the other files and whatever else its front matter says
            metadata = {**frontmatter.loads(target.read_text(encoding="utf-8")).metadata, **metadata}
        write_md(target, metadata, body.strip() + "\n")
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
        if skill.folder:
            shutil.rmtree(skill.folder)
        else:
            skill.path.unlink()
