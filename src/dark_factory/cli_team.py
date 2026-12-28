"""Terminal commands for building the team: roles, skills, MCP servers, importing from this machine, the
Supervisor and removing agents. Registered in cli.py; every write goes through CatalogService or AdminService."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Annotated, Any

import httpx
import typer

from dark_factory.admin.catalog_service import CatalogService
from dark_factory.admin.factories import resolve_factory
from dark_factory.admin.removal import AgentRemoval, RemovalRefused
from dark_factory.admin.service import AdminService, InvalidManagement
from dark_factory.catalog.mcps import McpError
from dark_factory.catalog.roles import RoleNotFound
from dark_factory.catalog.skills import SkillError
from dark_factory.i18n import t
from dark_factory.store.factory_store import FactoryStore

FactoryOption = Annotated[
    str | None, typer.Option("--factory", "-f", help=t("Registered name or folder of the factory."))
]
REFUSED = (ValueError, RoleNotFound, SkillError, McpError, InvalidManagement, RemovalRefused, LookupError)
skill_app = typer.Typer(help=t("The factory's skills (instructions agents follow)."), no_args_is_help=True)
mcp_app = typer.Typer(help=t("The factory's MCP servers."), no_args_is_help=True)


def _store(ref: str | None) -> FactoryStore:
    try:
        return resolve_factory(ref)
    except LookupError as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(1) from exc


def _run(action: Callable[[], Any]) -> Any:
    try:
        return action()
    except REFUSED as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(1) from exc


def _pairs(items: list[str], option: str) -> dict[str, str]:
    pairs: dict[str, str] = {}
    for item in items:
        key, sep, value = item.partition("=")
        if not sep or not key.strip():
            typer.secho(t("{option} takes NAME=VALUE, got {item}", option=option, item=repr(item)), fg="red", err=True)
            raise typer.Exit(1)
        pairs[key.strip()] = value
    return pairs


def _agent(store: FactoryStore, ref: str) -> str:
    for a in store.list_agents():
        if ref.lower() in (a.uuid.lower(), a.name.lower()):
            return a.uuid
    typer.secho(t("agent '{ref}' not found", ref=ref), fg="red", err=True)
    raise typer.Exit(1)


# ---------------------------------------------------------------- roles (registered on `role`)
def role_templates(factory: FactoryOption = None) -> None:
    """Ready-made roles you can start a new one from (role new --template)."""
    for r in CatalogService(_store(factory)).roles.templates():
        typer.echo(f"{r.name}\t{r.description}")


role_template_app = typer.Typer(
    help=t("The agent template every subagent created in this factory must follow."), no_args_is_help=True
)


@role_template_app.command("show", help=t("Shows the factory's agent template and the sections it requires."))
def role_template_show(factory: FactoryOption = None) -> None:
    """Shows the factory's agent template and the sections it requires."""
    template = CatalogService(_store(factory)).agent_template()
    if template is None:
        typer.echo(t("this factory has no agent template"))
        return
    typer.echo(template.text)
    typer.echo(t("required sections: {sections}", sections=", ".join(template.sections)))


@role_template_app.command("set", help=t("Sets the agent template from a Markdown file; new subagents must follow it."))
def role_template_set(file: Path, factory: FactoryOption = None) -> None:
    """Sets the agent template from a Markdown file; new subagents must follow it."""
    template = _run(lambda: CatalogService(_store(factory)).set_agent_template(file.expanduser().read_text("utf-8")))
    typer.echo(t("agent template set: {sections}", sections=", ".join(template.sections)))


@role_template_app.command("clear", help=t("Removes the agent template: subagents are no longer checked against it."))
def role_template_clear(factory: FactoryOption = None) -> None:
    """Removes the agent template: subagents are no longer checked against it."""
    _run(lambda: CatalogService(_store(factory)).clear_agent_template())
    typer.echo(t("agent template removed"))


