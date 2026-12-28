from __future__ import annotations

import asyncio
import contextlib
import json
import os
import re
import shutil
import subprocess
import time
from dataclasses import replace
from pathlib import Path
from typing import Annotated, Any

import httpx
import typer

from dark_factory import cli_team, i18n
from dark_factory.admin.factories import admin_token_path, create_factory, resolve_factory, token_admin
from dark_factory.admin.service import AdminService, InvalidManagement
from dark_factory.catalog.roles import Catalog, RoleNotFound
from dark_factory.cli_knowledge import knowledge_app
from dark_factory.domain.models import Priority, Provider, RoleCatalog
from dark_factory.git_svc.worktrees import Worktrees
from dark_factory.i18n import t
from dark_factory.providers.base import AGENT_VARIABLE
from dark_factory.providers.isolation import (
    IsolationLevel,
    IsolationUnavailable,
    check_sandbox_available,
    effective_level,
    require,
)
from dark_factory.store import registry
from dark_factory.store.factory_store import FactoryStore, NotFound, now
from dark_factory.store.migration import open_factory

app = typer.Typer(
    help=t("Dark Factory: a factory of AI coding agents with a hierarchy, worktrees and git."), no_args_is_help=True
)
factory_app = typer.Typer(help=t("Create and list factories."), no_args_is_help=True)
agent_app = typer.Typer(help=t("Manage agents."), no_args_is_help=True)
role_app = typer.Typer(help=t("View and edit roles."), no_args_is_help=True)
app.add_typer(factory_app, name="factory")
app.add_typer(agent_app, name="agent")
app.add_typer(role_app, name="role")
app.add_typer(knowledge_app, name="knowledge")
app.add_typer(cli_team.skill_app, name="skill")
app.add_typer(cli_team.mcp_app, name="mcp")
role_app.add_typer(cli_team.role_template_app, name="template")
role_app.command("templates", help=t("Ready-made roles you can start a new one from (role new --template)."))(
    cli_team.role_templates
)
role_app.command("new", help=t("Creates a role in the factory (roles/<name>.md), blank or from a template."))(
    cli_team.role_new
)
role_app.command("import", help=t("Copies a role file (e.g. a Claude Code subagent .md) into the factory."))(
    cli_team.role_import
)
role_app.command("delete", help=t("Deletes a role of the factory; the agents using it take --replace-with."))(
    cli_team.role_delete
)
agent_app.command(
    "remove",
    help=t(
        "Removes an agent from the factory (session, worktree and files; the name stays in the "
        "history). Refused\n"
        "while it has open work or reports."
    ),
)(cli_team.agent_remove)
app.command(
    "found",
    help=t(
        "Subagents, skills and MCP servers that already exist in Claude Code, Cursor, OpenCode and "
        "Antigravity on\n"
        "this machine (and in the target repository). Bring one in with `dark-factory import`."
    ),
)(cli_team.found)
app.command(
    "assistant",
    help=t("Shows or sets the CLI that answers you in the panel's Chat, with its model and permission mode."),
)(cli_team.assistant)
app.command("import", help=t("Copies something found on this machine into the factory, which then owns it."))(
    cli_team.import_
)
app.command("supervisor", help=t("Sets who receives the requests and coordinates the team."))(cli_team.supervisor)

FactoryOption = Annotated[
    str | None, typer.Option("--factory", "-f", help=t("Registered name or folder of the factory."))
]


def _factory(ref: str | None) -> FactoryStore:
    try:
        return resolve_factory(ref)
    except LookupError as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(1) from exc


def _agent_uuid(store: FactoryStore, ref: str) -> str:
    for p in store.list_agents():
        if ref.lower() in (p.uuid.lower(), p.name.lower()):
            return p.uuid
    typer.secho(t("agent '{ref}' does not exist", ref=ref), fg="red", err=True)
    raise typer.Exit(1)


def _url_base(port: int | None) -> str:
    return f"http://127.0.0.1:{port or registry.load().ui_port}"


# ---------------------------------------------------------------- agent guard
FORBIDDEN_IN_SESSION = {"serve", "init", "stop", "new"}


def _refuse_inside_agent(ctx: typer.Context) -> None:
    """An agent cannot start, create or stop factories: only the owner does that."""
    if os.environ.get(AGENT_VARIABLE) and ctx.invoked_subcommand in FORBIDDEN_IN_SESSION:
        typer.echo(
            t(
                "{command} {subcommand} cannot run inside an agent session.",
                command=ctx.command_path,
                subcommand=ctx.invoked_subcommand,
            ),
            err=True,
        )
        raise typer.Exit(2)


@app.callback()
def principal(ctx: typer.Context) -> None:
    """Dark Factory: a local factory of AI coding agents."""
    _refuse_inside_agent(ctx)


@factory_app.callback(help=t("Create and list factories."))
def factories(ctx: typer.Context) -> None:
    """Create and list factories."""
    _refuse_inside_agent(ctx)


# ---------------------------------------------------------------- setup
@app.command(help=t("Prepares DARK_FACTORY_HOME (factory registry and admin MCP token)."))
def init() -> None:
    """Prepares DARK_FACTORY_HOME (factory registry and admin MCP token)."""
    home = registry.home()
    home.mkdir(parents=True, exist_ok=True)
    if not (home / "FACTORIES.md").exists():
        registry.save(registry.Registry())
    token_admin()
    typer.echo(
        t(
            "Ready: {home}\nNext step: dark-factory factory new <folder> --name <name> --repo <url-or-path>",
            home=home,
        )
    )


@factory_app.command(
    "new",
    help=t(
        "Creates a factory: a folder with its own git and a clone of the target. It starts clean "
        "(no agents, no roles)\n"
        "unless --team names a ready-made team."
    ),
)
def factory_new(
    folder: Path,
    name: Annotated[str, typer.Option(help=t("Factory name."))],
    repo: Annotated[str, typer.Option(help=t("URL or path of the target repository."))],
    branch: Annotated[str, typer.Option(help=t("Base branch of the target."))] = "main",
    catalog: Annotated[
        list[str] | None, typer.Option(help=t("provider:folder of roles, e.g. claude:~/.claude/agents"))
    ] = None,
    budget: Annotated[
        float | None, typer.Option(help=t("Budget in US$ (the factory pauses when it is reached)."))
    ] = None,
    checks: Annotated[
        str | None,
        typer.Option(help=t('Command that must pass before integrating and merging, e.g. "uv run pytest -q".')),
    ] = None,
    team: Annotated[
        str | None,
        typer.Option(help=t("Team template: feature, bugfix or refactor (see dark-factory factory teams).")),
    ] = None,
    language: Annotated[
        str | None, typer.Option(help=t("Language the agents write in, e.g. en, pt-BR (default: the system's)."))
    ] = None,
) -> None:
    """Creates a factory: a folder with its own git and a clone of the target. It starts clean (no agents, no roles)
    unless --team names a ready-made team."""
    from dark_factory.admin.quickstart import system_language

    catalogs = []
    for item in catalog or []:
        provider, _, path = item.partition(":")
        catalogs.append(RoleCatalog(Provider(provider), path))
    try:
        store = asyncio.run(
            create_factory(
                folder, name, repo, branch, tuple(catalogs), budget, checks, team, language or system_language()
            )
        )
    except (FileExistsError, OSError, RuntimeError, ValueError, InvalidManagement) as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(1) from exc
    typer.echo(
        t(
            "Factory '{name}' created in {root}\nStart it with: dark-factory serve --factory {root}",
            name=name,
            root=store.root,
        )
    )


