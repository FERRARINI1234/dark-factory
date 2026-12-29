from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any


class Provider(StrEnum):
    CLAUDE = "claude"
    CURSOR = "cursor"
    OPENCODE = "opencode"
    ANTIGRAVITY = "antigravity"


class Priority(StrEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


class TaskStatus(StrEnum):
    TODO = "todo"
    DOING = "doing"
    BLOCKED = "blocked"
    DONE = "done"


class SpecStatus(StrEnum):
    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    STUCK = "stuck"
    TASKS_DONE = "tasks_done"
    IN_QA = "in_qa"
    PR_OPEN = "pr_open"
    IN_REVIEW = "in_review"
    CHANGES_REQUESTED = "changes_requested"
    APPROVED = "approved"
    AWAITING_OWNER = "awaiting_owner"
    AWAITING_POLICY = "awaiting_policy"
    MERGED = "merged"
    ARCHIVED = "archived"


class Verdict(StrEnum):
    WAITING = "waiting"
    """Their stage has not started yet."""
    PENDING = "pending"
    """Notified; their decision is missing."""
    APPROVED = "approved"
    CHANGES = "changes"
    """Rejected or requested changes."""


@dataclass(frozen=True, slots=True)
class Validator:
    """A code reviewer, QA or PR reviewer of a spec (or of a task, for code review), with their focus."""

    agent: str
    focus: str = ""
    verdict: Verdict = Verdict.WAITING


class MessageKind(StrEnum):
    ASSIGNMENT = "assignment"
    MESSAGE = "message"
    COMPLETION = "completion"
    SYSTEM = "system"


@dataclass(frozen=True, slots=True)
class Agent:
    uuid: str
    name: str
    title: str
    provider: Provider
    model: str
    role: str
    manager: str | None = None
    skills: tuple[str, ...] = ()
    mcps: tuple[str, ...] = ()
    context_window_max: int = 120_000
    can_hire: bool = False
    max_reports: int = 5
    created_by: str | None = None
    active: bool = True
    about: str = ""
    personality: str = ""
    """Tone, values, work style and collaboration. Goes into the prompt; the manager can change it."""

    @property
    def slug(self) -> str:
        return f"{self.uuid}-{slugify(self.name)}"


def worktree_name(p: Agent) -> str:
    """Name of the agent's worktree folder and branches: first name + UUID prefix (unique and readable)."""
    return f"{slugify(p.name).split('-')[0]}-{p.uuid[:8]}"


@dataclass(frozen=True, slots=True)
class RoleCatalog:
    provider: Provider
    path: str


@dataclass(frozen=True, slots=True)
class AssistantSettings:
    """The CLI that answers the owner in the chat: provider, model and the CLI's own permission mode."""

    provider: str = "claude"
    model: str = "sonnet"
    mode: str = "manual"


@dataclass(frozen=True, slots=True)
class Checks:
    """Deterministic check run by the orchestrator (e.g. the target's test suite)."""

    command: str
    timeout_s: int = 600
    integration: bool = True
    merge: bool = True
    env: tuple[str, ...] = ()
    """Extra environment variables the checks receive (the rest of the factory environment, tokens included, is
    left out)."""


DEFAULT_DENY = ("dark-factory", "sudo", "git push", "git rebase", "git worktree")


@dataclass(frozen=True, slots=True)
class Sandbox:
    """Shell commands denied to agents and extra paths they cannot read (on top of the default ones).
    `readable` are folders outside the factory that every agent may read but never write (for example a folder of
    specs kept elsewhere); they must not be inside the factory."""

    deny: tuple[str, ...] = DEFAULT_DENY
    deny_read: tuple[str, ...] = ()
    readable: tuple[str, ...] = ()


DESTINATION_KINDS = ("slack", "discord", "teams", "ntfy", "webhook")
APPROVAL_MODES = ("auto", "owner", "host")


@dataclass(frozen=True, slots=True)
class Destination:
    """Where notifications go. The URL lives in an environment variable (`url_env`), never in the file.
    Empty `events` receives all of them."""

    kind: str
    url_env: str
    events: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Factory:
    root: Path
    name: str
    target_repo: str
    base_branch: str = "main"
    host: str = "auto"
    supervisor: str | None = None
    curator: str | None = None
    """The agent that curates the knowledge base after each merge. None: nobody is notified; the gaps report remains."""
    reviewers: tuple[str, ...] = ()
    """PR reviewers the specs may use (generic and specialists)."""
    approval: str = "auto"
    """auto: the factory merges what the reviewer approves. owner: waits for the owner's approval (card, CLI or MCP).
    host: the PR stays open and the owner merges it on GitHub or Azure DevOps; the factory detects it and moves on."""
    qa: tuple[str, ...] = ()
    """QA agents the specs may use: they approve or reject the spec before the PR. Without any, only `qa_command`
    (if any) runs."""
    code_reviewers: tuple[str, ...] = ()
    """Code reviewers the specs may use: each task is reviewed by the spec's code reviewers before it is integrated."""
    qa_command: str | None = None
    """Smoke test of the target run on the integration branch before the PR (e.g. `uv run python -m app --smoke`)."""
    role_catalogs: tuple[RoleCatalog, ...] = ()
    external_knowledge: tuple[str, ...] = ()
    compaction_pct: int = 80
    max_parallel: int = 6
    budget_usd: float | None = None
    budget_per_spec_usd: float | None = None
    prices_usd_per_mtok: dict[str, dict[str, float]] = field(default_factory=dict)
    available_mcps: dict[str, dict[str, Any]] = field(default_factory=dict)
    available_skills: tuple[str, ...] = ()
    checks: Checks | None = None
    sandbox: Sandbox = Sandbox()
    notifications: tuple[Destination, ...] = ()
    isolation: str = "rules"
    """none | rules | sandbox (see docs/ISOLATION.md)."""
    turn_timeout_s: int = 1800
    provider_retries: tuple[float, ...] = (10, 60, 300)
    memory_max_lines: int = 200
    idle_max_hours: float | None = 4
    language: str = "en"
    description: str = ""
    removed_agents: dict[str, str] = field(default_factory=dict)
    """uuid → name of the agents removed from the factory, so the history still shows who did what."""
    assistant: AssistantSettings = AssistantSettings()


@dataclass(frozen=True, slots=True)
class PullRequest:
    url: str | None = None
    status: str | None = None


@dataclass(frozen=True, slots=True)
class Spec:
    id: str
    title: str
    status: SpecStatus
    supervisor: str | None
    owner: str | None
    created_at: datetime
    folder: str
    pr: PullRequest = PullRequest()
    cost_usd: float = 0.0
    tokens: int = 0
    body: str = ""
    extra_budget_usd: float = 0.0
    """Sum of the owner's budget raises above the factory's `budget_per_spec_usd`."""
    budget_blocked: bool = False
    """Budget reached: no agent is woken by a message about this spec until the owner raises it."""
    issue: str | None = None
    """Issue or work item that the spec's PR closes (comes from the request)."""
    code_reviewers: tuple[Validator, ...] = ()
    """Copied to each task on its first report_done with a diff; the verdicts live in the task."""
    qa: tuple[Validator, ...] = ()
    reviewers: tuple[Validator, ...] = ()
    no_qa: bool = False
    """The owner chose no QA agent for this spec (only `qa_command`, if any, runs)."""
    drafted_by: str | None = None
    """Who drafted the spec for its owner (a spec writer): the spec waits as a draft until the owner starts it."""

    @property
    def branch(self) -> str:
        return f"factory/{self.id.lower()}/integration"


@dataclass(frozen=True, slots=True)
class Task:
    id: str
    spec: str
    title: str
    status: TaskStatus
    assignee: str | None = None
    reviewer: str | None = None
    created_by: str | None = None
    depends_on: tuple[str, ...] = ()
    awaiting_review: bool = False
    blocker: str | None = None
    commit: str | None = None
    body: str = ""
    system: str | None = None  # task created by the factory: "sync" or "merge_checks"
    without_changes: bool = False
    """The reviewer accepted it with no repository change (a knowledge map, an analysis): done without a commit."""
    code_review: tuple[Validator, ...] = ()
    """This task's code review round: the spec's code reviewers and their verdicts."""


BOARD_KINDS = ("card", "epic")


@dataclass(frozen=True, slots=True)
class BoardItem:
    """A board item that is not a spec task: a card (support, a request with no spec) or an epic that groups items."""

    id: str
    kind: str
    title: str
    status: TaskStatus = TaskStatus.TODO
    body: str = ""
    assignee: str | None = None
    epic: str | None = None
    spec: str | None = None
    blocker: str | None = None
    created_by: str | None = None
    updated_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class Message:
    id: str
    sender: str
    recipient: str
    kind: MessageKind
    text: str
    created_at: datetime
    urgent: bool = False
    spec: str | None = None
    task: str | None = None


@dataclass(frozen=True, slots=True)
class Span:
    span_id: str
    exec_id: str
    agent: str
    kind: str
    name: str
    start: datetime
    end: datetime | None = None
    parent: str | None = None
    spec: str | None = None
    tokens_in: int = 0
    tokens_out: int = 0
    tokens_cache: int = 0
    cost_usd: float = 0.0
    estimated: bool = False
    error: str | None = None
    data: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Question:
    """An agent's question to the owner. The answer reaches the agent as a message from the owner."""

    id: str
    agent: str
    text: str
    created_at: datetime
    spec: str | None = None
    answer: str | None = None
    answered_at: datetime | None = None

    @property
    def open(self) -> bool:
        return self.answer is None


@dataclass(frozen=True, slots=True)
class Request:
    file: str
    title: str
    text: str
    source: str
    created_at: datetime
    priority: str = "normal"
    spec: str | None = None
    issue: str | None = None
    """Number of the issue (GitHub) or work item (Azure DevOps) the request came from."""
    code_reviewers: tuple[tuple[str, str], ...] = ()
    """(agent name or id, focus) chosen by the owner; empty means the agent asks or uses the generic one."""
    qa: tuple[tuple[str, str], ...] = ()
    reviewers: tuple[tuple[str, str], ...] = ()
    no_qa: bool = False
    generic: bool = False
    """The owner said to use the generic validators wherever none was named."""
    assignee: str | None = None
    """Agent (uuid) who takes the request; empty means the Supervisor."""
    writer: str | None = None
    """Agent (uuid) who drafts the spec for the assignee; the owner approves the draft before work starts."""


def slugify(text: str) -> str:
    base = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-") or "unnamed"
