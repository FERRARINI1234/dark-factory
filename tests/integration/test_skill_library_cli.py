"""The skill library from the command line: list what ships, copy one into the factory, refuse the rest."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from dark_factory.cli import app


def _cli(*args: str) -> tuple[int, str]:
    r = CliRunner().invoke(app, list(args))
    return r.exit_code, r.output


@pytest.fixture
def factory(tmp_path: Path, remote_repo: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr("dark_factory.cli.shutil.which", lambda _: None)
    folder = tmp_path / "fac"
    code, out = _cli("factory", "new", str(folder), "--name", "Lib", "--repo", str(remote_repo), "--team", "feature")
    assert code == 0, out
    return folder


def test_library_lists_the_shipped_skills_and_marks_the_ones_not_added(factory: Path) -> None:
    code, out = _cli("skill", "library", "--factory", str(factory))
    assert code == 0, out
    lines = [line.split("\t") for line in out.strip().splitlines()]
    names = {name for name, _, _ in lines}
    assert {"airflow-rest-api", "dbt-medallion", "skill-creator"} <= names
    assert all(status == "not added" for _, _, status in lines)


def test_add_copies_the_skill_into_the_factory_and_refuses_a_second_time(factory: Path) -> None:
    code, out = _cli("skill", "add", "dbt-medallion", "--factory", str(factory))
    assert code == 0, out
    assert (factory / "skills" / "dbt-medallion.md").is_file()
    code, out = _cli("skill", "library", "--factory", str(factory))
    assert "dbt-medallion\t" in out and "\tadded" in out
    code, out = _cli("skill", "add", "dbt-medallion", "--factory", str(factory))
    assert code != 0
    code, out = _cli("skill", "add", "not-in-library", "--factory", str(factory))
    assert code != 0
