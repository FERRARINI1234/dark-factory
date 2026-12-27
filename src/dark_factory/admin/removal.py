"""Removing an agent from the factory: what would be left orphaned refuses it; otherwise the agent's session,
worktrees and files go, and its name stays in `removed_agents` so the history still shows who did what."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import replace

from dark_factory.domain.models import Agent, SpecStatus, TaskStatus, worktree_name
from dark_factory.git_svc.worktrees import Worktrees
from dark_factory.i18n import t
from dark_factory.store.factory_store import FactoryStore

CLOSED = (SpecStatus.MERGED, SpecStatus.ARCHIVED)
CloseSession = Callable[[str], Awaitable[None]]


class RemovalRefused(ValueError):
    """The agent still has work or people depending on them."""


class AgentRemoval:
    def __init__(self, store: FactoryStore, close_session: CloseSession | None = None) -> None:
        self.store = store
        self.close_session = close_session

    def blockers(self, agent: Agent) -> list[str]:
        """What must be reassigned before `agent` can go. Empty: it can be removed."""
        reasons: list[str] = []
        reports = [a.name for a in self.store.list_agents() if a.manager == agent.uuid]
        if reports:
            reasons.append(t("manages {reports}: give them another manager first", reports=", ".join(reports)))
        open_specs = [s for s in self.store.list_specs() if s.status not in CLOSED]
        if agent.uuid == self.store.load_factory().supervisor and open_specs:
            reasons.append(t("is the Supervisor and {specs} is still open", specs=", ".join(s.id for s in open_specs)))
        for spec in open_specs:
            if spec.owner == agent.uuid:
                reasons.append(t("owns {spec}", spec=spec.id))
            if agent.uuid in {v.agent for v in (*spec.code_reviewers, *spec.qa, *spec.reviewers)}:
                reasons.append(t("validates {spec}", spec=spec.id))
            for task in self.store.list_tasks(spec.id):
                if task.status is TaskStatus.DONE:
                    continue
                if task.assignee == agent.uuid:
                    reasons.append(t("has the open task {task}", task=f"{spec.id}/{task.id}"))
                elif task.reviewer == agent.uuid:
                    reasons.append(t("reviews the open task {task}", task=f"{spec.id}/{task.id}"))
        return reasons

    async def remove(self, agent_uuid: str, by: str = "owner", reason: str = "") -> Agent:
        agent = self.store.get_agent(agent_uuid)
        reasons = self.blockers(agent)
        if reasons:
            raise RemovalRefused(t("{name} cannot be removed: {reasons}.", name=agent.name, reasons="; ".join(reasons)))
        if self.close_session:
            await self.close_session(agent.uuid)
        await Worktrees(self.store.root).remove_agent(worktree_name(agent))
        self.store.delete_agent(agent.uuid)
        f = self.store.load_factory()
        self.store.save_factory(
            replace(
                f,
                supervisor=None if f.supervisor == agent.uuid else f.supervisor,
                code_reviewers=tuple(u for u in f.code_reviewers if u != agent.uuid),
                qa=tuple(u for u in f.qa if u != agent.uuid),
                reviewers=tuple(u for u in f.reviewers if u != agent.uuid),
                removed_agents={**f.removed_agents, agent.uuid: agent.name},
            )
        )
        self.store.commit(f"agent: {by} removed {agent.name}" + (f" ({reason})" if reason else ""))
        return agent
