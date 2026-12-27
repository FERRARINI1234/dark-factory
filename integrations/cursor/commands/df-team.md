# View or change the team of a Dark Factory factory (agents, managers, models, roles)

Use the `dark-factory-team` skill.

If the text the user typed after the command is empty, list the team with `admin_list_agents` as a tree: manager, reports, provider and model.

If the user asks for a change (import, hire, switch model, change manager, set the Supervisor, disable, remove,
create or edit a role, skill or MCP server):
1. propose the exact fields;
2. confirm with the user;
3. apply it with the matching admin tool (`admin_import`, `admin_hire_agent`, `admin_edit_agent`,
   `admin_set_supervisor`, `admin_remove_agent`, `admin_new_role`, `admin_save_skill`, `admin_save_mcp`...);
4. show the result.