@app.command(help=t("Guided first run: asks the minimum, detects the checks and creates a factory ready for requests."))
def quickstart(
    repo: Annotated[str | None, typer.Option(help=t("URL or path of the target repository."))] = None,
    name: Annotated[str | None, typer.Option(help=t("Factory name."))] = None,
    folder: Annotated[Path | None, typer.Option(help=t("Where to create the factory."))] = None,
    team: Annotated[str | None, typer.Option(help=t("Team template: feature, bugfix or refactor."))] = None,
    checks: Annotated[str | None, typer.Option(help=t("Test command that must pass."))] = None,
    budget: Annotated[float | None, typer.Option(help=t("Budget in US$."))] = None,
    isolation: Annotated[str | None, typer.Option(help=t("none, rules or sandbox."))] = None,
    language: Annotated[
        str | None, typer.Option(help=t("Language the agents write in, e.g. en, pt-BR (default: the system's)."))
    ] = None,
    connect_to: Annotated[
        str | None,
        typer.Option("--connect", help=t("claude, cursor or none: where to install the skills and the MCP.")),
    ] = None,
    sample_request: Annotated[
        bool | None, typer.Option("--sample-request/--no-sample-request", help=t("Submits a sample request."))
    ] = None,
    yes: Annotated[
        bool, typer.Option("--yes", help=t("Accepts the default for everything not given as an option."))
    ] = False,
    detect: Annotated[bool, typer.Option("--detect", help=t("Only shows what was detected; creates nothing."))] = False,
    as_json: Annotated[bool, typer.Option("--json", help=t("With --detect, prints JSON."))] = False,
) -> None:
    """Guided first run: asks the minimum, detects the checks and creates a factory ready for requests."""
    from dark_factory.admin import quickstart as qs

    if detect:
        data = qs.detect(repo)
        if as_json:
            typer.echo(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            for key, value in data.items():
                typer.echo(f"{key}: {value}")
        return

    def choose(datum: Any, question: str, default: Any, **kw: Any) -> Any:
        if datum is not None:
            return datum
        if yes:
            return default
        return typer.prompt(question, default=default, **kw)

    repo_default = str(Path.cwd()) if (Path.cwd() / ".git").exists() else None
    repo = choose(repo, t("Target repository (URL or path)"), repo_default)
    if not repo:
        typer.secho(t("Give the target repository with --repo."), fg="red", err=True)
        raise typer.Exit(1)
    detected = qs.detect(repo)
    detected_checks = detected["checks"]
    if detected_checks and checks is None and not yes:
        typer.echo(t("Test commands detected: {commands}", commands=", ".join(detected_checks)))
    name = choose(name, t("Factory name"), qs.repo_name(repo))
    plan = qs.Plan(
        repo=repo,
        name=name,
        folder=Path(choose(folder, t("Factory folder"), str(qs.default_folder(name)))).expanduser(),
        team=choose(
            team,
            t("Team template (feature, bugfix, refactor; empty: start clean and build your own team)"),
            qs.DEFAULT_TEAM,
        ),
        checks=choose(checks, t("Test command (empty: no checks)"), detected_checks[0] if detected_checks else "")
        or None,
        budget=choose(budget, t("Budget in US$"), qs.DEFAULT_BUDGET, type=float) or None,
        isolation=choose(isolation, t("Isolation (none, rules, sandbox)"), "rules"),
        language=choose(language, t("Language the agents write in"), detected["defaults"]["language"]),
        connect=choose(connect_to, t("Connect to which tool (claude, cursor, none)"), detected["defaults"]["connect"]),
        sample_request=False,
    )
    if plan.team:
        plan = replace(
            plan, sample_request=bool(choose(sample_request, t("Submit a sample request?"), True, type=bool))
        )
    if plan.connect not in ("claude", "cursor", "none"):
        typer.secho(t("--connect accepts claude, cursor or none."), fg="red", err=True)
        raise typer.Exit(1)
    typer.echo(
        t(
            "\nCreating '{name}' in {folder}\n  target: {repo}\n  team: {team}\n  checks: {checks}"
            "\n  budget: {budget}\n  isolation: {isolation}\n  language: {language}",
            name=plan.name,
            folder=plan.folder,
            repo=plan.repo,
            team=plan.team or t("none (clean factory)"),
            checks=plan.checks or t("detect in the clone"),
            budget=t("no budget") if plan.budget is None else f"US$ {plan.budget:g}",
            isolation=plan.isolation,
            language=plan.language,
        )
    )
    try:
        store = asyncio.run(qs.run(plan))
    except (FileExistsError, OSError, RuntimeError, ValueError, InvalidManagement) as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(1) from exc
    f = store.load_factory()
    typer.echo(
        t(
            "✓ factory created; checks: {checks}",
            checks=f.checks.command if f.checks else t("none (set checks in FACTORY.md)"),
        )
    )
    if plan.connect != "none":
        connect(plan.connect, project=None, port=None, no_mcp=False)
    with contextlib.suppress(typer.Exit):
        doctor(factory=str(store.root))
    if plan.sample_request:
        typer.echo(t("✓ sample request submitted; the Supervisor gets it when the factory starts"))
    typer.echo(t("\nStart the factory with: dark-factory serve -f {root}", root=store.root))


@factory_app.command("teams", help=t("Ready-made team templates for --team."))
def factory_teams() -> None:
    """Ready-made team templates for --team."""
    from dark_factory.admin.team_templates import list_teams

    for m in list_teams():
        team = ", ".join(f"{p['name']} ({p['title']})" for p in m.agents)
        typer.echo(f"{m.name}: {m.description}\n  {team}")


@factory_app.command("list", help=t("Factories registered on this machine."))
def factory_list() -> None:
    """Factories registered on this machine."""
    for root in registry.load().factories:
        if (root / "FACTORY.md").exists():
            f = open_factory(root).load_factory()
            typer.echo(f"{f.name}\t{root}\t{f.target_repo}")


@app.command(help=t("Starts the factory: orchestrator, UI, API, factory MCP and admin MCP on 127.0.0.1."))
def serve(
    factory: FactoryOption = None, port: Annotated[int | None, typer.Option(help=t("Local port."))] = None
) -> None:
    """Starts the factory: orchestrator, UI, API, factory MCP and admin MCP on 127.0.0.1."""
    import uvicorn

    from dark_factory.admin.mcp_admin import create_admin_mcp
    from dark_factory.api.app import with_mcp
    from dark_factory.host_svc import choose_host
    from dark_factory.mcp_server.server import create_mcp_server
    from dark_factory.orchestrator.processes import ServeRecord, close_orphan_sessions
    from dark_factory.orchestrator.runtime import Orchestrator
    from dark_factory.orchestrator.spec_flow import SpecFlow
    from dark_factory.providers import create_adapter

    store = _factory(factory)
    port = port or registry.load().ui_port
    record = ServeRecord(store.runtime)
    if (active := record.active()) is not None:
        typer.echo(
            t(
                "This factory is already running (pid {pid}, port {port}). Use dark-factory stop.",
                pid=active.pid,
                port=active.port,
            ),
            err=True,
        )
        raise typer.Exit(1)
    if orphans := close_orphan_sessions(store.runtime):
        typer.echo(t("Closed {count} sessions left over from a previous serve.", count=len(orphans)))
    level = IsolationLevel(store.load_committed_factory().isolation)
    team = [p for p in store.list_agents() if p.active]
    raised = [p for p in team if effective_level(level, p.provider.value) is IsolationLevel.SANDBOX]
    try:
        require(level)
        if raised and level is not IsolationLevel.SANDBOX:
            require(IsolationLevel.SANDBOX)
    except IsolationUnavailable as exc:
        names = ", ".join(f"{p.name} ({p.provider.value})" for p in raised)
        why = (
            t(" (needed by {names}: the provider's rules cannot confine it)", names=names)
            if level is not IsolationLevel.SANDBOX
            else ""
        )
        typer.secho(f"{exc}{why}", fg="red", err=True)
        raise typer.Exit(1) from exc
    if downgraded := [
        f"{p.name} ({p.provider.value})"
        for p in team
        if effective_level(level, p.provider.value) is IsolationLevel.RULES and level is IsolationLevel.SANDBOX
    ]:
        typer.secho(
            t(
                "Warning: {names} run at level 'rules', not '{level}': the provider has no sandbox "
                "of its own, and an allowed shell command can still read outside the folder. See docs/ISOLATION.md.",
                names=", ".join(downgraded),
                level=level.value,
            ),
            fg="yellow",
            err=True,
        )
    if (store.root / "repo" / "HEAD").exists() and (moved := asyncio.run(Worktrees(store.root).migrate_layout())):
        typer.echo(t("{count} worktree(s) moved to the per-agent layout (worktrees/<agent>/<spec>).", count=moved))
    orch = Orchestrator.build(
        store,
        f"http://127.0.0.1:{port}/mcp",
        lambda p: create_adapter(p.provider),
        lambda o: SpecFlow(
            o.store, o.worktrees, choose_host(o.store.load_factory()), o.mailbox, o.events, o.integration
        ),
    )
    admin_token = token_admin()
    asgi = with_mcp(
        orch, create_mcp_server(orch.tools, orch.tokens), create_admin_mcp(orch, admin_token), admin_token=admin_token
    )
    typer.echo(f"Dark Factory · {store.load_factory().name} → http://127.0.0.1:{port}")
    # live sessions keep connections to the MCP open; without a deadline, shutdown would wait for them forever
    record.register(port)
    try:
        uvicorn.run(asgi, host="127.0.0.1", port=port, log_level="warning", timeout_graceful_shutdown=5)
    finally:
        record.remove()
        close_orphan_sessions(store.runtime)


@app.command(
    help=t(
        "Factory overview: state, team, open specs and requests. Works with the factory stopped.\n"
        "Without -f and with several factories registered, shows the table of all of them (like "
        "--factories)."
    )
)
def status(
    factory: FactoryOption = None,
    all_items: Annotated[bool, typer.Option("--all", help=t("Includes merged specs."))] = False,
    spec: Annotated[str | None, typer.Option(help=t("Shows the tasks of a spec (e.g. SPEC-003)."))] = None,
    line: Annotated[bool, typer.Option("--timeline", help=t("With --spec, also shows the timeline."))] = False,
    factories: Annotated[
        bool, typer.Option("--factories", help=t("One line per factory on this machine, with the total."))
    ] = False,
) -> None:
    """Factory overview: state, team, open specs and requests. Works with the factory stopped.
    Without -f and with several factories registered, shows the table of all of them (like --factories)."""
    from dark_factory.admin.dashboard import set_summary, table
    from dark_factory.admin.overview import Live, overview, spec_detail, timeline
    from dark_factory.admin.routing import registered
    from dark_factory.orchestrator.processes import ServeRecord

    if factories or (factory is None and not spec and len(registered()) > 1):
        typer.echo(table(set_summary()))
        return
    store = _factory(factory)
    if spec:
        try:
            typer.echo(spec_detail(store, spec.upper()))
            if line:
                typer.echo("\n" + timeline(store, spec.upper()))
        except NotFound:
            typer.secho(t("Spec {spec} does not exist.", spec=spec), fg="red", err=True)
            raise typer.Exit(1) from None
        return
    live = None
    if (active := ServeRecord(store.runtime).active()) is not None:
        try:
            r = httpx.get(f"http://127.0.0.1:{active.port}/api/factory", timeout=5).json()
            agents = httpx.get(f"http://127.0.0.1:{active.port}/api/agents", timeout=5).json()
            live = Live(r["paused"], r["reason"], r["total_cost_usd"], {p["uuid"]: p["state"] for p in agents})
        except (httpx.HTTPError, KeyError, ValueError):
            live = None
    typer.echo(overview(store, live, all_items))


@app.command(
    help=t(
        "Metrics by agent, model and provider: completed, returns, approvals, cost and time per "
        "task.\n"
        "Reads the factory files; works with the factory stopped."
    )
)
def metrics(
    factory: FactoryOption = None,
    since: Annotated[
        str | None, typer.Option(help=t("Window: 7d, 24h or 30m. Without it, since the beginning."))
    ] = None,
) -> None:
    """Metrics by agent, model and provider: completed, returns, approvals, cost and time per task.
    Reads the factory files; works with the factory stopped."""
    from dark_factory.telemetry.metrics import Metrics, interval, report

    store = _factory(factory)
    try:
        cut_off = interval(since)
    except ValueError as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(2) from None
    typer.echo(report(Metrics(store.runtime, store.list_agents()).compute(cut_off)))


@app.command(
    "report",
    help=t(
        "Delivery report for the period, in Markdown: delivered specs (by merge date), PRs, "
        "first-review approval,\n"
        "median request → merge, cost, where spec time goes and the table of specs. Reads the "
        "factory files; works with\n"
        "the factory stopped. For everything, use --period all."
    ),
)
def delivery_report(
    factory: FactoryOption = None,
    period: Annotated[str | None, typer.Option(help=t("7d, 30d, 90d, a date (YYYY-MM-DD) or 'all'."))] = "30d",
    until: Annotated[str | None, typer.Option(help=t("End of the period (YYYY-MM-DD). Without it, now."))] = None,
    as_json: Annotated[bool, typer.Option("--json", help=t("Prints JSON (the API shape)."))] = False,
    as_csv: Annotated[bool, typer.Option("--csv", help=t("Prints CSV: one line per delivered spec."))] = False,
) -> None:
    """Delivery report for the period, in Markdown: delivered specs (by merge date), PRs, first-review approval,
    median request → merge, cost, where spec time goes and the table of specs. Reads the factory files; works with
    the factory stopped. For everything, use --period all."""
    from dark_factory.admin.report import period_of, read_report, report_csv, report_markdown

    store = _factory(factory)
    try:
        window = period_of(None if period in (None, "", "all") else period, until, now())
    except ValueError as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(2) from None
    data = read_report(store, window, now())
    if as_json:
        typer.echo(json.dumps(data, ensure_ascii=False, indent=2))
    elif as_csv:
        typer.echo(report_csv(data), nl=False)
    else:
        typer.echo(report_markdown(data, store.load_factory().name), nl=False)


@app.command(
    help=t(
        "Task board of the open specs: To do, In progress, Blocked and Done, with time in the "
        "column and what is\n"
        "stalled. With serve running, also shows the running checks; otherwise it reads the files."
    )
)
def board(
    factory: FactoryOption = None,
    in_progress_only: Annotated[bool, typer.Option("--in-progress", help=t("Only the In progress column."))] = False,
    as_json: Annotated[bool, typer.Option("--json", help=t("Prints JSON (the same shape as GET /api/board)."))] = False,
) -> None:
    """Task board of the open specs: To do, In progress, Blocked and Done, with time in the column and what is
    stalled. With serve running, also shows the running checks; otherwise it reads the files."""
    from dark_factory.admin.board import board_text, read_board
    from dark_factory.orchestrator.processes import ServeRecord

    store = _factory(factory)
    data: dict[str, Any] | None = None
    if (active := ServeRecord(store.runtime).active()) is not None:
        try:
            answer = httpx.get(f"http://127.0.0.1:{active.port}/api/board", timeout=5)
            answer.raise_for_status()  # an old serve without /api/board falls back to reading the files
            data = answer.json()
        except (httpx.HTTPError, ValueError):
            data = None
    if data is None:
        data = read_board(store, {}, now()).as_dict()
    typer.echo(json.dumps(data, ensure_ascii=False, indent=2) if as_json else board_text(data, in_progress_only))


@app.command(
    help=t("Owner approval mode: approves the spec's merge or rejects it with reasons. Needs the factory running.")
)
def approve(
    spec: Annotated[str, typer.Argument(help=t("Spec awaiting the owner, e.g. SPEC-003."))],
    factory: FactoryOption = None,
    reject: Annotated[
        list[str] | None, typer.Option("--reject", help=t("Rejects with this reason (repeat for several)."))
    ] = None,
) -> None:
    """Owner approval mode: approves the spec's merge or rejects it with reasons. Needs the factory running."""
    from dark_factory.orchestrator.processes import ServeRecord

    store = _factory(factory)
    if (active := ServeRecord(store.runtime).active()) is None:
        typer.secho(t("The factory must be running (dark-factory serve)."), fg="red", err=True)
        raise typer.Exit(1)
    body = {"approve": not reject, "reasons": reject or []}
    r = httpx.post(f"http://127.0.0.1:{active.port}/api/specs/{spec}/approval", json=body, timeout=120)
    if r.status_code != 200:
        typer.secho(r.json().get("detail", r.text), fg="red", err=True)
        raise typer.Exit(1)
    data = r.json()
    extra = t(" · fix tasks: {tasks}", tasks=", ".join(data["tasks"])) if data["tasks"] else ""
    typer.echo(f"{spec.upper()}: {data['status']}{extra}")


@app.command(help=t('The agents\' questions for you. Answer one with dark-factory answer Q-001 "...".'))
def questions(
    factory: FactoryOption = None,
    all_questions: Annotated[bool, typer.Option("--all", help=t("Also the answered ones."))] = False,
) -> None:
    """The agents' questions for you. Answer one with dark-factory answer Q-001 "..."."""
    store = _factory(factory)
    names = {a.uuid: a.name for a in store.list_agents()}
    found = [q for q in store.list_questions() if q.open or all_questions]
    if not found:
        typer.echo(t("No open questions.") if not all_questions else t("No questions."))
    for q in found:
        about = f" · {q.spec}" if q.spec else ""
        typer.echo(f"{q.id} · {names.get(q.agent, q.agent)}{about} · {q.created_at:%Y-%m-%d %H:%M}\n  {q.text}")
        if q.answer is not None:
            typer.echo(f"  → {q.answer}")


@app.command(
    help=t(
        "Answers an agent's question; the answer reaches it as a message from you. With the factory "
        "stopped, it is\n"
        "delivered on the next serve."
    )
)
def answer(
    question: Annotated[str, typer.Argument(help=t("The question, e.g. Q-001."))],
    text: Annotated[str, typer.Argument(help=t("Your answer."))],
    factory: FactoryOption = None,
) -> None:
    """Answers an agent's question; the answer reaches it as a message from you. With the factory stopped, it is
    delivered on the next serve."""
    from dark_factory.admin.questions import QuestionClosed, Questions
    from dark_factory.orchestrator.mailbox import Mailbox
    from dark_factory.orchestrator.processes import ServeRecord

    store = _factory(factory)
    if (active := ServeRecord(store.runtime).active()) is not None:
        r = httpx.post(
            f"http://127.0.0.1:{active.port}/api/questions/{question}/answer", json={"text": text}, timeout=30
        )
        if r.status_code != 200:
            typer.secho(r.json().get("detail", r.text), fg="red", err=True)
            raise typer.Exit(1)
        typer.echo(
            t(
                "{id} answered; the answer went to {agent}.",
                id=r.json()["id"],
                agent=r.json()["agent_name"],
            )
        )
        return
    try:
        q = Questions(store, Mailbox(store.runtime)).answer(question, text)
    except (NotFound, QuestionClosed) as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(1) from exc
    typer.echo(
        t(
            "{id} answered; {agent} gets it when the factory starts.",
            id=q.id,
            agent=store.get_agent(q.agent).name,
        )
    )


spec_app = typer.Typer(help=t("Operate specs."), no_args_is_help=True)
app.add_typer(spec_app, name="spec")


@spec_app.command(
    "raise-budget",
    help=t(
        "Adds to the spec's budget; once under the new budget, it moves again. With the factory "
        "running, goes through\n"
        "the API."
    ),
)
def spec_raise_budget(
    spec: Annotated[str, typer.Argument(help=t("Spec blocked by its budget, e.g. SPEC-003."))],
    amount: Annotated[float, typer.Option("--amount", help=t("How much to add to the spec's budget, in US$."))],
    factory: FactoryOption = None,
) -> None:
    """Adds to the spec's budget; once under the new budget, it moves again. With the factory running, goes through
    the API."""
    from dark_factory.orchestrator.budget import Budget, InvalidBudget
    from dark_factory.orchestrator.events import EventBus
    from dark_factory.orchestrator.mailbox import Mailbox
    from dark_factory.orchestrator.processes import ServeRecord
    from dark_factory.telemetry.index import Telemetry

    store = _factory(factory)
    spec = spec.upper()
    if (active := ServeRecord(store.runtime).active()) is not None:
        r = httpx.post(
            f"http://127.0.0.1:{active.port}/api/specs/{spec}/raise-budget", json={"more_usd": amount}, timeout=30
        )
        if r.status_code != 200:
            typer.secho(r.json().get("detail", r.text), fg="red", err=True)
            raise typer.Exit(1)
        limit_usd, blocked = r.json()["budget_usd"], r.json()["budget_blocked"]
    else:
        budget = Budget(store, Telemetry.load(store.runtime), Mailbox(store.runtime), EventBus())
        try:
            limit_usd = budget.raise_budget(spec, amount)
        except (InvalidBudget, NotFound) as exc:
            typer.secho(str(exc), fg="red", err=True)
            raise typer.Exit(1) from None
        blocked = store.get_spec(spec).budget_blocked
    situation = t("still blocked (spending is still over the budget)") if blocked else t("released")
    typer.echo(
        t("{spec}: budget now US$ {limit}; {situation}.", spec=spec, limit=f"{limit_usd:.2f}", situation=situation)
    )


@spec_app.command(
    "history",
    help=t(
        "Everything that happened in the spec: numbers, stages, tasks and commits (current and "
        "replaced ones, with the\n"
        "reason). Reads the factory files; works with the factory stopped and after the merge."
    ),
)
def spec_history(
    spec: Annotated[str, typer.Argument(help=t("Spec id, e.g. SPEC-012."))],
    factory: FactoryOption = None,
    as_json: Annotated[
        bool, typer.Option("--json", help=t("Prints JSON (the same shape as GET /api/specs/X/history)."))
    ] = False,
) -> None:
    """Everything that happened in the spec: numbers, stages, tasks and commits (current and replaced ones, with the
    reason). Reads the factory files; works with the factory stopped and after the merge."""
    from dark_factory.admin.history import history_text, read_history

    store = _factory(factory)
    try:
        data = read_history(store, spec.upper(), now())
    except NotFound:
        typer.secho(t("Spec {spec} does not exist.", spec=spec), fg="red", err=True)
        raise typer.Exit(1) from None
    typer.echo(json.dumps(data, ensure_ascii=False, indent=2) if as_json else history_text(data))


@app.command(
    help=t("Read-only dashboard of every factory on this machine: state, specs, what awaits the owner and spending.")
)
def dashboard(port: Annotated[int, typer.Option(help=t("Local port of the dashboard."))] = 7799) -> None:
    """Read-only dashboard of every factory on this machine: state, specs, what awaits the owner and spending."""
    import uvicorn

    from dark_factory.admin.dashboard import create_dashboard_app

    typer.echo(t("Dashboard at http://127.0.0.1:{port} (Ctrl+C to quit)", port=port))
    uvicorn.run(create_dashboard_app(), host="127.0.0.1", port=port, log_level="warning")


@app.command(
    help=t("Moves a factory from the 0.6 format (Portuguese names) to the 0.7 format. Opening a factory does it too.")
)
def migrate(
    factory: FactoryOption = None,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help=t("Lists what would change, without changing it."))
    ] = False,
) -> None:
    """Moves a factory from the 0.6 format (Portuguese names) to the 0.7 format. Opening a factory does it too."""
    from dark_factory.admin.factories import factory_root
    from dark_factory.store.migration import MigrationError
    from dark_factory.store.migration import migrate as run_migration

    try:
        report = run_migration(factory_root(factory), dry_run=dry_run)
    except (LookupError, MigrationError) as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(1) from exc
    if not report.changed:
        typer.echo(t("Nothing to migrate: the factory is already in the 0.7 format."))
        return
    for line in report.moved + [t("rewrite {file}", file=f) for f in report.rewritten]:
        typer.echo(f"  {line}")
    for folder in report.connections:
        typer.echo(t("  reinstall skills and commands in {folder}", folder=folder))
    for notice in report.notices:
        typer.secho(f"  ! {notice}", fg="yellow")
    typer.echo(t("Dry run: nothing changed.") if dry_run else t("✓ migrated (commit: migrate to 0.7 format)"))


