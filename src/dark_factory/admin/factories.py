from __future__ import annotations

import secrets
from dataclasses import replace
from pathlib import Path

from dark_factory.admin.team_templates import apply_team, load_team_template
from dark_factory.domain.models import Checks, Factory, RoleCatalog
from dark_factory.git_svc.worktrees import Worktrees
from dark_factory.i18n import t
from dark_factory.store import registry
from dark_factory.store.factory_store import FactoryStore
from dark_factory.store.frontmatter_io import read_md
from dark_factory.store.migration import open_factory


def admin_token_path() -> Path:
    return registry.home() / "admin.token"


def token_admin(new_one: bool = False) -> str:
    """Token of the admin MCP, stored with mode 0600 in DARK_FACTORY_HOME."""
    file = admin_token_path()
    if file.exists() and not new_one:
        return file.read_text(encoding="utf-8").strip()
    file.parent.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(32)
    file.write_text(token, encoding="utf-8")
    file.chmod(0o600)
    return token


async def create_factory(
    root: Path,
    name: str,
    target_repo: str,
    base_branch: str = "main",
    catalogs: tuple[RoleCatalog, ...] = (),
    budget_usd: float | None = None,
    checks: str | None = None,
    model: str | None = None,
    language: str = "en",
) -> FactoryStore:
    """File structure + its own git and a bare clone of the target. The factory starts clean, with no agent and no
    role, unless a team template (feature, bugfix, refactor) is named."""
    if model:
        load_team_template(model)
    root = root.expanduser().resolve()
    if (root / "FACTORY.md").exists():
        raise FileExistsError(t("a factory already exists at {root}", root=root))
    store = FactoryStore.create(
        Factory(
            root=root,
            name=name,
            target_repo=target_repo,
            base_branch=base_branch,
            role_catalogs=catalogs,
            budget_usd=budget_usd,
            language=language,
        )
    )
    if model:
        apply_team(store, model)
    if checks:
        store.save_factory(replace(store.load_factory(), checks=Checks(checks)))
        store.commit("factory: checks")
    await Worktrees(root).clone(target_repo)
    registry.register_factory(root)
    return store


def factory_root(reference: str | None) -> Path:
    """Folder of a factory by path, by registered name, or the only one registered. Opens nothing."""
    if reference and (Path(reference).expanduser() / "FACTORY.md").exists():
        return Path(reference).expanduser().resolve()
    registered = [p for p in registry.load().factories if (p / "FACTORY.md").exists()]
    if reference:
        for root in registered:
            meta = read_md(root / "FACTORY.md")[0]
            if str(meta.get("name") or meta.get("nome") or "").lower() == reference.lower():
                return root
        raise LookupError(t("factory '{reference}' not found", reference=reference))
    if len(registered) == 1:
        return registered[0]
    raise LookupError(t("pass --factory (no factory or several factories are registered)"))


def resolve_factory(reference: str | None) -> FactoryStore:
    """The factory by path, by registered name, or the only one registered (migrated when still in the old format)."""
    return open_factory(factory_root(reference))
