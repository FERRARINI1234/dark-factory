from __future__ import annotations

import asyncio
import secrets
import uuid
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver import Context

from dark_factory.admin.board import board_text, read_board
from dark_factory.admin.factories import create_factory
from dark_factory.admin.history import history_text, read_history
from dark_factory.admin.mcp_admin_team import register_team_tools
from dark_factory.admin.overview import overview, spec_detail, timeline
from dark_factory.admin.questions import QuestionClosed, Questions
from dark_factory.admin.report import period_of, read_report, report_markdown
from dark_factory.admin.service import AdminService, InvalidManagement
from dark_factory.admin.team_templates import apply_team
from dark_factory.admin.validator_choice import RequestedValidators, parse_entries
from dark_factory.catalog.roles import Catalog, RoleNotFound
from dark_factory.domain.models import Agent, Message, MessageKind
from dark_factory.host_svc import choose_host
from dark_factory.host_svc.base import HostError, InvalidIssue, issue_number
from dark_factory.i18n import t
from dark_factory.mcp_server.server import TOKEN_HEADER
from dark_factory.mcp_server.tools import Refusal
from dark_factory.orchestrator.budget import InvalidBudget
from dark_factory.orchestrator.runtime import Orchestrator
from dark_factory.orchestrator.spec_flow import InvalidDecision
from dark_factory.store import registry
from dark_factory.store.factory_store import NotFound, now
from dark_factory.store.migration import open_factory
from dark_factory.telemetry.metrics import Metrics, interval, report


