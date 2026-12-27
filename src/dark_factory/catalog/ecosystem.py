"""What already exists on this machine in the provider CLIs (Claude Code, Cursor, OpenCode, Antigravity/Gemini), at
user level and in the target repository when it is a local folder: subagents (roles), skills and MCP servers. Only
read here; importing copies an item into the factory, which then owns it."""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import frontmatter

from dark_factory.catalog.mcps import normalize, scrub

ROLE_FOLDERS = (
    ("claude", "~/.claude/agents"),
    ("claude", "{repo}/.claude/agents"),
    ("cursor", "~/.cursor/agents"),
    ("cursor", "{repo}/.cursor/agents"),
    ("opencode", "~/.config/opencode/agent"),
    ("opencode", "~/.config/opencode/agents"),
    ("opencode", "{repo}/.opencode/agent"),
    ("opencode", "{repo}/.opencode/agents"),
    ("antigravity", "~/.gemini/agents"),
    ("antigravity", "{repo}/.gemini/agents"),
)
SKILL_FOLDERS = (
    ("claude", "~/.claude/skills"),
    ("claude", "{repo}/.claude/skills"),
    ("cursor", "~/.cursor/skills"),
    ("cursor", "{repo}/.cursor/skills"),
    ("opencode", "~/.config/opencode/skills"),
    ("antigravity", "~/.gemini/skills"),
    ("antigravity", "{repo}/.gemini/skills"),
)
# Dark Factory's own servers (the admin MCP carries its token in the url): never offered for import.
OWN_SERVERS = ("dark-factory", "dark_factory")
MCP_FILES = (
    ("claude", "~/.claude.json", "mcpServers"),
    ("claude", "{repo}/.mcp.json", "mcpServers"),
    ("cursor", "~/.cursor/mcp.json", "mcpServers"),
    ("cursor", "{repo}/.cursor/mcp.json", "mcpServers"),
    ("antigravity", "~/.gemini/settings.json", "mcpServers"),
    ("antigravity", "{repo}/.gemini/settings.json", "mcpServers"),
    ("opencode", "~/.config/opencode/opencode.json", "mcp"),
    ("opencode", "{repo}/opencode.json", "mcp"),
)


@dataclass(frozen=True, slots=True)
class Found:
    kind: str
    """role, skill or mcp."""
    name: str
    description: str
    provider: str
    source: str
    """Where it was found (file path)."""
    content: dict[str, Any] = field(default_factory=dict)
    """mcp: the server as written by the CLI. role and skill: {"text": the file}."""


class Ecosystem:
    def __init__(self, repo: str | None = None, home: Path | None = None) -> None:
        self.home = home or Path.home()
        folder = Path(repo).expanduser() if repo else None
        self.repo = folder if folder and folder.is_dir() else None

    def _paths(self, pattern: str) -> Path | None:
        if pattern.startswith("{repo}"):
            return self.repo / pattern.removeprefix("{repo}/") if self.repo else None
        return self.home / pattern.removeprefix("~/")

    def roles(self) -> list[Found]:
        return list(self._roles())

    def _roles(self) -> Iterator[Found]:
        for provider, pattern in ROLE_FOLDERS:
            folder = self._paths(pattern)
            if not folder or not folder.is_dir():
                continue
            for file in sorted(folder.rglob("*.md")):
                text, meta = _read(file)
                if text is None:
                    continue
                name = str(meta.get("name") or file.stem)
                yield Found("role", name, _short(meta.get("description")), provider, str(file), {"text": text})

    def skills(self) -> list[Found]:
        return list(self._skills())

    def _skills(self) -> Iterator[Found]:
        for provider, pattern in SKILL_FOLDERS:
            folder = self._paths(pattern)
            if not folder or not folder.is_dir():
                continue
            for file in sorted(folder.glob("*/SKILL.md")):
                text, meta = _read(file)
                if text is None:
                    continue
                name = str(meta.get("name") or file.parent.name)
                yield Found("skill", name, _short(meta.get("description")), provider, str(file), {"text": text})

    def mcps(self) -> list[Found]:
        return list(self._mcps())

    def _mcps(self) -> Iterator[Found]:
        for provider, pattern, key in MCP_FILES:
            file = self._paths(pattern)
            if not file or not file.is_file():
                continue
            try:
                data = json.loads(file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            servers = dict(data.get(key) or {}) if isinstance(data, dict) else {}
            if provider == "claude" and file.name == ".claude.json" and self.repo:
                project = (data.get("projects") or {}).get(str(self.repo.resolve())) or {}
                servers.update(project.get("mcpServers") or {})
            for name, raw in sorted(servers.items()):
                if isinstance(raw, dict) and not name.startswith(OWN_SERVERS):
                    yield Found("mcp", name, _mcp_summary(raw), provider, str(file), dict(raw))

    def all(self) -> dict[str, list[Found]]:
        return {"roles": self.roles(), "skills": self.skills(), "mcps": self.mcps()}


def importable_mcp(found: Found) -> tuple[dict[str, Any], list[str]]:
    """The found server in the factory format, with secrets turned into `${VAR}`; and the variables to define."""
    raw = dict(found.content)
    if "httpUrl" in raw and "url" not in raw:
        raw["url"] = raw.pop("httpUrl")
    if raw.get("serverUrl") and "url" not in raw:
        raw["url"] = raw.pop("serverUrl")
    if raw.get("type") == "remote" or (raw.get("url") and "type" not in raw):
        raw["type"] = "http"
    cleaned, variables = scrub(found.name, raw)
    return normalize(found.name, cleaned), variables


def skill_parts(found: Found) -> tuple[str, str]:
    """Description and body of a found skill (the SKILL.md without its front matter)."""
    post = frontmatter.loads(str(found.content.get("text") or ""))
    return str(post.metadata.get("description") or "").strip(), post.content.strip()


def _read(file: Path) -> tuple[str | None, dict[str, Any]]:
    try:
        text = file.read_text(encoding="utf-8")
        return text, dict(frontmatter.loads(text).metadata)
    except (OSError, ValueError, UnicodeDecodeError):
        return None, {}


def _short(text: object) -> str:
    line = str(text or "").strip().splitlines()[0] if str(text or "").strip() else ""
    return line if len(line) <= 200 else line[:197] + "..."


def _mcp_summary(raw: dict[str, Any]) -> str:
    """Where the server is, without the query string (it may carry a key)."""
    url = raw.get("url") or raw.get("httpUrl") or raw.get("serverUrl")
    if url:
        return urlunsplit(urlsplit(str(url))._replace(query="", fragment=""))
    command = raw.get("command") or ""
    return " ".join(map(str, command)) if isinstance(command, list) else str(command)
