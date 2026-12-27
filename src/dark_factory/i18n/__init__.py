"""The product's own text in the owner's language: English is the base, and each other language is a catalog
that maps the English text to its translation (`i18n/<language>/*.json`, one file per area, all merged).

`t` translates now, in the language of the current context: the machine's (terminal) or the one the panel sent
with the request (API). `mark` only marks a text translated later, where it is shown (the Chat notices). What the
agents read (MCP tools, prompts, roles) stays in English: they follow the factory's language through the prompts."""

from __future__ import annotations

import json
import os
from contextvars import ContextVar
from functools import cache
from pathlib import Path

BASE = "en"
FOLDER = Path(__file__).parent
ENV = "DARK_FACTORY_LANG"

language: ContextVar[str | None] = ContextVar("language", default=None)
"""The language of this context; None means the machine's (see `machine_language`)."""


def available() -> list[str]:
    return [BASE, *sorted(p.name for p in FOLDER.iterdir() if p.is_dir() and not p.name.startswith("_"))]


def normalize(code: str | None) -> str | None:
    """`pt`, `pt_BR`, `pt-br` → `pt-BR`; a language without a catalog → English; nothing → None."""
    if not code or not code.strip():
        return None
    head = code.strip().replace("_", "-").split(".")[0].split("-")[0].lower()
    for name in available():
        if name.split("-")[0].lower() == head:
            return name
    return BASE


def system_language() -> str | None:
    raw = os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or ""
    return None if raw.split(".")[0] in ("", "C", "POSIX") else normalize(raw)


@cache
def machine_language() -> str:
    """DARK_FACTORY_LANG, then `dark-factory language` (the registry), then the system locale, then English.
    Read once per process: call `machine_language.cache_clear()` after a change."""
    from dark_factory.store import registry

    return normalize(os.environ.get(ENV)) or normalize(registry.load().language) or system_language() or BASE


def current() -> str:
    return language.get() or machine_language()


@cache
def catalog(code: str) -> dict[str, str]:
    folder = FOLDER / code
    merged: dict[str, str] = {}
    if code != BASE and folder.is_dir():
        for file in sorted(folder.glob("*.json")):
            merged.update(json.loads(file.read_text(encoding="utf-8")))
    return merged


def t(text: str, **values: object) -> str:
    """`text` (English, with `{name}` placeholders) in the current language, filled with `values`."""
    translated = catalog(current()).get(text, text)
    return translated.format(**values) if values else translated


def mark(text: str) -> str:
    """Marks an English text translated where it is shown (stored with its values); returns it unchanged."""
    return text