@app.command(
    "notify-test",
    help=t("Sends a sample notice to each notification destination of the factory and reports what happened to each."),
)
def notify_test(factory: FactoryOption = None) -> None:
    """Sends a sample notice to each notification destination of the factory and reports what happened to each."""
    from dark_factory.notify.notifier import Notice, send

    store = _factory(factory)
    f = store.load_factory()
    if not f.notifications:
        typer.echo(t("No destinations under notifications in FACTORY.md."))
        raise typer.Exit(1)
    notice = Notice("test", f"[{f.name}] Notification test", "If you are reading this, the destination works.")
    failed = False
    for destination in f.notifications:
        reason = asyncio.run(send(destination, notice))
        failed = failed or reason is not None
        typer.echo(
            f"{'✓' if reason is None else '✗'} {destination.kind} ({destination.url_env})"
            f"{': ' + reason if reason else ''}"
        )
    raise typer.Exit(1 if failed else 0)


@app.command(help=t("Stops this factory's serve (SIGTERM, then SIGKILL after 15 s) and closes any leftover sessions."))
def stop(factory: FactoryOption = None) -> None:
    """Stops this factory's serve (SIGTERM, then SIGKILL after 15 s) and closes any leftover sessions."""
    from dark_factory.orchestrator.processes import ServeRecord, close_orphan_sessions

    store = _factory(factory)
    stopped = ServeRecord(store.runtime).stop()
    orphans = close_orphan_sessions(store.runtime)
    if not stopped and not orphans:
        typer.echo(t("The factory is not running."))
        return
    typer.echo(t("Factory stopped.") + (t(" {count} orphan sessions closed.", count=len(orphans)) if orphans else ""))


