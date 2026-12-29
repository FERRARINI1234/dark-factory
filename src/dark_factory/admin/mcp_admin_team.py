"""Admin MCP tools for building the team by conversation (Claude Code, Cursor...): role templates and roles,
skills, MCP servers, what exists on this machine, the Supervisor and removing agents."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import Any

from mcp.server import MCPServer
from mcp.server.mcpserver import Context

from dark_factory.admin.catalog_service import CatalogService
from dark_factory.admin.removal import AgentRemoval, RemovalRefused
from dark_factory.admin.service import AdminService, InvalidManagement
from dark_factory.catalog.mcps import McpError
from dark_factory.catalog.roles import RoleNotFound
from dark_factory.catalog.skills import SkillError
from dark_factory.mcp_server.tools import Refusal
from dark_factory.orchestrator.runtime import Orchestrator

REFUSED = (ValueError, RoleNotFound, SkillError, McpError, InvalidManagement, RemovalRefused)


def register_team_tools(
    mcp: MCPServer, orch: Orchestrator, authorize: Callable[[Context], None], agent_by_ref: Callable[[str], str]
) -> None:
    def service(ctx: Context) -> CatalogService:
        authorize(ctx)
        return CatalogService(orch.store)

    def run(action: Callable[[], Any]) -> Any:
        try:
            return action()
        except REFUSED as exc:
            raise Refusal(str(exc)) from exc

    @mcp.tool()
    def admin_role_templates(ctx: Context) -> str:
        """Ready-made roles that ship with Dark Factory (supervisor, dev, reviewer, qa) and the
        library roles (code-reviewer, ...): starting points for admin_new_role."""
        return "\n".join(f"- {r.name}: {r.description}" for r in service(ctx).roles.templates())

    @mcp.tool()
    def admin_new_role(ctx: Context, name: str, description: str = "", body: str = "", template: str = "") -> str:
        """Creates a role in the factory: from a template (`template`) or from `body` (Markdown: who the agent is
        and how it works). Show the user the role before creating it."""
        role = run(lambda: service(ctx).new_role(name, description, body, template or None))
        return f"Role {role.name} created in {role.path}."

    @mcp.tool()
    def admin_delete_role(name: str, ctx: Context, replace_with: str = "") -> str:
        """Deletes a role of the factory. If agents use it, `replace_with` is the role they take (ask the user)."""
        run(lambda: service(ctx).delete_role(name, replace_with or None))
        return f"Role {name} deleted."

    @mcp.tool()
    def admin_list_skills(ctx: Context) -> str:
        """The factory's skills (instructions whose body goes into the context of the agents that have them)."""
        s = service(ctx)
        agents = orch.store.list_agents()
        lines = [
            f"- {k.name}: {k.description or '(no description)'} · used by "
            + (", ".join(a.name for a in agents if k.name in a.skills) or "—")
            for k in s.skills.list_all()
        ]
        return "\n".join(lines) or "No skills yet."

    @mcp.tool()
    def admin_save_skill(name: str, body: str, ctx: Context, description: str = "", new: bool = True) -> str:
        """Creates (new=true) or replaces a skill: `body` is the Markdown the agents follow, `description` says when
        to use it. Then give it to agents with admin_edit_agent (skills)."""
        skill = run(lambda: service(ctx).save_skill(name, description, body, new))
        return f"Skill {skill.name} saved."

    @mcp.tool()
    def admin_delete_skill(name: str, ctx: Context, detach: bool = False) -> str:
        """Deletes a skill. detach=true also takes it out of the agents that have it (confirm with the user)."""
        run(lambda: service(ctx).delete_skill(name, detach))
        return f"Skill {name} deleted."

    @mcp.tool()
    def admin_list_mcps(ctx: Context) -> str:
        """The factory's MCP servers and who uses each one."""
        s = service(ctx)
        agents = orch.store.list_agents()
        lines = [
            f"- {n}: {srv} · used by " + (", ".join(a.name for a in agents if n in a.mcps) or "—")
            for n, srv in sorted(s.mcps().items())
        ]
        return "\n".join(lines) or "No MCP servers yet."

    @mcp.tool()
    def admin_save_mcp(name: str, server: dict[str, Any], ctx: Context, new: bool = True) -> str:
        """Adds (new=true) or replaces an MCP server: {"type": "http", "url": ..., "headers": {...}} or
        {"type": "stdio", "command": ..., "args": [...], "env": {...}}. Secrets are never stored: write `${VAR}`
        and tell the user to define VAR where `dark-factory serve` runs."""
        saved = run(lambda: service(ctx).save_mcp(name, server, new))
        return f"MCP server {name} saved: {saved}."

    @mcp.tool()
    def admin_delete_mcp(name: str, ctx: Context, detach: bool = False) -> str:
        """Deletes an MCP server. detach=true also takes it out of the agents that have it (confirm with the user)."""
        run(lambda: service(ctx).delete_mcp(name, detach))
        return f"MCP server {name} deleted."

    @mcp.tool()
    def admin_found_on_machine(ctx: Context, kind: str = "") -> str:
        """Subagents (roles), skills and MCP servers that already exist in Claude Code, Cursor, OpenCode and
        Antigravity on this machine and in the target repository. `kind`: role, skill or mcp (empty: all). Bring
        them in with admin_import."""
        s = service(ctx)
        lines: list[str] = []
        for k in [kind] if kind else ["role", "skill", "mcp"]:
            items = run(partial(s.found, k))
            lines.append(f"## {k}s ({len(items)})")
            lines.extend(f"- {f.name} ({f.provider}): {f.description} · {f.source}" for f in items)
        return "\n".join(lines)

    @mcp.tool()
    def admin_import(kind: str, name: str, ctx: Context, source: str = "") -> str:
        """Copies a role, skill or MCP server found on this machine into the factory, which then owns it. `source`:
        the file it was found in, when several share the name."""
        done = run(lambda: service(ctx).import_found(kind, name, source or None))
        extra = f" Define these variables before serve (secrets were not copied): {', '.join(done.variables)}."
        return f"{done.kind} {done.name} imported." + (extra if done.variables else "")

    @mcp.tool()
    def admin_set_supervisor(agent: str, ctx: Context) -> str:
        """Sets who receives the requests and coordinates the team (an active agent; 'none' clears it)."""
        authorize(ctx)
        chosen = None if agent.strip().lower() == "none" else agent_by_ref(agent)
        run(lambda: AdminService(orch.store).set_supervisor(chosen))
        return f"Supervisor: {orch.store.get_agent(chosen).name if chosen else 'none'}."

    @mcp.tool()
    async def admin_remove_agent(agent: str, ctx: Context) -> str:
        """Removes an agent from the factory: session, worktrees and files (its name stays in the history).
        Refused while it has open work or reports. Confirm with the user first."""
        authorize(ctx)
        uuid = agent_by_ref(agent)
        try:
            removed = await AgentRemoval(orch.store, orch.supervisor.close).remove(uuid)
        except RemovalRefused as exc:
            raise Refusal(str(exc)) from exc
        orch.events.publish("agent", agent=uuid, action="removed", by="owner")
        return f"{removed.name} removed."
