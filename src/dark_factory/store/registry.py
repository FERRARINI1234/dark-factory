from __future__ import annotations

import os
from dataclasses import dataclass, replace
from pathlib import Path

from dark_factory.store.frontmatter_io import read_md, write_md


def home() -> Path:
    return Path(os.environ.get("DARK_FACTORY_HOME", Path.home() / ".dark_factory"))


@dataclass(frozen=True, slots=True)
class Registry:
    ui_port: int = 7800
    mcp_port: int = 7801
    factories: tuple[Path, ...] = ()
    language: str | None = None
    """Language of the product's own text on this machine (`dark-factory language`); None: the system's."""


def load() -> Registry:
    file = home() / "FACTORIES.md"
    if not file.exists():
        return Registry()
    meta, _ = read_md(file)
    return Registry(
        ui_port=int(meta.get("ui_port", 7800)),
        mcp_port=int(meta.get("mcp_port", 7801)),
        factories=tuple(Path(p).expanduser() for p in meta.get("factories") or ()),
        language=meta.get("language") or None,
    )


def save(record: Registry) -> None:
    meta = {
        "ui_port": record.ui_port,
        "mcp_port": record.mcp_port,
        "factories": [str(p) for p in record.factories],
        **({"language": record.language} if record.language else {}),
    }
    write_md(home() / "FACTORIES.md", meta, "# Factories registered in Dark Factory\n")


def register_factory(root: Path) -> Registry:
    current = load()
    root = root.resolve()
    if root in current.factories:
        return current
    updated = replace(current, factories=(*current.factories, root))
    save(updated)
    return updated
