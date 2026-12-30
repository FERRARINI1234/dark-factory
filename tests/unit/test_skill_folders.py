"""Skills as folders: fetched whole from this machine or from GitHub, installed, and read one file at a time."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from dark_factory.catalog.skill_source import SourceError, fetch
from dark_factory.catalog.skills import SkillCatalog, SkillError
from dark_factory.domain.models import Factory

SKILL = "---\nname: sql-review\ndescription: Reviews SQL\n---\nRead references/style.md first.\n"
SHA = "a" * 40


def _source(tmp_path: Path) -> Path:
    root = tmp_path / "sql-review"
    (root / "references").mkdir(parents=True)
    (root / "SKILL.md").write_text(SKILL)
    (root / "references" / "style.md").write_text("Use CTEs.")
    (root / ".env").write_text("TOKEN=x")
    (root / "server.pem").write_text("key")
    (tmp_path / "outside.txt").write_text("not part of it")
    (root / "link.md").symlink_to(tmp_path / "outside.txt")
    return root


def _catalog(tmp_path: Path) -> SkillCatalog:
    return SkillCatalog(Factory(root=tmp_path / "factory", name="F", target_repo="x"))


def test_a_folder_comes_whole_without_secrets_or_links_and_is_read_file_by_file(tmp_path: Path) -> None:
    bundle = fetch(str(_source(tmp_path) / "SKILL.md"))
    assert sorted(bundle.files) == ["SKILL.md", "references/style.md"]
    skills = _catalog(tmp_path)
    skill = skills.install(bundle.name, bundle)
    assert skill.name == "sql-review" and skill.files() == ["references/style.md"]
    assert skills.index(["sql-review"]) == {"sql-review": "Reviews SQL"}
    assert "- references/style.md" in skills.read("sql-review")
    assert skills.read("sql-review", "references/style.md") == "Use CTEs."
    for outside in ("../../outside.txt", "/etc/passwd", ".source.json"):
        with pytest.raises(SkillError, match="has no file"):
            skills.read("sql-review", outside)
    skills.save("sql-review", "Reviews SQL", "New instructions.")
    assert skills.read("sql-review", "references/style.md") == "Use CTEs."
    skills.delete("sql-review", [])
    assert skills.names() == []


def test_importing_is_refused_when_the_folder_changed_since_the_preview(tmp_path: Path) -> None:
    root = _source(tmp_path)
    seen = fetch(str(root)).version
    (root / "references" / "style.md").write_text("Something else.")
    with pytest.raises(SourceError, match="changed since"):
        fetch(str(root), seen)


def _github(files: dict[str, str]) -> httpx.Client:
    def answer(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/repos/o/r/commits/main":
            return httpx.Response(200, json={"sha": SHA})
        if path == f"/repos/o/r/git/trees/{SHA}":
            tree = [{"path": p, "type": "blob", "mode": "100644", "size": len(c)} for p, c in files.items()]
            tree.append({"path": "skills/sql/link", "type": "blob", "mode": "120000", "size": 1})
            return httpx.Response(200, json={"tree": tree, "truncated": False})
        content = files.get(path.removeprefix(f"/o/r/{SHA}/"))
        return httpx.Response(404) if content is None else httpx.Response(200, text=content)

    return httpx.Client(transport=httpx.MockTransport(answer))


def test_github_brings_only_the_folder_asked_for_pinned_to_a_commit() -> None:
    files = {"README.md": "no", "skills/sql/SKILL.md": SKILL, "skills/sql/scripts/check.py": "print(1)"}
    bundle = fetch("https://github.com/o/r/tree/main/skills/sql", client=_github(files))
    assert sorted(bundle.files) == ["SKILL.md", "scripts/check.py"]
    assert bundle.version == SHA and bundle.name == "sql-review"


def test_only_github_addresses_are_fetched() -> None:
    with pytest.raises(SourceError, match="GitHub address"):
        fetch("http://169.254.169.254/latest", client=_github({}))
