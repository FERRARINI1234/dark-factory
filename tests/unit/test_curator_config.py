"""The curator is the agent declared as `curator` in FACTORY.md, not the one that holds a role name."""

from pathlib import Path

from dark_factory.domain.models import Factory
from dark_factory.knowledge.history import empty_knowledge_warning
from dark_factory.store.codec import factory_from_meta, factory_to_meta


def _factory(root: Path, **fields: object) -> Factory:
    return Factory(root=root, name="Alfa", target_repo="git@example.com:alfa.git", **fields)  # type: ignore[arg-type]


def test_the_declared_curator_survives_a_round_trip(tmp_path: Path) -> None:
    meta = factory_to_meta(_factory(tmp_path, curator="agent-uuid"))
    assert factory_from_meta(tmp_path, meta).curator == "agent-uuid"


def test_no_curator_is_declared_by_default(tmp_path: Path) -> None:
    assert factory_from_meta(tmp_path, factory_to_meta(_factory(tmp_path))).curator is None


def test_the_warning_names_the_declared_curator() -> None:
    assert "curator Bia" in empty_knowledge_warning("Bia")


def test_the_warning_without_a_curator_does_not_ask_to_hire_one() -> None:
    text = empty_knowledge_warning(None)
    assert "no active curator is declared in FACTORY.md" in text
    assert "hire" not in text
