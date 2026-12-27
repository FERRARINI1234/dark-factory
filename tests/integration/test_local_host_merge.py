from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from dark_factory.admin.new_project import start_local
from dark_factory.host_svc.base import HostError, PullRequestDraft
from dark_factory.host_svc.local import LocalHost


@pytest.fixture(autouse=True)
def identity(monkeypatch: pytest.MonkeyPatch) -> None:
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "t")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "t@t")


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def factory_clone(target: Path, tmp: Path) -> Path:
    bare = tmp / "repo"
    git(tmp, "clone", "-q", "--bare", str(target), str(bare))
    work = tmp / "work"
    git(tmp, "clone", "-q", str(bare), str(work))
    git(work, "commit", "-q", "--allow-empty", "-m", "feat: done")
    git(work, "push", "-q", "origin", "HEAD:refs/heads/spec")
    return bare


async def test_a_new_local_project_takes_the_merge_into_its_checked_out_main(tmp_path: Path) -> None:
    target = start_local("Shop", tmp_path / "shop")
    host = LocalHost(factory_clone(target, tmp_path), tmp_path / "runtime")
    pr = await host.open_pr(PullRequestDraft(branch="spec", base="main", title="t", body="b"))
    assert await host.merge(pr)
    assert git(target, "log", "-1", "--format=%s") == "feat: done"


async def test_a_checked_out_target_that_refuses_the_push_says_how_to_fix_it(tmp_path: Path) -> None:
    target = tmp_path / "app"
    target.mkdir()
    git(target, "init", "-q", "-b", "main")
    git(target, "commit", "-q", "--allow-empty", "-m", "init")
    host = LocalHost(factory_clone(target, tmp_path), tmp_path / "runtime")
    pr = await host.open_pr(PullRequestDraft(branch="spec", base="main", title="t", body="b"))
    with pytest.raises(HostError, match="updateInstead"):
        await host.merge(pr)