def create_admin_mcp(orch: Orchestrator, token: str) -> MCPServer:
    """MCP that lets the user's Claude Code manage the factory by conversation (agents, roles, requests)."""
    mcp = MCPServer(
        "dark-factory-admin", instructions="Dark Factory administration: factories, agents, roles and requests."
    )
    admin = AdminService(orch.store)

    def authorize(ctx: Context) -> None:
        received_one = (ctx.headers or {}).get(TOKEN_HEADER, "")
        if not secrets.compare_digest(received_one.encode(), token.encode()):
            raise Refusal(t("Invalid admin token."))

    def agent_by_ref(ref: str) -> str:
        for p in orch.store.list_agents():
            if ref.lower() in (p.uuid.lower(), p.name.lower()):
                return p.uuid
        raise Refusal(t("Agent '{ref}' does not exist.", ref=ref))

    def handle(exc: Exception) -> Refusal:
        return Refusal(str(exc))

    register_team_tools(mcp, orch, authorize, agent_by_ref)

    @mcp.tool()
    def admin_list_factories(ctx: Context) -> str:
        """Factories registered on this machine."""
        authorize(ctx)
        lines = []
        for root in registry.load().factories:
            if (root / "FACTORY.md").exists():
                f = open_factory(root).load_factory()
                current = " (being served)" if root == orch.store.root else ""
                lines.append(f"- {f.name}{current}: {root} → {f.target_repo}")
        return "\n".join(lines) or "No factories registered."

    @mcp.tool()
    async def admin_create_factory(
        folder: str, name: str, target_repo: str, ctx: Context, base_branch: str = "main", team: str | None = None
    ) -> str:
        """Creates a new factory (a folder with its own git). `team`: feature, bugfix or refactor; without it the
        factory starts clean, with no agent and no role: build the team with admin_found_on_machine, admin_import,
        admin_new_role, admin_hire_agent and admin_set_supervisor. Serve it with `dark-factory serve`."""
        authorize(ctx)
        try:
            store = await create_factory(Path(folder), name, target_repo, base_branch, (), None, None, team)
        except (FileExistsError, OSError, RuntimeError, InvalidManagement) as exc:
            raise handle(exc) from exc
        return f"Factory '{name}' created in {store.root}. Start it with: dark-factory serve --factory {store.root}"

    @mcp.tool()
    def admin_apply_team(team: str, ctx: Context) -> str:
        """Applies a team template (feature, bugfix, refactor) to the served factory: hires its agents and fills the
        Supervisor and validator positions that are vacant. Filled positions are kept."""
        authorize(ctx)
        try:
            hired = apply_team(orch.store, team)
        except InvalidManagement as exc:
            raise handle(exc) from exc
        names = ", ".join(f"{p.name} ({p.title})" for p in hired) or "nobody (positions already filled)"
        return f"Team {team} applied. Hired: {names}."

    @mcp.tool()
    def admin_set_validators(group: str, agents: list[str], ctx: Context) -> str:
        """Sets who belongs to a validator group of the factory: code_reviewers (review every task), qa (check the
        spec before the PR) or reviewers (review the PR). `agents` = names or UUIDs; each spec picks from these."""
        authorize(ctx)
        try:
            members = admin.set_validator_group(group, [agent_by_ref(a) for a in agents])
        except InvalidManagement as exc:
            raise handle(exc) from exc
        names = ", ".join(orch.store.get_agent(u).name for u in members) or "nobody"
        return f"The factory's {group}: {names}."

    @mcp.tool()
    def admin_list_agents(ctx: Context) -> str:
        """Agents of the served factory, with manager, provider, model, role and what each one is about (who takes
        which kind of work)."""
        authorize(ctx)
        agents = orch.store.list_agents()
        names = {p.uuid: p.name for p in agents}
        supervisor = orch.store.load_factory().supervisor

        def about(p: Agent) -> str:
            text = " ".join(p.about.split())
            return f" · about: {text[:300]}" if text else ""

        return (
            "\n".join(
                f"- {p.name} ({p.title}){' · SUPERVISOR' if p.uuid == supervisor else ''} · manager "
                f"{names.get(p.manager or '', '—')} · {p.provider.value}/{p.model} · role {p.role}"
                f"{'' if p.active else ' · INACTIVE'}{about(p)} · {p.uuid}"
                for p in agents
            )
            or "No agents yet."
        )

    @mcp.tool()
    def admin_hire_agent(
        name: str,
        title: str,
        provider: str,
        model: str,
        role: str,
        ctx: Context,
        manager: str | None = None,
        skills: list[str] | None = None,
        mcps: list[str] | None = None,
        context_window_max: int = 120_000,
        can_hire: bool = False,
        about: str = "",
        personality: str = "",
    ) -> str:
        """Hires an agent. role = a catalog name or the path of a .md; manager = name or UUID."""
        authorize(ctx)
        try:
            p = admin.hire_agent(
                name=name,
                title=title,
                provider=provider,
                model=model,
                role=role,
                manager=agent_by_ref(manager) if manager else None,
                skills=skills or [],
                mcps=mcps or [],
                context_window_max=context_window_max,
                can_hire=can_hire,
                about=about,
                personality=personality,
            )
        except (InvalidManagement, RoleNotFound, ValueError) as exc:
            raise handle(exc) from exc
        orch.events.publish("agent", agent=p.uuid, action="created")
        return f"{p.name} hired ({p.uuid})."

    @mcp.tool()
    def admin_edit_agent(
        agent: str,
        ctx: Context,
        title: str | None = None,
        provider: str | None = None,
        model: str | None = None,
        role: str | None = None,
        manager: str | None = None,
        skills: list[str] | None = None,
        mcps: list[str] | None = None,
        context_window_max: int | None = None,
        can_hire: bool | None = None,
        about: str | None = None,
        personality: str | None = None,
    ) -> str:
        """Edits an agent's fields (only the ones given). Their memory is kept. personality = tone, values, work style
        and collaboration."""
        authorize(ctx)
        changes = {
            k: v
            for k, v in {
                "title": title,
                "provider": provider,
                "model": model,
                "role": role,
                "manager": agent_by_ref(manager) if manager else None,
                "skills": skills,
                "mcps": mcps,
                "context_window_max": context_window_max,
                "can_hire": can_hire,
                "about": about,
                "personality": personality,
            }.items()
            if v is not None
        }
        try:
            p = admin.edit_agent(agent_by_ref(agent), **changes)
        except (InvalidManagement, RoleNotFound, NotFound, ValueError) as exc:
            raise handle(exc) from exc
        orch.events.publish("agent", agent=p.uuid, action="edited")
        return f"{p.name} updated."

    @mcp.tool()
    async def admin_disable_agent(agent: str, ctx: Context) -> str:
        """Disables an agent (closes the session; files and memory stay)."""
        authorize(ctx)
        uuid_p = agent_by_ref(agent)
        p = admin.edit_agent(uuid_p, active=False)
        await orch.supervisor.close(uuid_p)
        orch.events.publish("agent", agent=uuid_p, action="disabled")
        return f"{p.name} disabled."

    @mcp.tool()
    async def admin_resume_agent(agent: str, ctx: Context) -> str:
        """Unsticks a stuck agent (unanswered turn or failing provider) and resumes the session."""
        authorize(ctx)
        uuid_p = agent_by_ref(agent)
        await orch.supervisor.resume_agent(uuid_p)
        return f"{orch.store.get_agent(uuid_p).name} resumed."

    @mcp.tool()
    def admin_list_roles(ctx: Context) -> str:
        """Available roles and who uses each one."""
        authorize(ctx)
        agents = orch.store.list_agents()
        lines = []
        for a in Catalog(orch.store.load_factory()).list_all():
            used = ", ".join(p.name for p in Catalog.used_by(a, agents)) or "—"
            lines.append(f"- {a.name}: {a.description} · {a.source} · used by {used}")
        return "\n".join(lines)

    @mcp.tool()
    def admin_get_role(role: str, ctx: Context) -> str:
        """The .md content of a role (name or path)."""
        authorize(ctx)
        try:
            a = Catalog(orch.store.load_factory()).resolver(role)
        except RoleNotFound as exc:
            raise handle(exc) from exc
        return f"File: {a.path}\n\n{a.text}"

    @mcp.tool()
    def admin_edit_role(role: str, text: str, ctx: Context) -> str:
        """Replaces a role's .md (with front matter). Affects every agent that uses it."""
        authorize(ctx)
        cat = Catalog(orch.store.load_factory())
        try:
            a = cat.resolver(role)
            used = [p.name for p in Catalog.used_by(a, orch.store.list_agents())]
            cat.save_text(a, text)
        except (RoleNotFound, ValueError) as exc:
            raise handle(exc) from exc
        return f"{a.name} saved in {a.path}. Agents affected: {', '.join(used) or 'none'}."

    @mcp.tool()
    def admin_set_role(agent: str, role: str, ctx: Context, duplicate: bool = False) -> str:
        """Changes an agent's role; duplicate=true first creates a copy just for that agent."""
        authorize(ctx)
        cat = Catalog(orch.store.load_factory())
        try:
            uuid_p = agent_by_ref(agent)
            a = cat.resolver(role)
            if duplicate:
                a = cat.duplicate(a, orch.store.get_agent(uuid_p).name)
            admin.edit_agent(uuid_p, role=a.name)
        except (RoleNotFound, InvalidManagement, ValueError) as exc:
            raise handle(exc) from exc
        return f"The agent now uses the role {a.name}."

    @mcp.tool()
    async def submit_request(
        title: str,
        text: str,
        ctx: Context,
        priority: str = "normal",
        issue: str | None = None,
        code_reviewers: list[str] | None = None,
        qa: list[str] | None = None,
        reviewers: list[str] | None = None,
        no_qa: bool = False,
        generic: bool = False,
        to: str | None = None,
        writer: str | None = None,
    ) -> str:
        """Submits a development request. `to`: the agent who takes it, chosen from the team (admin_list_agents):
        the agent whose role or about covers this kind of work, or that agent's manager when it has one; with no
        designation, any free agent. Without `to`, the Supervisor takes it. `writer`: an agent with the spec-writer
        role, who drafts the spec for `to`; the owner then starts the draft (admin_start_spec). With `issue` (a GitHub
        issue or Azure DevOps work item number), its text goes into the request and the PR closes it.

        Who validates the spec, each 'Name: focus' from the factory groups: `code_reviewers`, `qa` (or `no_qa` for a
        simple task) and `reviewers`. `generic` uses the least busy member wherever none is named. Without any of
        them, whoever takes it asks the owner when the factory has validators."""
        authorize(ctx)
        try:
            number = issue_number(issue)
        except InvalidIssue as exc:
            return str(exc)
        notice = ""
        if number:
            try:
                read_one = await choose_host(orch.store.load_factory()).read_issue(number)
                text = f"{text}\n\nIssue {number}: {read_one.url}\n\n{read_one.title}\n\n{read_one.body}".strip()
            except HostError as exc:
                notice, number = f" Could not read the issue ({exc}); the request goes on without a link.", None
        try:
            validators = RequestedValidators(
                tuple(parse_entries(code_reviewers or ())),
                tuple(parse_entries(qa or ())),
                tuple(parse_entries(reviewers or ())),
                no_qa,
                generic,
            )
            d = admin.submit_request(
                title,
                text,
                source="mcp-admin",
                priority=priority,
                issue=number,
                validators=validators,
                assignee=to,
                writer=writer,
            )
        except ValueError as exc:
            return str(exc)
        orch.intake.deliver_pending()
        receiver = d.writer or d.assignee or orch.store.load_factory().supervisor
        who_ = orch.store.get_agent(receiver).name if receiver else "nobody"
        return f"Request submitted ({d.file}) and delivered to {who_}.{notice}"

    @mcp.tool()
    def admin_start_spec(spec_id: str, ctx: Context, changes: str = "") -> str:
        """A draft written by a spec writer: without `changes`, starts it (its owner plans and does it); with
        `changes`, sends it back to the writer. Only after the owner said so in the conversation."""
        authorize(ctx)
        try:
            spec = (
                orch.drafts.send_back(spec_id.upper(), changes)
                if changes.strip()
                else orch.drafts.start(spec_id.upper())
            )
        except (NotFound, ValueError) as exc:
            raise handle(exc) from exc
        return f"{spec.id}: " + ("sent back to the writer." if changes.strip() else "started.")

    @mcp.tool()
    def admin_status(ctx: Context, all_specs: bool = False) -> str:
        """Factory overview: state, spending, who is working on what, stuck agents, open specs (with tasks by status
        and PR) and waiting requests. Start here."""
        authorize(ctx)
        return overview(orch.store, orch.live(), all_specs)

    @mcp.tool()
    async def admin_board(ctx: Context, in_progress_only: bool = False) -> str:
        """Task board of every open spec, by column (To do, In progress, Blocked, Done): who has each task, for how
        long, running checks, blockers and what is stalled (no activity on the task or from its agent beyond the
        factory limit, or with a stuck assignee)."""
        authorize(ctx)
        board = await asyncio.to_thread(read_board, orch.store, orch.running_checks.now(), now(), orch.in_turn())
        return board_text(board.as_dict(), in_progress_only)

    @mcp.tool()
    def admin_metrics(ctx: Context, since: str | None = None) -> str:
        """Metrics by agent, model and provider: completed tasks, returns, reviewer approvals, cost and time per task,
        and tokens. `since`: 7d, 24h or 30m (empty = since the beginning)."""
        authorize(ctx)
        try:
            cut_off = interval(since)
        except ValueError as exc:
            raise Refusal(str(exc)) from exc
        return report(Metrics(orch.store.runtime, orch.store.list_agents()).compute(cut_off))

    @mcp.tool()
    async def admin_report(ctx: Context, period: str | None = "30d") -> str:
        """Delivery report in Markdown: specs delivered in the period (by merge date) and still open, PRs opened, merged
        and closed without merge, first-review approval, median request → merge, cost, where spec time goes and the
        table of delivered specs. `period`: 7d, 30d, 90d, a date YYYY-MM-DD or 'all'."""
        authorize(ctx)
        try:
            window = period_of(None if period in (None, "", "all") else period, None, now())
        except ValueError as exc:
            raise Refusal(str(exc)) from exc
        data = await asyncio.to_thread(read_report, orch.store, window, now())
        factory = await asyncio.to_thread(orch.store.load_factory)
        return report_markdown(data, factory.name)

    @mcp.tool()
    async def admin_approve_spec(spec_id: str, decision: str, ctx: Context, reasons: list[str] | None = None) -> str:
        """Owner approval mode: decision = 'approve' (the factory merges) or 'reject' (each reason becomes a fix task
        and the PR goes back to review once they are integrated)."""
        authorize(ctx)
        if decision not in ("approve", "reject"):
            raise Refusal(t("decision must be 'approve' or 'reject'."))
        try:
            created_items = await orch.flow.after_owner_decision(spec_id.upper(), decision == "approve", reasons or [])
        except (NotFound, InvalidDecision) as exc:
            raise handle(exc) from exc
        status = orch.store.get_spec(spec_id.upper()).status.value
        return f"{spec_id.upper()}: {status}." + (f" Fix tasks: {', '.join(created_items)}." if created_items else "")

    @mcp.tool()
    def admin_raise_budget(spec_id: str, amount_usd: float, ctx: Context) -> str:
        """Adds `amount_usd` to the budget of a blocked spec; once under the new budget, it moves again."""
        authorize(ctx)
        try:
            limit_usd = orch.budget.raise_budget(spec_id.upper(), amount_usd)
        except (NotFound, InvalidBudget) as exc:
            raise handle(exc) from exc
        blocked = orch.store.get_spec(spec_id.upper()).budget_blocked
        return f"{spec_id.upper()}: budget now US$ {limit_usd:.2f}; {'still blocked' if blocked else 'released'}."

    @mcp.tool()
    def admin_get_spec(spec_id: str, ctx: Context) -> str:
        """A spec's tasks (e.g. SPEC-003): status, assignee, blockers, pending review and commits, plus the timeline
        (tasks, checks, returns, QA, PR, review, merge and stuck agents, with the running cost)."""
        authorize(ctx)
        try:
            return spec_detail(orch.store, spec_id.upper()) + "\n\n" + timeline(orch.store, spec_id.upper())
        except NotFound as exc:
            raise Refusal(t("Spec {spec_id} does not exist.", spec_id=spec_id)) from exc

    @mcp.tool()
    async def admin_spec_history(spec_id: str, ctx: Context) -> str:
        """History of a spec (e.g. SPEC-012), from request to merge: numbers (tasks, commits with + and - lines,
        returns, checks, reviews, duration and cost with the most expensive task), the path in stages, each task with
        what happened in it and its commits, including the replaced ones (returned attempt, rewritten in a sync).
        Useful to write up the story of a delivery."""
        authorize(ctx)
        try:
            return history_text(await asyncio.to_thread(read_history, orch.store, spec_id.upper(), now()))
        except NotFound as exc:
            raise Refusal(t("Spec {spec_id} does not exist.", spec_id=spec_id)) from exc

    @mcp.tool()
    def answer_question(question_id: str, answer: str, ctx: Context) -> str:
        """Answers an agent's question to the owner (see admin_status or the questions list); the answer reaches
        the agent as a message from the owner."""
        authorize(ctx)
        try:
            q = Questions(orch.store, orch.mailbox).answer(question_id, answer)
        except NotFound as exc:
            raise Refusal(t("Question {question_id} does not exist.", question_id=question_id)) from exc
        except QuestionClosed as exc:
            raise Refusal(str(exc)) from exc
        orch.events.publish("question", question=q.id, agent=q.agent, spec=q.spec, open=False)
        return f"{q.id} answered; the answer went to {orch.store.get_agent(q.agent).name}."

    @mcp.tool()
    def open_questions(ctx: Context) -> str:
        """The agents' questions still waiting for the owner's answer."""
        authorize(ctx)
        names = {a.uuid: a.name for a in orch.store.list_agents()}
        found = [q for q in orch.store.list_questions() if q.open]
        if not found:
            return "No open questions."
        return "\n\n".join(
            f"{q.id} from {names.get(q.agent, q.agent)}" + (f" ({q.spec})" if q.spec else "") + f":\n{q.text}"
            for q in found
        )

    @mcp.tool()
    def admin_message_agent(agent: str, text: str, ctx: Context, urgent: bool = False) -> str:
        """Sends your message to an agent (as in the UI chat). `urgent` interrupts the current turn.
        For new work, prefer submit_request: it reaches the Supervisor and becomes a spec."""
        authorize(ctx)
        uuid_p = agent_by_ref(agent)
        orch.mailbox.deliver(
            Message(str(uuid.uuid4()), "owner", uuid_p, MessageKind.MESSAGE, text, now(), urgent=urgent)
        )
        return f"Message delivered to {orch.store.get_agent(uuid_p).name}."

    @mcp.tool()
    def admin_pause(ctx: Context) -> str:
        """Pauses the factory: no agent is woken up until it resumes."""
        authorize(ctx)
        orch.pause()
        return "Factory paused."

    @mcp.tool()
    def admin_resume(ctx: Context) -> str:
        """Resumes the factory."""
        authorize(ctx)
        orch.resume()
        return "Factory resumed."

    # ---------- knowledge ----------
    knowledge = orch.tools.knowledge

    @mcp.tool()
    def admin_knowledge_search(question: str, ctx: Context, kind: str | None = None, region: str | None = None) -> str:
        """Searches the factory knowledge base (business, architecture, patterns, code, history, external knowledge and
        repo docs)."""
        authorize(ctx)
        return knowledge.search(question, kind, region)

    @mcp.tool()
    def admin_knowledge_read(node: str, ctx: Context) -> str:
        """A whole knowledge node, with its outgoing and incoming relations."""
        authorize(ctx)
        return knowledge.read(node)

    @mcp.tool()
    def admin_knowledge_context(topic: str, ctx: Context) -> str:
        """A package on a topic: the most relevant nodes and their neighbors."""
        authorize(ctx)
        return knowledge.build_context(topic)

    @mcp.tool()
    def admin_knowledge_gaps(ctx: Context) -> str:
        """Errors and gaps in the knowledge base: what curation needs to fix."""
        authorize(ctx)
        return knowledge.gaps()

    @mcp.tool()
    def admin_knowledge_save(
        kind: str,
        title: str,
        description: str,
        ctx: Context,
        body: str = "",
        relations: list[str] | None = None,
        sources: list[str] | None = None,
        node: str | None = None,
    ) -> str:
        """The owner saves or fixes a knowledge note (business rule, decision...). Default source: owner."""
        authorize(ctx)
        return knowledge.register(
            "owner", kind, title, description, body, relations or [], sources or ["owner"], (), "verified", node
        )

    return mcp