def role_new(
    name: str,
    template: Annotated[str | None, typer.Option(help=t("Start from this template (see role templates)."))] = None,
    description: Annotated[str, typer.Option(help=t("One line: what this role is for."))] = "",
    body_file: Annotated[
        Path | None, typer.Option("--body-file", help=t("Markdown file with the role's body."))
    ] = None,
    factory: FactoryOption = None,
) -> None:
    """Creates a role in the factory (roles/<name>.md), blank or from a template."""
    body = body_file.read_text(encoding="utf-8") if body_file else ""
    role = _run(lambda: CatalogService(_store(factory)).new_role(name, description, body, template))
    typer.echo(t("role {name} created: {path}", name=role.name, path=role.path))


def role_import(file: Path, factory: FactoryOption = None) -> None:
    """Copies a role file (e.g. a Claude Code subagent .md) into the factory."""
    role = _run(lambda: CatalogService(_store(factory)).import_role(file.expanduser()))
    typer.echo(t("role {name} imported", name=role.name))


def role_delete(
    name: str,
    replace_with: Annotated[
        str | None, typer.Option("--replace-with", help=t("Role its agents take, when some use it."))
    ] = None,
    factory: FactoryOption = None,
) -> None:
    """Deletes a role of the factory; the agents using it take --replace-with."""
    _run(lambda: CatalogService(_store(factory)).delete_role(name, replace_with))
    typer.echo(t("role {name} deleted", name=name))


# ---------------------------------------------------------------- skills
@skill_app.command("list", help=t("The factory's skills and who uses each one."))
def skill_list(factory: FactoryOption = None) -> None:
    """The factory's skills and who uses each one."""
    store = _store(factory)
    agents = store.list_agents()
    for s in CatalogService(store).skills.list_all():
        used = ", ".join(a.name for a in agents if s.name in a.skills) or "—"
        description = s.description or t("(no description)")
        typer.echo(f"{s.name}\t{description}\t" + t("used by: {used}", used=used))


@skill_app.command(
    "new", help=t("Creates a skill (skills/<name>.md). Its body goes into the context of every agent that has it.")
)
def skill_new(
    name: str,
    body_file: Annotated[Path, typer.Option("--body-file", help=t("Markdown file with the skill's instructions."))],
    description: Annotated[str, typer.Option(help=t("One line: when to use it."))] = "",
    factory: FactoryOption = None,
) -> None:
    """Creates a skill (skills/<name>.md). Its body goes into the context of every agent that has it."""
    body = body_file.expanduser().read_text(encoding="utf-8")
    skill = _run(lambda: CatalogService(_store(factory)).save_skill(name, description, body, new=True))
    typer.echo(t("skill {name} created", name=skill.name))


@skill_app.command("library", help=t("Ready-made skills that come with Dark Factory (skill add <name> copies one in)."))
def skill_library(factory: FactoryOption = None) -> None:
    """Ready-made skills that come with Dark Factory (skill add <name> copies one in)."""
    store = _store(factory)
    have = set(CatalogService(store).skills.names())
    for s in CatalogService(store).skills.library():
        added = t("added") if s.name in have else t("not added")
        typer.echo(f"{s.name}\t{s.description}\t{added}")


@skill_app.command("add", help=t("Copies a ready-made skill from the library into the factory (see skill library)."))
def skill_add(name: str, factory: FactoryOption = None) -> None:
    """Copies a ready-made skill from the library into the factory (see skill library)."""
    skill = _run(lambda: CatalogService(_store(factory)).add_skill_from_library(name))
    typer.echo(t("skill {name} added from the library", name=skill.name))


@skill_app.command("delete", help=t("Deletes a skill; with --detach, also from the agents that have it."))
def skill_delete(
    name: str,
    detach: Annotated[bool, typer.Option("--detach", help=t("Also take it out of the agents that have it."))] = False,
    factory: FactoryOption = None,
) -> None:
    """Deletes a skill; with --detach, also from the agents that have it."""
    _run(lambda: CatalogService(_store(factory)).delete_skill(name, detach))
    typer.echo(t("skill {name} deleted", name=name))


