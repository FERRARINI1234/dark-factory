---
name: dark-factory-operate
description: Follows and drives a running Dark Factory factory. Shows the overview and the board, submits requests, messages agents, pauses and resumes, shows a spec's tasks and history, and reports what was delivered. Use when the user asks how the factory is doing, wants to give it new work, wants to talk to an agent, or wants to pause or resume it.
---

# Operate a Dark Factory factory

Dark Factory is a local factory of AI agents organized in a hierarchy. A request reaches the agent who takes it
(or the Supervisor, when it names nobody), who turns it into a spec with tasks; a spec writer can draft the spec
for them, and the owner starts the draft. Each task becomes a commit, and the spec
becomes a PR reviewed by an agent. You **manage** the factory: you do not do the agents' work.

## How to act

Prefer the tools of the `dark-factory-admin` MCP. In Claude Code they show up as
`mcp__dark-factory-admin__<tool>`; in Cursor, by the tool name. If the MCP is not connected, or the factory is
not running, use the `dark-factory` CLI in the terminal. The table shows both ways.

| To | `dark-factory-admin` MCP | CLI |
|---|---|---|
| See the overview (always start here) | `admin_status` (`all_specs=true` includes merged specs) | `dark-factory status [--all]` |
| See the task board (what is in progress, blocked or stalled, across all specs) | `admin_board` (`in_progress_only=true` for just the In progress column) | `dark-factory board [--in-progress]` |
| See a spec's tasks | `admin_get_spec(spec_id="SPEC-003")` | `dark-factory status --spec SPEC-003` |
| See everything that happened in a spec, open or delivered (numbers, stages, tasks, commits) | `admin_spec_history(spec_id="SPEC-003")` | `dark-factory spec history SPEC-003` |
| See what the factory delivered in a period (specs, PRs, first-review approvals, time, cost) | `admin_report(period="30d")` | `dark-factory report --period 30d [--csv]` |
| See runs, tokens and cost | `admin_metrics(since="7d")` | `dark-factory metrics --since 7d` |
| Ask for new work | `submit_request(title, text, priority, issue, code_reviewers, qa, reviewers, no_qa, generic, to, writer)` | `dark-factory request "request" [--code-reviewer "Name: focus"] [--qa ...] [--reviewer ...] [--no-qa] [--generic]` (picks the factory; `--new-project` for something from scratch) |
| See and answer the agents' questions for the owner | `open_questions`, `answer_question(question_id, answer)` | `dark-factory questions`, `dark-factory answer Q-001 "..."` |
| Message an agent | `admin_message_agent(agent, text, urgent)` | `dark-factory chat <agent>` (interactive) |
| Start a drafted spec, or send it back to the writer | `admin_start_spec(spec_id)` / `admin_start_spec(spec_id, changes="...")` | the **Start** button in the Chat |
| Approve or reject a spec waiting for the owner | `admin_approve_spec(spec_id, decision, reasons)` (`decision`: `approve` or `reject`) | `dark-factory approve SPEC-003 [--reject "reason"]` |
| Raise the budget of a spec blocked by it | `admin_raise_budget(spec_id, more_usd)` | `dark-factory spec raise-budget SPEC-003 --amount 5` |
| Pause / resume the factory | `admin_pause` / `admin_resume` | buttons in the UI |
| Unstick an agent | `admin_resume_agent(agent)` | `dark-factory agent resume <agent>` |
| Ask the project's knowledge (rules, decisions, modules) | `admin_knowledge_context(topic)`, `admin_knowledge_search`, `admin_knowledge_read(no)` | `dark-factory knowledge search "..."` / `knowledge show <node>` |
| Record or correct a business rule | `admin_knowledge_save(kind, title, description, ...)` | edit the note under `knowledge/` |
| See what still needs curating in the knowledge | `admin_knowledge_gaps` | `dark-factory knowledge lint` |

The UI is at `http://127.0.0.1:7800`, or on the port used by `serve`. Offer the link when the user wants to see
the team tree live or the board.

## Good practices

- **Which factory.** Without `-f`, `dark-factory request` picks the factory named in the request, the one for
  the current folder, or the only one registered; when in doubt it lists the options: ask the user and run it
  again with `-f`. For something that does not exist yet, propose a name, a place (local, GitHub or Azure
  DevOps) and a team template, ask for the go-ahead and use `--new-project <name>`. A cited issue (`#12` or a
  URL) goes into the request and the PR closes it.
- **New work is a request, not a message.** Use `submit_request`: it reaches whoever takes it, becomes a spec and
  goes through review.
- **Who takes it (`to`).** Read the team (`admin_list_agents`): the agent whose role or about covers the work, or
  that agent's manager when it has one; with nobody designated, any free agent who can do it. Without `to`, the
  Supervisor takes it; a factory without a Supervisor needs `to`. If the team has a spec writer, pass it as
  `writer`: it drafts the spec and the owner starts it (`admin_start_spec`, or with `changes` to send it back). Use `admin_message_agent` to guide an agent, correct its course or answer its question.
- **Write the request with what whoever takes it needs:**
  - the goal;
  - the context (files and modules involved);
  - the definition of done (what must exist and which tests prove it);
  - what is out of scope;
  - who validates it: the code reviewer, the QA (or no QA for a simple task) and the PR reviewer, each with a
    focus, from the factory groups (`admin_status` lists the team). Ask the user; if they do not care, use
    `generic`. Validators are optional: without any, the owner approves the merge.
  A vague request becomes a vague spec.
- **Questions for the owner.** `admin_status` lists the open ones. Show each to the user with the agent's
  recommendation and answer with `answer_question` only with the user's own decision.
- `urgent=true` interrupts the turn in progress. Use it only to correct something that is going the wrong way.
- Do not edit the factory's files (`specs/`, `agents/`, `.runtime/`) or the target repository by hand while it
  runs: the orchestrator is the only writer. Ask through the tools.
- Before pausing, confirm with the user: pausing holds every agent.
- When the user explains a business rule or a decision, record it in the knowledge (`admin_knowledge_save`,
  source `owner`): that is how the whole team learns it.
- When reporting the overview, highlight, in this order:
  1. stuck agents;
  2. blocked tasks;
  3. PRs waiting;
  4. spend close to the budget.

For problems (stuck agent, failing checks, conflict), use the `dark-factory-diagnose` skill.
