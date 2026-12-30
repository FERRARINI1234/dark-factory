"""Fetches a skill as a whole folder (SKILL.md plus its references and scripts), from a folder of this machine or
from GitHub. Nothing fetched is ever executed. The version (a commit, or a hash of the local files) ties what is
imported to what was previewed."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import frontmatter
import httpx

from dark_factory.i18n import t

SKILL_FILE = "SKILL.md"
SOURCE_FILE = ".source.json"
MAX_FILES = 200
MAX_FILE = 2_000_000
MAX_TOTAL = 10_000_000
SECRET_SUFFIXES = (".pem", ".key", ".pfx", ".p12")
GITHUB = re.compile(r"^https://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?(?:/(?:tree|blob)/([^/]+)(?:/(.*?))?)?/?$")


class SourceError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Bundle:
    name: str
    description: str
    files: dict[str, bytes]
    """Relative path → content; always has SKILL.md."""
    source: str
    version: str


def wanted(path: str) -> bool:
    """Hidden files, caches and key files never come along."""
    parts = PurePosixPath(path).parts
    if not parts or ".." in parts or path.startswith("/"):
        return False
    if any(p.startswith(".") or p in ("__pycache__", "node_modules") for p in parts):
        return False
    return not path.lower().endswith(SECRET_SUFFIXES)


def fetch(source: str, version: str | None = None, client: httpx.Client | None = None) -> Bundle:
    source = source.strip()
    if source.startswith(("http://", "https://")):
        if client is not None:
            return _github(source, version, client)
        with httpx.Client(timeout=30) as own:
            return _github(source, version, own)
    bundle = _folder(source)
    if version and bundle.version != version:
        raise SourceError(t("the skill changed since you looked at it: look again before importing"))
    return bundle


def _check_size(count: int, size: int, largest: int) -> None:
    if count > MAX_FILES or size > MAX_TOTAL or largest > MAX_FILE:
        raise SourceError(t("the skill folder is too big to import (at most 200 files and 10 MB)"))


def _bundle(files: dict[str, bytes], fallback: str, source: str, version: str) -> Bundle:
    if SKILL_FILE not in files:
        raise SourceError(t("there is no SKILL.md there"))
    try:
        post = frontmatter.loads(files[SKILL_FILE].decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise SourceError(t("SKILL.md could not be read")) from exc
    name = str(post.metadata.get("name") or fallback)
    return Bundle(name, str(post.metadata.get("description") or "").strip(), files, source, version)


def _walk(root: Path) -> Iterator[tuple[str, Path]]:
    for folder, folders, names in root.walk():  # walk() does not follow links
        folders[:] = sorted(f for f in folders if wanted(f))
        for name in sorted(names):
            file = folder / name
            relative = file.relative_to(root).as_posix()
            if wanted(relative) and not file.is_symlink():
                yield relative, file


def _folder(source: str) -> Bundle:
    root = Path(source).expanduser()
    if root.name == SKILL_FILE:
        root = root.parent
    if not (root / SKILL_FILE).is_file():
        raise SourceError(t("there is no SKILL.md there"))
    found: list[tuple[str, Path]] = []
    size = largest = 0
    for relative, file in _walk(root):
        length = file.stat().st_size
        size, largest = size + length, max(largest, length)
        found.append((relative, file))
        _check_size(len(found), size, largest)
    files = {relative: file.read_bytes() for relative, file in found}
    digest = hashlib.sha256()
    for relative, content in files.items():
        digest.update(f"{relative}\0{len(content)}\0".encode() + content)
    return _bundle(files, root.name, str(root), digest.hexdigest()[:12])


def _get(client: httpx.Client, url: str) -> httpx.Response:
    try:
        response = client.get(url)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise SourceError(t("GitHub did not answer for this address: {error}", error=str(exc))) from exc
    return response


def _github(source: str, version: str | None, client: httpx.Client) -> Bundle:
    match = GITHUB.match(source)
    if not match:
        raise SourceError(t("use a GitHub address like https://github.com/owner/repo/tree/main/folder"))
    owner, repo, ref, path = match.groups()
    api = f"https://api.github.com/repos/{owner}/{repo}"
    commit = version or str(_get(client, f"{api}/commits/{ref or 'HEAD'}").json()["sha"])
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise SourceError(t("use a GitHub address like https://github.com/owner/repo/tree/main/folder"))
    tree = _get(client, f"{api}/git/trees/{commit}?recursive=1").json()
    if tree.get("truncated"):
        raise SourceError(t("this repository is too big to list: clone it and import the folder"))
    prefix = (path or "").removesuffix(SKILL_FILE).strip("/")
    prefix = prefix + "/" if prefix else ""
    entries = [
        (e["path"].removeprefix(prefix), e["path"], int(e.get("size") or 0))
        for e in tree["tree"]
        # mode 120000 is a symbolic link
        if e["type"] == "blob" and e.get("mode") != "120000" and e["path"].startswith(prefix)
    ]
    entries = [e for e in entries if wanted(e[0])]
    if not any(relative == SKILL_FILE for relative, _, _ in entries):
        raise SourceError(t("there is no SKILL.md there"))
    _check_size(len(entries), sum(s for *_, s in entries), max(s for *_, s in entries))
    raw = f"https://raw.githubusercontent.com/{owner}/{repo}/{commit}/"
    files = {relative: _get(client, raw + full).content for relative, full, _ in entries}
    fallback = prefix.rstrip("/").rsplit("/", 1)[-1] or repo
    return _bundle(files, fallback, source, commit)