PROVIDER_BY_CLI = {
    "claude": "claude",
    "cursor (agent)": "cursor",
    "opencode": "opencode",
    "antigravity (agy)": "antigravity",
}
CODE_VERSIONS = {"claude": "2.1", "cursor": "2026.12", "opencode": "1.17", "antigravity": "1.6"}
"""Versions the adapters were written against; they apply until `check-providers` runs on the machine."""


def _major_minor(text: str) -> str | None:
    found = re.search(r"\d+\.\d+", text)
    return found.group(0) if found else None


def version_notice(name: str, output: str) -> str | None:
    """The CLIs' stream format changes between versions; warns when the installed one differs from the validated one
    (the one saved by `check-providers` on this machine or, without it, the one in the code)."""
    from dark_factory.providers.contract import read_validated

    provider = PROVIDER_BY_CLI.get(name)
    found = _major_minor(output)
    if provider is None or found is None:
        return None
    verified = read_validated().get(provider, {}).get("version")
    reference = _major_minor(verified) if verified else CODE_VERSIONS[provider]
    if found == reference:
        return None
    source = t("on this machine") if verified else t("in the code")
    return t(
        "! {name}: validated with {reference}.x ({source}); with {found} the stream format may have changed. "
        "Run dark-factory check-providers",
        name=name,
        reference=reference,
        source=source,
        found=found,
    )


