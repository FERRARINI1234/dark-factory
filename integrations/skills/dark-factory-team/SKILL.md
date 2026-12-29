---
name: dark-factory-team
description: Builds and adjusts the team of a Dark Factory factory. Imports subagents, skills and MCP servers already on this machine; creates roles, skills and MCP servers; hires, edits, disables and removes agents; sets the Supervisor, managers, providers, models and validators. Use when the user wants to build a team from scratch, bring in what they already use in Claude Code, Cursor, OpenCode or Antigravity, or change the team.
---

# Factory team: agents and roles

An **agent** is a role with an identity:
`role (.md) + name + title + provider/model + manager + skills + MCPs + context window + memory`.

A **role** is a `.md` file with the instructions for the job. It can come from:
- the factory's `roles/` folder;
- a catalog (for example `~/.claude/agents`);
- a direct path.

One role can serve several agents.

A new factory starts **clean**: no agents, no roles, no skills, no MCP servers. Everything the team uses is born
inside the factory and belongs to it: what already exists in a CLI is **imported as a copy**, never linked.

## Building a team from scratch

1. **See what already exists** with `admin_found_on_machine` (or `dark-factory found`): subagents (roles), skills
   and MCP servers from Claude Code, Cursor, OpenCode and Antigravity, in the user's folders and in the target
   repository. Show the list grouped by kind and ask which to bring in.
2. **Import** the chosen ones with `admin_import(kind, name, source)` (or `dark-factory import <kind> <name>`).
   An imported MCP server never carries a secret: it comes back with `${VAR}` placeholders and the import says
   which variables to define where `dark-factory serve` runs. Tell the user.
3. **Fill the gaps** with ready-made templates (`admin_role_templates`: supervisor, dev, code-reviewer, reviewer,
   qa, librarian) via `admin_new_role(name, template=...)`, or write a role, skill or MCP server with
   the user: `admin_new_role(name, description, body)`, `admin_save_skill`, `admin_save_mcp`. Show the text before
   saving.
4. **Hire** the agents (`admin_hire_agent`), one role each, with a manager; tick only skills and MCP servers that
   exist in the factory.
5. **A Supervisor is optional** (`admin_set_supervisor`): it takes the requests that name nobody. Without one,
   each request names who takes it (the Chat's assistant does that). A spec-writing agent (for example `spec-specialist`) drafts specs for whoever
   takes a request.
6. **Validators are optional.** Without a code reviewer tasks are integrated without review; without a PR reviewer
   the owner approves every merge. Suggest them, and add them with `admin_set_validators`.

## Tools

| To | `dark-factory-admin` MCP | CLI |
|---|---|---|
| List agents | `admin_list_agents` | `dark-factory agent list` |
| Hire | `admin_hire_agent(name, title, provider, model, role, manager, skills, mcps, context_window_max, can_hire, about, personality)` | `dark-factory agent hire <name> --title ... --role ... --manager ... --provider ... --model ...` |
| Edit (only the fields given) | `admin_edit_agent(agent, ...)` | `dark-factory agent edit <name> --model ...` |
| Disable (the memory is kept) | `admin_disable_agent(agent)` | `dark-factory agent disable <name>` |
| Remove (session, worktree and files; the name stays in the history) | `admin_remove_agent(agent)` | `dark-factory agent remove <name>` |
| Set the Supervisor | `admin_set_supervisor(agent)` (`none` clears it) | `dark-factory supervisor <name>` |
| What exists on this machine | `admin_found_on_machine(kind)` | `dark-factory found [--kind role]` |
| Import from this machine | `admin_import(kind, name, source)` | `dark-factory import <kind> <name>` |
| Role templates / new role / delete role | `admin_role_templates` / `admin_new_role` / `admin_delete_role` | `dark-factory role templates` / `role new` / `role delete` |
| Skills | `admin_list_skills` / `admin_save_skill` / `admin_delete_skill` | `dark-factory skill list` / `skill new` / `skill delete` |
| MCP servers | `admin_list_mcps` / `admin_save_mcp` / `admin_delete_mcp` | `dark-factory mcp list` / `mcp add` / `mcp delete` |
| List / show roles | `admin_list_roles` / `admin_get_role` | `dark-factory role list` / `role show` |
| Edit a role | `admin_edit_role(role, text)` | `dark-factory role edit <name>` |
| Change an agent's role | `admin_set_role(agent, role, duplicate)` | `agent edit --role` |
| Apply a team template | `admin_apply_team(model)` | `dark-factory factory teams` lists them |
| Set a validator group (`code_reviewers`, `qa`, `reviewers`) | `admin_set_validators(group, agents)` | `dark-factory agent hire ... --validator-of qa` |

The UI does the same in the **Team**, **Roles**, **Skills** and **MCPs** tabs; each catalog tab also lists what
was found on this machine, with an Import button.

## How to decide

- **Hierarchy:** everyone has a manager except the Supervisor. Only a manager assigns, integrates and sends back
  tasks. Keep the tree shallow: Supervisor, then leads (if any), then the agents doing the tasks.
- **Provider and model:**
  - `claude`, with the Claude Code models. As a rule: Opus or Sonnet for the Supervisor and the validators, Haiku
    for agents doing simple tasks.
  - `cursor`, with the Cursor CLI models (e.g. `composer-2.5`). The factory does not measure Cursor's spend in
    dollars.
  - To save money, switch the model of the agents doing tasks first, then the validators'.
- **Validators:** optional. Each spec picks its own from the groups, with a focus, so hire specialists (business
  rules, a framework) and add them to the right group. The templates `code-reviewer`, `qa` and `reviewer` are good
  starting points.
- **Hiring on their own:** `can_hire=true` lets an agent hire reports (up to its limit). Give it only to leads.
- **Skills and MCPs:** only names that exist in the factory (`admin_list_skills`, `admin_list_mcps`). A skill's
  body goes into the agent's context; a new MCP server takes effect from the agent's next session. Secrets are
  always `${VAR}`, never a literal value.
- **Context window:** when the configured limit (`compaction_pct`) is reached, the agent writes a handoff and
  starts a fresh session. Smaller windows cost less per turn.
- **Shared role:** editing a role used by several agents changes all of them. To change only one, use
  `admin_set_role(..., duplicate=true)`, which creates a copy just for that agent.
- Confirm with the user before disabling or removing an agent. Removing is refused while the agent has reports
  or open work (a spec it owns or validates, a task it holds or reviews): reassign first.
- Names are unique in the factory.