# ---------------------------------------------------------------- MCP servers
@mcp_app.command("list", help=t("The factory's MCP servers and who uses each one."))
def mcp_list(factory: FactoryOption = None) -> None:
    """The factory's MCP servers and who uses each one."""
    store = _store(factory)
    agents = store.list_agents()
    for name, server in sorted(CatalogService(store).mcps().items()):
        used = ", ".join(a.name for a in agents if name in a.mcps) or "—"
        target = server.get("url") or " ".join([server.get("command", ""), *server.get("args", [])])
        typer.echo(f"{name}\t{server.get('type', '')}\t{target}\t" + t("used by: {used}", used=used))


@mcp_app.command(
    "add", help=t("Adds an MCP server. A secret is never stored: write `${VAR}` and define VAR where serve runs.")
)
def mcp_add(
    name: str,
    url: Annotated[str | None, typer.Option(help=t("URL of an http server."))] = None,
    command: Annotated[str | None, typer.Option(help=t("Command of a stdio server."))] = None,
    arg: Annotated[list[str] | None, typer.Option("--arg", help=t("Argument of the command (repeatable)."))] = None,
    env: Annotated[list[str] | None, typer.Option("--env", help=t("NAME=VALUE; secrets as ${VAR}."))] = None,
    header: Annotated[list[str] | None, typer.Option("--header", help=t("NAME=VALUE; secrets as ${VAR}."))] = None,
    factory: FactoryOption = None,
) -> None:
    """Adds an MCP server. A secret is never stored: write `${VAR}` and define VAR where serve runs."""
    server: dict[str, Any] = (
        {"type": "http", "url": url, "headers": _pairs(header or [], "--header")}
        if url
        else {"type": "stdio", "command": command, "args": arg or [], "env": _pairs(env or [], "--env")}
    )
    _run(lambda: CatalogService(_store(factory)).save_mcp(name, server, new=True))
    typer.echo(t("MCP server {name} added", name=name))


@mcp_app.command("delete", help=t("Deletes an MCP server; with --detach, also from the agents that have it."))
def mcp_delete(
    name: str,
    detach: Annotated[bool, typer.Option("--detach", help=t("Also take it out of the agents that have it."))] = False,
    factory: FactoryOption = None,
) -> None:
    """Deletes an MCP server; with --detach, also from the agents that have it."""
    _run(lambda: CatalogService(_store(factory)).delete_mcp(name, detach))
    typer.echo(t("MCP server {name} deleted", name=name))


# ---------------------------------------------------------------- this machine
def found(
    kind: Annotated[str | None, typer.Option(help=t("role, skill or mcp (default: all)."))] = None,
    factory: FactoryOption = None,
) -> None:
    """Subagents, skills and MCP servers that already exist in Claude Code, Cursor, OpenCode and Antigravity on
    this machine (and in the target repository). Bring one in with `dark-factory import`."""
    service = CatalogService(_store(factory))
    for k in [kind] if kind else ["role", "skill", "mcp"]:
        items = _run(partial(service.found, k))
        headers = {
            "role": t("## roles ({count})", count=len(items)),
            "skill": t("## skills ({count})", count=len(items)),
            "mcp": t("## mcps ({count})", count=len(items)),
        }
        typer.echo(headers.get(k, f"## {k}s ({len(items)})"))
        for f in items:
            typer.echo(f"{f.name}\t{f.provider}\t{f.description}\t{f.source}")


def import_(
    kind: Annotated[str, typer.Argument(help=t("role, skill or mcp."))],
    name: str,
    source: Annotated[
        str | None, typer.Option(help=t("The file it was found in, when several share the name."))
    ] = None,
    factory: FactoryOption = None,
) -> None:
    """Copies something found on this machine into the factory, which then owns it."""
    done = _run(lambda: CatalogService(_store(factory)).import_found(kind, name, source))
    typer.echo(t("{kind} {name} imported", kind=done.kind, name=done.name))
    if done.variables:
        typer.echo(
            t(
                "Its secrets were not copied. Define before serve: {variables}",
                variables=", ".join(done.variables),
            )
        )


