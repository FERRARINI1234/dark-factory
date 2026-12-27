"""Each CLI's own permission modes, as the chat assistant offers them (the team's sessions use none of these)."""

from __future__ import annotations

MODES: dict[str, tuple[str, ...]] = {
    "claude": ("manual", "acceptEdits", "plan", "auto", "bypassPermissions"),
    "antigravity": ("default", "accept-edits", "plan", "auto"),
    "cursor": ("default", "plan", "ask", "force"),
    "opencode": ("build", "plan"),
}
"""The first mode of each CLI is its default: it asks before edits and commands where the CLI can ask."""

UNATTENDED: dict[str, str] = {"claude": "bypassPermissions", "cursor": "force"}
"""The mode in which the CLI runs without asking: the owner said not to be asked, so merges are not asked either."""

ASKS: frozenset[str] = frozenset({"claude", "antigravity"})
"""CLIs whose headless sessions can ask the owner before a tool runs (the others refuse or run per their mode)."""


def default_mode(provider: str) -> str:
    return MODES[provider][0]


def valid_mode(provider: str, mode: str) -> str:
    if mode not in MODES.get(provider, ()):
        raise ValueError(f"{provider} has no mode '{mode}' (it has: {', '.join(MODES.get(provider, ()))}).")
    return mode
