"""The agent template of a factory: the structure every subagent created in it must follow.

The owner keeps it at templates/agent.md. Its level-2 headings are the sections a subagent must have; a heading
marked "(optional)" or "(opcional)" may be left out. Roles created or changed in the factory are checked against it;
the packaged roles and library entries are copied as they are."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import frontmatter

from dark_factory.i18n import t

TEMPLATE_FILE = Path("templates") / "agent.md"
_FENCE = re.compile(r"^\s*(```|~~~)")
_OPTIONAL = re.compile(r"\((optional|opcional)\)", re.IGNORECASE)


def _level_two_titles(text: str) -> list[str]:
    titles: list[str] = []
    fenced = False
    for line in text.splitlines():
        if _FENCE.match(line):
            fenced = not fenced
            continue
        if not fenced and line.startswith("## "):
            titles.append(line[3:].strip())
    return titles


def _key(title: str) -> str:
    return " ".join(title.split()).casefold()


@dataclass(frozen=True, slots=True)
class AgentTemplate:
    text: str

    @property
    def body(self) -> str:
        return frontmatter.loads(self.text).content

    @property
    def sections(self) -> tuple[str, ...]:
        """The level-2 headings a subagent must have, in the template's order."""
        return tuple(title for title in _level_two_titles(self.body) if not _OPTIONAL.search(title))

    def missing(self, body: str) -> list[str]:
        present = {_key(title) for title in _level_two_titles(body)}
        return [section for section in self.sections if _key(section) not in present]

    @classmethod
    def load(cls, factory_root: Path) -> AgentTemplate | None:
        path = factory_root / TEMPLATE_FILE
        if not path.is_file():
            return None
        return cls(path.read_text(encoding="utf-8"))


class NotFollowingTemplate(ValueError):
    """A subagent that lacks sections the factory's agent template requires."""


def refuse_if_not_following(template: AgentTemplate | None, body: str) -> None:
    if template is None:
        return
    missing = template.missing(body)
    if missing:
        raise NotFollowingTemplate(
            t(
                "the subagent does not follow the factory's agent template; add these sections: {sections}",
                sections=", ".join(missing),
            )
        )