@app.command(
    "check-providers",
    help=t(
        "Runs a minimal real turn on each installed provider CLI, resumes the session and checks "
        "the stream and the\n"
        "cost. Spends a few cents per provider. The version that passes is saved and becomes the "
        "one doctor compares."
    ),
)
def check_providers(
    provider: Annotated[
        str | None, typer.Option(help=t("claude, cursor, opencode or antigravity; without it, every installed one."))
    ] = None,
) -> None:
    """Runs a minimal real turn on each installed provider CLI, resumes the session and checks the stream and the
    cost. Spends a few cents per provider. The version that passes is saved and becomes the one doctor compares."""
    import tempfile

    from dark_factory.providers.contract import DEFAULT_BINARY, check, write_validated

    targets = [Provider(provider)] if provider else list(Provider)
    failed = False
    for p in targets:
        if not shutil.which(DEFAULT_BINARY[p]):
            typer.echo(t("· {provider}: {binary} not installed, skipped", provider=p.value, binary=DEFAULT_BINARY[p]))
            continue
        with tempfile.TemporaryDirectory(prefix="df-check-") as folder:
            v = asyncio.run(check(p, Path(folder)))
        if v.ok:
            write_validated(v)
            cost = f"US$ {v.cost_usd:.4f}" if v.cost_usd else t("cost not reported by the CLI")
            typer.echo(
                t(
                    "✓ {provider} {version}: stream and resume ok, {cost}",
                    provider=p.value,
                    version=v.version,
                    cost=cost,
                )
            )
            continue
        failed = True
        typer.echo(t("✗ {provider} {version}:", provider=p.value, version=v.version))
        for problem in v.problems:
            typer.echo(f"  - {problem}")
    raise typer.Exit(1 if failed else 0)