# ---------------------------------------------------------------- team
def supervisor(
    agent: Annotated[str | None, typer.Argument(help=t("Name or UUID; omit with --none."))] = None,
    none: Annotated[bool, typer.Option("--none", help=t("Leaves the factory without a Supervisor."))] = False,
    factory: FactoryOption = None,
) -> None:
    """Sets who receives the requests and coordinates the team."""
    store = _store(factory)
    chosen = None if none or not agent else _agent(store, agent)
    _run(lambda: AdminService(store).set_supervisor(chosen))
    typer.echo(t("Supervisor: {name}", name=store.get_agent(chosen).name if chosen else t("none")))


def agent_remove(agent: str, factory: FactoryOption = None) -> None:
    """Removes an agent from the factory (session, worktree and files; the name stays in the history). Refused
    while it has open work or reports."""
    from dark_factory.orchestrator.processes import ServeRecord

    store = _store(factory)
    uuid = _agent(store, agent)
    running = ServeRecord(store.runtime).active()
    if running:
        r = httpx.delete(f"http://127.0.0.1:{running.port}/api/agents/{uuid}", timeout=60)
        if r.status_code >= 400:
            typer.secho(r.json().get("detail", r.text), fg="red", err=True)
            raise typer.Exit(1)
    else:
        _run(lambda: asyncio.run(AgentRemoval(store).remove(uuid)))
    typer.echo(t("{agent} removed", agent=agent))


def assistant(
    provider: Annotated[
        str | None, typer.Option(help=t("CLI of the chat assistant: claude, cursor, opencode or antigravity."))
    ] = None,
    model: Annotated[str | None, typer.Option(help=t("Its model."))] = None,
    mode: Annotated[
        str | None, typer.Option(help=t("The CLI's own permission mode (see the list without options)."))
    ] = None,
    factory: FactoryOption = None,
) -> None:
    """Shows or sets the CLI that answers you in the panel's Chat, with its model and permission mode."""
    from dark_factory.domain.models import AssistantSettings
    from dark_factory.orchestrator.processes import ServeRecord
    from dark_factory.providers.modes import MODES, default_mode, valid_mode

    store = _store(factory)
    current = store.load_factory().assistant
    if provider is None and model is None and mode is None:
        typer.echo(
            t(
                "Assistant: {provider} {model} ({mode})",
                provider=current.provider,
                model=current.model,
                mode=current.mode,
            )
        )
        for name, modes in MODES.items():
            typer.echo(f"  {name}: {', '.join(modes)}")
        return
    chosen_provider = provider or current.provider
    chosen_mode = mode or (current.mode if chosen_provider == current.provider else default_mode(chosen_provider))
    chosen = AssistantSettings(chosen_provider, model or current.model, chosen_mode)
    running = ServeRecord(store.runtime).active()
    if running:
        body = {"provider": chosen.provider, "model": chosen.model, "mode": chosen.mode}
        r = httpx.put(f"http://127.0.0.1:{running.port}/api/assistant", json=body, timeout=60)
        if r.status_code >= 400:
            typer.secho(r.json().get("detail", r.text), fg="red", err=True)
            raise typer.Exit(1)
    else:
        if chosen.provider not in MODES:
            typer.secho(t("Unknown CLI '{provider}'.", provider=chosen.provider), fg="red", err=True)
            raise typer.Exit(1)
        _run(lambda: valid_mode(chosen.provider, chosen.mode))
        from dataclasses import replace

        store.save_factory(replace(store.load_factory(), assistant=chosen))
        store.commit(f"assistant: {chosen.provider} {chosen.model} ({chosen.mode})")
    typer.echo(
        t("Assistant: {provider} {model} ({mode})", provider=chosen.provider, model=chosen.model, mode=chosen.mode)
    )
