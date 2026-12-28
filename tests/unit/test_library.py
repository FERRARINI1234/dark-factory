"""The ready-made subagents and skills that ship with Dark Factory: each file is named after the role or skill it
defines, and carries the two front matter keys the catalogs read."""

from __future__ import annotations

from pathlib import Path

import frontmatter
import pytest

from dark_factory.catalog.roles import LIBRARY_ROLES_FOLDER
from dark_factory.catalog.skills import LIBRARY_FOLDER

FOLDERS = [pytest.param(LIBRARY_ROLES_FOLDER, id="roles"), pytest.param(LIBRARY_FOLDER, id="skills")]


@pytest.mark.parametrize("folder", FOLDERS)
def test_every_library_file_is_named_after_its_entry(folder: Path) -> None:
    files = sorted(folder.glob("*.md"))
    assert files
    for file in files:
        post = frontmatter.loads(file.read_text(encoding="utf-8"))
        assert set(post.metadata) == {"name", "description"}, file.name
        assert post.metadata["name"] == file.stem, file.name
        assert 0 < len(str(post.metadata["description"])) <= 240, file.name
        assert post.content.strip(), file.name