@app.command(
    help=t("Checks dependencies (git, claude, cursor, opencode, agy, gh, az) and the health of the factories.")
)
def doctor(factory: FactoryOption = None) -> None:
    """Checks dependencies (git, claude, cursor, opencode, agy, gh, az) and the health of the factories."""
    ok = True
    for name, args, required in (
        ("git", ["git", "--version"], True),
        ("claude", ["claude", "--version"], True),
        ("cursor (agent)", ["agent", "--version"], False),
        ("opencode", ["opencode", "--version"], False),
        ("antigravity (agy)", ["agy", "--version"], False),
        ("gh", ["gh", "--version"], False),
        ("az", ["az", "version", "--output", "tsv"], False),
    ):
        binary = shutil.which(args[0])
        if not binary:
            typer.echo(
                t("{mark} {name}: not found", mark="✗", name=name)
                if required
                else t("{mark} {name}: not found (optional)", mark="·", name=name)
            )
            ok = ok and not required
            continue
        try:
            output = subprocess.run(args, capture_output=True, text=True, timeout=20).stdout.strip().splitlines()
        except (OSError, subprocess.SubprocessError):
            typer.echo(
                t(
                    "{mark} {name}: {binary} did not answer {command}",
                    mark="✗" if required else "·",
                    name=name,
                    binary=binary,
                    command=" ".join(args[1:]),
                )
            )
            ok = ok and not required
            continue
        typer.echo(f"✓ {name}: {output[0] if output else binary}")
        notice = version_notice(name, output[0] if output else "")
        if notice:
            typer.echo(notice)
    typer.echo(
        t(
            "{mark} admin token ({path})",
            mark="✓" if admin_token_path().exists() else "✗",
            path=admin_token_path(),
        )
    )
    sandbox = check_sandbox_available()
    typer.echo(
        t(
            "{mark} system sandbox: {state}",
            mark="✓" if sandbox is None else "·",
            state=sandbox or t("available"),
        )
    )
    stores = [_factory(factory)] if factory else [open_factory(p) for p in registry.load().factories]
    for store in stores:
        if not (store.root / "FACTORY.md").exists():
            typer.echo(t("✗ registered factory is missing: {root}", root=store.root))
            ok = False
            continue
        f = store.load_factory()
        problems = [
            m
            for m, failed in (
                (t("no clone of the target (repo/)"), not (store.root / "repo" / "HEAD").exists()),
                (
                    t("no agents: build the team (Roles, Skills, MCPs and Team tabs, or /df-team)"),
                    not store.list_agents(),
                ),
            )
            if failed
        ]
        typer.echo(
            t(
                "{mark} {name}: {state}",
                mark="✓" if not problems else "✗",
                name=f.name,
                state=", ".join(problems) or t("ok"),
            )
        )
        if not f.supervisor:
            typer.echo(
                t("· {name}: no Supervisor; each request names who takes it (the chat assistant does)", name=f.name)
            )
        if not f.code_reviewers:
            typer.echo(t("· {name}: no code reviewer; tasks are integrated after the checks only", name=f.name))
        if not f.reviewers:
            typer.echo(t("· {name}: no PR reviewer; you approve every merge", name=f.name))
        seen: dict[str, int] = {}
        for p in store.list_agents():
            seen[p.name.casefold()] = seen.get(p.name.casefold(), 0) + 1
        for repeated in sorted(n for n, count in seen.items() if count > 1):
            typer.echo(
                t(
                    "! {name}: more than one agent named '{repeated}'; rename them (names are unique now)",
                    name=f.name,
                    repeated=repeated,
                )
            )
        if f.checks is None:
            typer.echo(
                t(
                    "· {name}: no checks; integrations and merges are not verified (checks in FACTORY.md)",
                    name=f.name,
                )
            )
        level = IsolationLevel(f.isolation)
        typer.echo(
            t(
                "{mark} {name}: isolation {level}",
                mark="✓" if level is not IsolationLevel.NONE else "!",
                name=f.name,
                level=level.value,
            )
        )
        if level is IsolationLevel.SANDBOX and sandbox:
            typer.echo(
                t(
                    "✗ {name}: isolation 'sandbox' without a system sandbox; the factory will not start ({reason})",
                    name=f.name,
                    reason=sandbox,
                )
            )
            problems.append(t("sandbox unavailable"))
        for p in store.list_agents():
            effective = effective_level(level, p.provider.value)
            if p.active and effective is not level:
                typer.echo(
                    t(
                        "· {name}: {agent} ({provider}) runs at '{level}' (see docs/ISOLATION.md)",
                        name=f.name,
                        agent=p.name,
                        provider=p.provider.value,
                        level=effective.value,
                    )
                )
                if effective is IsolationLevel.SANDBOX and sandbox:
                    typer.echo(
                        t(
                            "✗ {name}: {agent} needs the system sandbox; the factory will not start ({reason})",
                            name=f.name,
                            agent=p.name,
                            reason=sandbox,
                        )
                    )
                    problems.append(t("sandbox unavailable"))
        if store.factory_changed_outside():
            typer.echo(
                t("! {name}: FACTORY.md has uncommitted changes; the factory uses the committed version", name=f.name)
            )
        ok = ok and not problems
    raise typer.Exit(0 if ok else 1)


# ---------------------------------------------------------------- requests
@app.command(
    help=t(
        "Submits a request. Without -f, it goes to the factory named in the text, the one for the "
        "current folder or\n"
        "the only one; when in doubt, it asks. A cited issue (#12, a GitHub or Azure DevOps URL) "
        "goes into the request,\n"
        "and the PR closes it."
    )
)
def request(
    title: Annotated[str, typer.Argument(help=t("The request in free text; the first line becomes the title."))],
    text: Annotated[str, typer.Option(help=t("Description, if the request is just the title."))] = "",
    file: Annotated[Path | None, typer.Option(help=t("Read the description from a file."))] = None,
    priority: Annotated[Priority, typer.Option(help=t("How urgent the request is."))] = Priority.NORMAL,
    factory: FactoryOption = None,
    new_project: Annotated[
        str | None,
        typer.Option("--new-project", help=t("First creates the repository and the factory with this name.")),
    ] = None,
    host: Annotated[str, typer.Option(help=t("With --new-project: local, github or azure."))] = "local",
    azure: Annotated[str | None, typer.Option(help=t("With --host azure: org/project."))] = None,
    project_folder: Annotated[
        Path | None,
        typer.Option("--project-folder", help=t("Where to create the repository (default: ~/projects/<name>).")),
    ] = None,
    team: Annotated[str, typer.Option(help=t("With --new-project: the factory's team template."))] = "feature",
    code_reviewer: Annotated[
        list[str] | None, typer.Option("--code-reviewer", help=t("'Name: focus' of a code reviewer (repeatable)."))
    ] = None,
    qa: Annotated[list[str] | None, typer.Option("--qa", help=t("'Name: focus' of a QA (repeatable)."))] = None,
    reviewer: Annotated[
        list[str] | None, typer.Option("--reviewer", help=t("'Name: focus' of a PR reviewer (repeatable)."))
    ] = None,
    no_qa: Annotated[bool, typer.Option("--no-qa", help=t("No QA agent for this request (a simple task)."))] = False,
    generic: Annotated[
        bool, typer.Option("--generic", help=t("Use the generic validator wherever none is named."))
    ] = False,
    to: Annotated[str | None, typer.Option("--to", help=t("Agent who takes it (default: the Supervisor)."))] = None,
    writer: Annotated[
        str | None, typer.Option("--writer", help=t("Spec writer who drafts the spec for --to; you start the draft."))
    ] = None,
) -> None:
    """Submits a request. Without -f, it goes to the factory named in the text, the one for the current folder or
    the only one; when in doubt, it asks. A cited issue (#12, a GitHub or Azure DevOps URL) goes into the request,
    and the PR closes it."""
    from dark_factory.admin.routing import AmbiguousFactory, resolve_destination
    from dark_factory.admin.validator_choice import RequestedValidators, parse_entries
    from dark_factory.host_svc import choose_host
    from dark_factory.host_svc.base import HostError, cited_issue

    description = file.read_text(encoding="utf-8") if file else text
    title = title.strip().splitlines()[0][:100] if title.strip() else "Request"
    body = description or title
    if new_project:
        store = _create_project(new_project, host, azure, project_folder, team)
    else:
        try:
            store = resolve_destination(f"{title}\n{description}", factory, Path.cwd())
        except AmbiguousFactory as exc:
            store = _ask_factory(exc.candidates)
        except LookupError as exc:
            typer.secho(str(exc), fg="red", err=True)
            raise typer.Exit(1) from exc
    number = cited_issue(f"{title}\n{description}")
    if number:
        try:
            issue = asyncio.run(choose_host(store.load_factory()).read_issue(number))
        except HostError as exc:
            typer.secho(
                t(
                    "Could not read issue {number} ({error}); the request goes on without a link.",
                    number=number,
                    error=exc,
                ),
                fg="yellow",
                err=True,
            )
            number = None
        else:
            if cited_issue(title) and len(title.split()) <= 2:  # the request was just the reference
                title = issue.title[:100] or title
            body = f"{body}\n\nIssue {number}: {issue.url}\n\n{issue.title}\n\n{issue.body}".strip()
    name = store.load_factory().name
    validators = RequestedValidators(
        tuple(parse_entries(code_reviewer or ())),
        tuple(parse_entries(qa or ())),
        tuple(parse_entries(reviewer or ())),
        no_qa,
        generic,
    )
    try:
        d = AdminService(store).submit_request(
            title,
            body,
            source="cli",
            priority=priority.value,
            issue=number,
            validators=validators,
            assignee=to,
            writer=writer,
        )
    except ValueError as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(1) from exc
    link_kind = t(" (issue {number} linked: the PR will close it)", number=number) if number else ""
    typer.echo(t("Request submitted to factory {name}{link}: {file}", name=name, link=link_kind, file=d.file))


