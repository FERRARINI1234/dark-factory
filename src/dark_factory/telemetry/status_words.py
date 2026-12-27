"""Status values shown as words in the text reports: translated here, never in the data (logic and JSON keep the
raw value)."""

from __future__ import annotations

from dark_factory.i18n import t


def spec_status(value: str) -> str:
    return {
        "draft": t("draft"),
        "in_progress": t("in_progress"),
        "stuck": t("stuck"),
        "tasks_done": t("tasks_done"),
        "in_qa": t("in_qa"),
        "pr_open": t("pr_open"),
        "in_review": t("in_review"),
        "changes_requested": t("changes_requested"),
        "approved": t("approved"),
        "awaiting_owner": t("awaiting_owner"),
        "awaiting_policy": t("awaiting_policy"),
        "merged": t("merged"),
        "archived": t("archived"),
    }.get(value, value)


def task_status(value: str) -> str:
    return {"todo": t("todo"), "doing": t("doing"), "blocked": t("blocked"), "done": t("done")}.get(value, value)


def pr_status(value: str) -> str:
    return {"open": t("open"), "merged": t("merged"), "closed": t("closed")}.get(value, value)


def agent_state(value: str) -> str:
    """The state of an agent: the known ones are translated; any other is shown as it is, without underscores."""
    known = {
        "idle": t("idle"),
        "working": t("working"),
        "stuck": t("stuck"),
        "resuming": t("resuming"),
        "alerted": t("alerted"),
    }
    return known.get(value, value.replace("_", " "))
