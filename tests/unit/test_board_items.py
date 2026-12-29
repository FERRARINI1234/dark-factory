"""Board items that are not spec tasks: cards and epics, with or without a spec."""

from datetime import datetime

from dark_factory.admin.board import BoardEntry, Limits, build_board
from dark_factory.domain.models import BoardItem, TaskStatus
from dark_factory.store.codec import board_item_from_meta, board_item_to_meta

NOW = datetime(2026, 12, 29, 10, 0)


def _entry(items: list[BoardItem]) -> BoardEntry:
    return BoardEntry(
        specs=(),
        tasks={},
        events={},
        agents={},
        running_checks={},
        stuck_items=frozenset(),
        limits=Limits(elapsed_s=3600, blocked_s=None),
        items=items,
    )


def test_a_card_without_a_spec_lands_in_its_column() -> None:
    item = BoardItem(id="CARD-001", kind="card", title="Cliente sem acesso", status=TaskStatus.DOING, updated_at=NOW)
    board = build_board(_entry([item]), NOW)
    assert [(c.task, c.spec, c.kind) for c in board.cards(TaskStatus.DOING)] == [("CARD-001", None, "card")]


def test_an_epic_groups_its_cards_by_id() -> None:
    epic = BoardItem(id="EPIC-001", kind="epic", title="Migração", status=TaskStatus.TODO)
    card = BoardItem(id="CARD-002", kind="card", title="Ajustar DNS", epic="EPIC-001")
    board = build_board(_entry([epic, card]), NOW)
    assert {c.task: c.epic for c in board.cards(TaskStatus.TODO)} == {"EPIC-001": None, "CARD-002": "EPIC-001"}


def test_a_board_item_survives_a_round_trip_through_its_file() -> None:
    item = BoardItem(
        id="CARD-003",
        kind="card",
        title="Revisar acesso",
        status=TaskStatus.BLOCKED,
        body="Detalhe do pedido.",
        assignee="uuid-bia",
        blocker="espera o cliente",
        created_by="uuid-kenga",
        updated_at=NOW,
    )
    assert board_item_from_meta(board_item_to_meta(item), item.body) == item