def _ask_factory(candidates: list[FactoryStore]) -> FactoryStore:
    if not candidates:
        typer.secho(
            t("No factories registered. Create one with dark-factory quickstart, or use --new-project."),
            fg="red",
            err=True,
        )
        raise typer.Exit(1)
    typer.echo(t("More than one factory can take the request:"))
    for i, s in enumerate(candidates, 1):
        f = s.load_factory()
        typer.echo(f"  {i}. {f.name} ({f.target_repo})")
    try:
        choice: int = typer.prompt(t("Which one"), type=int)
    except typer.Abort:  # no terminal (e.g. called by an assistant): the caller asks and repeats with -f
        typer.secho(t("Repeat with -f <factory name>."), fg="yellow", err=True)
        raise typer.Exit(2) from None
    if not 1 <= choice <= len(candidates):
        typer.secho(t("Invalid choice."), fg="red", err=True)
        raise typer.Exit(1)
    return candidates[choice - 1]


def _create_project(name: str, host: str, azure: str | None, folder: Path | None, team: str) -> FactoryStore:
    """New project: a repository (local, GitHub or Azure DevOps) and its factory, with the quickstart defaults."""
    from dark_factory.admin import quickstart as qs
    from dark_factory.admin.new_project import InvalidProject, create_repository

    destination = (folder or Path.home() / "projects" / qs.default_folder(name).name).expanduser()
    try:
        repo = create_repository(name, destination, host, azure)
        store = asyncio.run(qs.run(qs.Plan(repo=repo, name=name, folder=qs.default_folder(name), team=team)))
    except (InvalidProject, FileExistsError, OSError, RuntimeError, ValueError, InvalidManagement) as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(1) from exc
    typer.echo(
        t(
            "✓ repository {repo}\n✓ factory {name} in {root}; start it with: dark-factory serve -f {root}",
            repo=repo,
            name=name,
            root=store.root,
        )
    )
    return store


# ---------------------------------------------------------------- agents
@agent_app.command("list", help=t("The factory's agents."))
def agent_list(factory: FactoryOption = None) -> None:
    """The factory's agents."""
    store = _factory(factory)
    names = {p.uuid: p.name for p in store.list_agents()}
    for p in store.list_agents():
        manager = t("manager: {manager}", manager=names.get(p.manager or "", "—"))
        inactive = "" if p.active else "\t" + t("INACTIVE")
        typer.echo(f"{p.name}\t{p.title}\t{manager}\t{p.provider.value}/{p.model}\t{p.role}{inactive}")


@agent_app.command("hire", help=t("Hires an agent."))
def agent_hire(
    name: str,
    title: Annotated[str, typer.Option()],
    role: Annotated[str, typer.Option(help=t("Role: a catalog name or the path of a .md."))],
    model: Annotated[str, typer.Option()] = "claude-haiku-5-5",
    provider: Annotated[str, typer.Option(help=t("claude, cursor, opencode or antigravity."))] = "claude",
    manager: Annotated[str | None, typer.Option(help=t("Name or UUID of the manager."))] = None,
    skill: Annotated[list[str] | None, typer.Option()] = None,
    mcp: Annotated[list[str] | None, typer.Option()] = None,
    context: Annotated[int, typer.Option(help=t("Maximum context window."))] = 120_000,
    can_hire: Annotated[bool, typer.Option(help=t("Can hire reports."))] = False,
    validator_of: Annotated[
        str | None,
        typer.Option("--validator-of", help=t("Also joins a validator group: code_reviewers, qa or reviewers.")),
    ] = None,
    factory: FactoryOption = None,
) -> None:
    """Hires an agent."""
    store = _factory(factory)
    if validator_of and validator_of not in ("code_reviewers", "qa", "reviewers"):
        typer.secho(
            t("unknown group {group}: use code_reviewers, qa or reviewers", group=repr(validator_of)),
            fg="red",
            err=True,
        )
        raise typer.Exit(1)
    try:
        p = AdminService(store).hire_agent(
            name=name,
            title=title,
            provider=provider,
            model=model,
            role=role,
            manager=_agent_uuid(store, manager) if manager else None,
            skills=skill or [],
            mcps=mcp or [],
            context_window_max=context,
            can_hire=can_hire,
        )
        if validator_of:
            group: tuple[str, ...] = getattr(store.load_factory(), validator_of)
            AdminService(store).set_validator_group(validator_of, [*group, p.uuid])
    except (InvalidManagement, RoleNotFound, ValueError) as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(1) from exc
    joined = t(", in the {group}", group=validator_of) if validator_of else ""
    typer.echo(t("{name} hired ({uuid}){joined}", name=p.name, uuid=p.uuid, joined=joined))


@agent_app.command("edit", help=t("Edits an agent's fields; their memory is kept."))
def agent_edit(
    agent: str,
    title: Annotated[str | None, typer.Option()] = None,
    role: Annotated[str | None, typer.Option()] = None,
    model: Annotated[str | None, typer.Option()] = None,
    provider: Annotated[str | None, typer.Option()] = None,
    manager: Annotated[str | None, typer.Option()] = None,
    context: Annotated[int | None, typer.Option()] = None,
    can_hire: Annotated[bool | None, typer.Option()] = None,
    personality: Annotated[
        str | None, typer.Option(help=t("Tone, values, work style and collaboration (free text)."))
    ] = None,
    factory: FactoryOption = None,
) -> None:
    """Edits an agent's fields; their memory is kept."""
    store = _factory(factory)
    changes = {
        k: v
        for k, v in {
            "title": title,
            "role": role,
            "model": model,
            "provider": provider,
            "manager": _agent_uuid(store, manager) if manager else None,
            "context_window_max": context,
            "can_hire": can_hire,
            "personality": personality,
        }.items()
        if v is not None
    }
    try:
        p = AdminService(store).edit_agent(_agent_uuid(store, agent), **changes)
    except (InvalidManagement, RoleNotFound, NotFound, ValueError) as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(1) from exc
    typer.echo(t("{name} updated", name=p.name))


@agent_app.command("disable", help=t("Disables an agent (files and memory stay)."))
def agent_disable(agent: str, factory: FactoryOption = None) -> None:
    """Disables an agent (files and memory stay)."""
    store = _factory(factory)
    p = AdminService(store).edit_agent(_agent_uuid(store, agent), active=False)
    typer.echo(t("{name} disabled", name=p.name))


@agent_app.command(
    "resume",
    help=t(
        "Unsticks a stuck agent. With the factory running, the session resumes right away; "
        "otherwise, on the next\n"
        "serve."
    ),
)
def agent_resume(agent: str, factory: FactoryOption = None) -> None:
    """Unsticks a stuck agent. With the factory running, the session resumes right away; otherwise, on the next
    serve."""
    from dark_factory.orchestrator.processes import ServeRecord
    from dark_factory.orchestrator.session_state import SessionStates

    store = _factory(factory)
    uuid_p = _agent_uuid(store, agent)
    active = ServeRecord(store.runtime).active()
    port = active.port if active else registry.load().ui_port
    url = f"http://127.0.0.1:{port}/api/agents/{uuid_p}/resume"
    try:
        r = httpx.post(url, timeout=30)
        r.raise_for_status()
        typer.echo(t("{agent} resumed", agent=agent))
    except httpx.HTTPError:
        SessionStates(store.runtime).update(uuid_p, stuck=False, reason=None, attempts=0)
        typer.echo(
            t(
                "{agent} unstuck; the factory is not running, the session comes back on the next serve",
                agent=agent,
            )
        )


