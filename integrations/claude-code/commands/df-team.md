---
description: "View or change the team of a Dark Factory factory (agents, managers, models, roles)"
argument-hint: "[what to change]"
---

Use the `dark-factory-team` skill.

If `$ARGUMENTS` is empty, list the team with `admin_list_agents` as a tree: manager, reports, provider and model.
If the factory has no agents yet, offer to build the team from scratch as the skill describes: start with
`admin_found_on_machine` and import what the user already uses before creating anything new.

If the user asks for a change (import, hire, switch model, change manager, set the Supervisor, disable, remove,
create or edit a role, skill or MCP server):
1. propose the exact fields;
2. confirm with the user;
3. apply it with the matching admin tool (`admin_import`, `admin_hire_agent`, `admin_edit_agent`,
   `admin_set_supervisor`, `admin_remove_agent`, `admin_new_role`, `admin_save_skill`, `admin_save_mcp`...);
4. show the result.