# ---------------------------------------------------------------- roles
@role_app.command("list", help=t("Roles and who uses each one."))
def role_list(factory: FactoryOption = None) -> None:
    """Roles and who uses each one."""
    store = _factory(factory)
    agents = store.list_agents()
    for a in Catalog(store.load_factory()).list_all():
        used = ", ".join(p.name for p in Catalog.used_by(a, agents)) or "—"
        typer.echo(f"{a.name}\t{a.path}\t" + t("used by: {used}", used=used))


@role_app.command("show", help=t("Shows a role's .md."))
def role_show(role: str, factory: FactoryOption = None) -> None:
    """Shows a role's .md."""
    try:
        a = Catalog(_factory(factory).load_factory()).resolver(role)
    except RoleNotFound as exc:
        typer.secho(t("role '{role}' not found", role=role), fg="red", err=True)
        raise typer.Exit(1) from exc
    typer.echo(f"# {a.path}\n\n{a.text}")


@role_app.command("edit", help=t("Opens the role's .md in $EDITOR."))
def role_edit(role: str, factory: FactoryOption = None) -> None:
    """Opens the role's .md in $EDITOR."""
    store = _factory(factory)
    try:
        a = Catalog(store.load_factory()).resolver(role)
    except RoleNotFound as exc:
        typer.secho(t("role '{role}' not found", role=role), fg="red", err=True)
        raise typer.Exit(1) from exc
    used = [p.name for p in Catalog.used_by(a, store.list_agents())]
    if len(used) > 1:
        typer.secho(t("Warning: shared by {names}.", names=", ".join(used)), fg="yellow")
    subprocess.run([os.environ.get("EDITOR", "vi"), str(a.path)], check=False)


# ---------------------------------------------------------------- chat and administration
@app.command(help=t("Chats with an agent of the running factory, or (--admin) manages the factory by conversation."))
def chat(
    agent: Annotated[str | None, typer.Argument(help=t("Name or UUID of the agent."))] = None,
    admin: Annotated[bool, typer.Option("--admin", help=t("Opens Claude Code with the admin MCP."))] = False,
    port: Annotated[int | None, typer.Option()] = None,
    factory: FactoryOption = None,
) -> None:
    """Chats with an agent of the running factory, or (--admin) manages the factory by conversation."""
    base = _url_base(port)
    if admin:
        config = {"mcpServers": {"dark-factory-admin": {"type": "http", "url": f"{base}/admin/{token_admin()}"}}}
        instruction = (
            "You are administering Dark Factory. Use the dark-factory-admin MCP tools to list, create and edit "
            "factories, agents and roles, and to submit requests. Confirm changes with the user."
        )
        os.execvp("claude", ["claude", "--mcp-config", json.dumps(config), "--append-system-prompt", instruction])
    if not agent:
        typer.secho(t("give an agent or use --admin"), fg="red", err=True)
        raise typer.Exit(1)
    uuid_p = _agent_uuid(_factory(factory), agent)
    with httpx.Client(base_url=base, timeout=10) as c:
        seen_items = len(c.get(f"/api/agents/{uuid_p}/chat").json())
        typer.echo(t("Ctrl+C to quit."))
        while True:
            text = typer.prompt(t("you"))
            c.post(f"/api/agents/{uuid_p}/chat", json={"text": text})
            limit = time.monotonic() + 600
            while time.monotonic() < limit:
                time.sleep(1)
                conversation = c.get(f"/api/agents/{uuid_p}/chat").json()
                for m in conversation[seen_items:]:
                    if m["role"] != "entry":
                        typer.echo(f"{'→' if m['role'] == 'tool' else agent}: {m['text']}")
                seen_items = len(conversation)
                if (
                    c.get(f"/api/agents/{uuid_p}").json()["state"].get("status") in ("idle", "awaiting_orders")
                    and conversation
                ):
                    break


@app.command(help=t("Installs the skills and the /df-* commands in Claude Code or Cursor and registers the admin MCP."))
def connect(
    tool: Annotated[str, typer.Argument(help=t("claude or cursor."))],
    project: Annotated[
        Path | None,
        typer.Option(help=t("Installs skills and commands only in this project, instead of for your user.")),
    ] = None,
    port: Annotated[int | None, typer.Option(help=t("Port of the serve (default: the registry's)."))] = None,
    no_mcp: Annotated[bool, typer.Option("--no-mcp", help=t("Does not register the admin MCP."))] = False,
) -> None:
    """Installs the skills and the /df-* commands in Claude Code or Cursor and registers the admin MCP."""
    from dark_factory.admin.connect import TOOLS, install_files, register_mcp_claude, register_mcp_cursor

    if tool not in TOOLS:
        typer.secho(t("use: dark-factory connect claude | cursor"), fg="red", err=True)
        raise typer.Exit(1)
    target = TOOLS[tool]
    destination = (project.resolve() if project else Path.home()) / target.user_folder
    installed = install_files(tool, destination)
    typer.echo(
        t("{count} skills and commands installed in {destination}", count=len(installed), destination=destination)
    )
    if not no_mcp:
        url = f"{_url_base(port)}/admin/{token_admin()}"
        if tool == "cursor":
            register_mcp_cursor(Path.home() / ".cursor" / "mcp.json", url)
            typer.echo(t("MCP dark-factory-admin registered in ~/.cursor/mcp.json"))
        elif shutil.which("claude") and register_mcp_claude(url):
            typer.echo(t("MCP dark-factory-admin registered in Claude Code (user scope)"))
        else:
            typer.secho(t("Could not register the MCP; run the command from `dark-factory admin-token`."), fg="yellow")
    typer.echo(
        t(
            "Restart {tool}. Try /df-status with the factory running (dark-factory serve).",
            tool=target.name,
        )
    )


@app.command("admin-token", help=t("Shows how to register the admin MCP in your Claude Code."))
def admin_token(
    new_one: Annotated[
        bool, typer.Option("--new", help=t("Generates a new token (invalidates the previous one)."))
    ] = False,
    port: Annotated[int | None, typer.Option()] = None,
) -> None:
    """Shows how to register the admin MCP in your Claude Code."""
    token = token_admin(new_one)
    typer.echo(t("Token in {path} (permission 0600).", path=admin_token_path()))
    typer.echo(f"claude mcp add --transport http dark-factory-admin {_url_base(port)}/admin/{token}")


@app.command(
    "language",
    help=t("Shows or sets the language of Dark Factory's own text on this machine (terminal and panel default)."),
)
def language_command(
    code: Annotated[str | None, typer.Argument(help=t("en, pt-BR, or auto (follow the system)."))] = None,
) -> None:
    """Shows or sets the language of Dark Factory's own text on this machine (terminal and panel default)."""
    current = registry.load()
    if code is None:
        typer.echo(t("Language: {language}", language=i18n.machine_language()))
        typer.echo(t("Available: {languages}", languages=", ".join(i18n.available())))
        return
    chosen = None if code == "auto" else i18n.normalize(code)
    if code != "auto" and (chosen is None or chosen.split("-")[0] != code.split("-")[0].split("_")[0].lower()):
        typer.secho(
            t("Unknown language {code}. Available: {languages}", code=code, languages=", ".join(i18n.available())),
            fg="red",
            err=True,
        )
        raise typer.Exit(1)
    registry.save(replace(current, language=chosen))
    i18n.machine_language.cache_clear()
    typer.echo(t("Language: {language}", language=i18n.machine_language()))
