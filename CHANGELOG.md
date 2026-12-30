# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed
- On a phone, Specs, Subagents, Factory, Metrics and Knowledge no longer scroll sideways.
- The legend of a spec's history no longer floats over the menu.

### Added
- A skill can be a folder, `skills/<name>/`, with `SKILL.md` and its references and scripts. **Skills → Import
  folder** brings one from GitHub or from a folder of the machine: every file can be read first, the version is
  pinned, nothing is executed, and members can be chosen on the way in.
- MCP tool `skill_read`: an agent reads its skills and their files.
- "Needs you" screen (`/api/inbox`): questions, drafts to start, merges to approve, specs stopped by the budget,
  blocked tasks, stuck agents, a paused factory and the budget warning in one list, with the action beside each one.
- `sandbox.readable` in the factory's configuration lists folders outside the factory that every agent may read and never write, for example a folder of specs kept elsewhere.
- Leadership roles as library subagents: `product-owner`, `pmo` and `gerente-de-projetos`. All are
  optional. The person who configures the factory declares which roles exist, who manages whom, and who validates.
- `spec-specialist` writes specs inside the factory with the quality standard of a reference spec (verifiable
  requirements, grounded facts, one commit per task, definition of done). It replaces `spec-writer-specialist`.
- The Kanban board holds cards and epics that are not spec tasks. `board_create`, `board_update` and `board_list` are tools for any agent; the owner creates and moves them from the board, with a status select and a new-item form. A new library skill explains when an agent opens a card or an epic.
- A library skill, `escrita-de-spec`, lets any agent write a spec with the same structure, evidence markers and quality bar as the spec specialist, without needing that agent.

### Changed
- An agent's context carries only the name and description of its skills, which it reads when the work asks for
  them, instead of every skill whole. A skill without a description still goes in whole.
- The panel has a side menu in place of the thirteen header tabs: seven places, with the related screens as tabs
  above each one. It shows the team with who is working or stuck and the factory's state, collapses to icons and
  becomes a drawer on a phone. New look: warm graphite, a copper accent and the Manrope font, shipped with the
  package (SIL Open Font License). The open-questions badge is replaced by the count beside "Needs you".
- The chat folds the tool calls of an agent's turn into one collapsible block, with a count and the tool names. Expanded, it lists each call as before.
- Agent messages in the chat render Markdown: tables, bold and italics, nested lists, code blocks, links, quotes and rules. Text is escaped first.
- Open questions show as a count in the header instead of a panel over every screen. Clicking it opens the
  chat, where the question is answered.
- The Files tab shows the factory's folders as a collapsible tree with a filter, file-type icons, expand and collapse all, and a Markdown viewer.
- The 24 library roles and 9 library skills are written in pt-BR, the language of the factory that uses them.
  Names, identifiers, tool names, code blocks and structure are unchanged. A factory in English translates the
  roles and skills it uses. The language guard allows `catalog/library/roles/` and `catalog/library/skills/`.
- The library roles are the roles of the synapseAI factory, in pt-BR: 25 roles replaced or added (`code-reviewer` and
  `curador` are new). The leadership roles keep their approved versions.
- The library roles follow the agent template: every role has Objetivo, Procedimento, Critérios de Qualidade,
  Formato de Resposta and Limites. Text was moved under those headings, not rewritten. Sections with no source in
  the original role are marked `[REVISAR]` for review.
- Shipped rules and leadership roles no longer assume a fixed Supervisor.
- `found` no longer lists roles from a target repository (`.claude/agents`, `.cursor/agents`, `.opencode/agent(s)`,
  `.gemini/agents`): roles come from the factory and the library.
- Every agent is told to search the knowledge base first whenever it needs context, not only before business or architecture decisions.
- The `librarian` role is `curador`, the Curator in the feature and refactor team templates.
- `curator` in `FACTORY.md` names the agent that curates the knowledge base after each merge. The role name no longer decides it: an agent with the curator role is not notified unless it is declared there. With none declared, the empty-knowledge warning says so instead of asking to hire one.

### Removed
- The English `librarian` and `code-reviewer` templates in the product: the library versions replace them.
- `dev`, `qa`, `reviewer` and `supervisor` leave the library. They are not used by the product or by the synapseAI factory.
- The built-in `spec-writer` template. `spec-specialist` (library) is the spec writing role.

## [0.18.0] - 2026-12-28

### Added

- **Agent template.** A factory can keep one template (`templates/agent.md`) that every subagent created in it must
  follow: each level-2 heading of the template is a section the subagent must have, and a heading marked
  `(optional)` may be left out. Set it with `dark-factory role template set <file>`, inspect it with
  `role template show`, remove it with `role template clear`, or use the **Agent template** button on the Subagents
  screen. New subagents start from the template body, and creating, uploading, editing or duplicating a subagent
  is refused, with the missing sections named, when it does not follow the template. Subagents the factory already
  has are not changed. Ready-made library entries are copied as they are.

## [0.17.2] - 2026-12-28

### Fixed

- **Library entries restored to full content.** The 0.17.0 and 0.17.1 subagents and skills were condensed too far: quality
  checklists, roadmaps, code patterns, response formats and error recovery were lost. Each entry now keeps every section
  of its source, rewritten in English and without the team's names, paths or Claude-only tool calls. Three subagents
  (code-review-specialist, spec-writer-specialist, build-agent) and two Airflow skills (airflow-persist,
  airflow-register) are now included, generalized.

## [0.17.1] - 2026-12-28

### Added

- **`dark-factory skill library`** lists the ready-made skills that ship with Dark Factory and whether the factory has
  them; **`dark-factory skill add <name>`** copies one into the factory. Subagents are already available through
  `dark-factory role templates` and `dark-factory role new <name> --template <name>`.

## [0.17.0] - 2026-12-28

A library of subagents and skills that ships with Dark Factory.

### Added

- **Library**: 22 ready-made subagents (development, quality, Airflow, Azure DevOps, business analysis, communication,
  planning, knowledge base and the workflow phases) and 7 skills (Airflow REST API and task logs, archflow, Azure
  DevOps, dbt medallion layers, frontend design, skill creation). They come with the installation and take no space
  in a factory until added: **Subagents** and **Skills** show a *Library* section with an **Adicionar** button, and
  `GET /api/roles/templates`, `GET /api/skills/library` and `POST /api/skills/library/{name}` list and add them.
  The subagent library is the one `dark-factory role new --template` and the admin MCP already use.

## [0.16.0] - 2026-12-27

Six tabs redesigned.

### Added

- **Hierarchy** (was Runs): the org chart on a canvas with zoom (buttons or Ctrl + wheel), pan and **Fit to screen**;
  each card shows the member's task, context bar, cost, subagent and model. The live trace is collapsed below it and
  opens only when you ask.
- **Team**: member cards with search and a Working/Stuck filter; **+ Add member** and editing open a side panel with
  tabs (Profile, Subagent, Model, Tools, Personality, Memory). Skills and MCPs are toggles, with links to manage them
  and a note when the factory has none yet.
- **Subagents** (was Roles): a list with search and an editor with Edit/Preview, Duplicate, Delete and Save.
- **Skills**: cards with search, an In use/Unused filter and a delete button on each card; **Browse…** replaces
  Upload .md.
- **MCPs**: cards with the type, the target and a status (**ready** or **missing variable**). `GET /api/mcps` now
  lists each `${NAME}` with whether it is defined.
- **Knowledge**: four ways to feed it at the top: ask in the Chat, connect folders of Markdown
  (`POST/DELETE /api/knowledge/external`, `GET /api/knowledge/sources`), import `.md` notes
  (`POST /api/knowledge/notes`) and map the code (`POST /api/knowledge/map-code`).

### Changed

- What exists on this machine but not in the factory shows as a banner, only when there is something to import,
  instead of the "Found on this machine" section.
- PT-BR: Team is now "Equipe", Runs "Hierarquia", Roles "Subagentes"; "Hire" became "Add member" in the panel.

## [0.15.0] - 2026-12-27

Chat conversations.

### Added

- **Conversation history in the Chat:** a bar on top shows the current conversation; **New chat** (or `/new`) starts
  an empty one and keeps the current one in the **History** (or `/resume`), where you open an earlier conversation
  (its assistant session resumes) or delete one. API: `GET/POST /api/chat/conversations`,
  `POST /api/chat/conversations/{id}/open`, `DELETE /api/chat/conversations/{id}`.

### Changed

- **The assistant answers in the panel's language** (Portuguese when the panel is in PT-BR), not in the factory's;
  a change of language restarts the CLI on the same session. The agents still write in the factory's `language`.
- `POST /api/assistant/reset` is gone: use `POST /api/chat/conversations`.

## [0.14.0] - 2026-12-27

A new panel header.

### Changed

- **One bar:** the factory name, the tabs and the actions fit in one 56 px row on a wide screen.
- **Status chip in place of "Pause factory":** shows Running (and how many agents are working) or Paused, with the
  spending against the budget; a click pauses or resumes.
- **"+ New" menu:** Request and Agent (hire) in one button.
- **Compact language button** (globe and code) with a menu of the languages.

## [0.13.0] - 2026-12-27

A new Chat.

### Changed

- **The Chat fills the window and only the conversation scrolls**; the message box stays at the bottom.
- **No side panel:** the assistant's CLI, model and permission mode are chosen in the message box, as in a CLI:
  `/cli`, `/model` and `/permissions` open the list with the current one marked, Shift+Tab cycles the mode and `/new`
  starts a new conversation. `@` lists the agents. A status line under the box shows the mode, CLI, model, team and
  spending.
- **Who said what:** each sender has a colored avatar, name and role, and consecutive messages share one header;
  your messages sit on the right. The assistant's tool steps show as a compact list, expandable to their input.
- **Live activity:** while the assistant or an agent works, a row above the message box shows what it is doing (its
  last tool or line) and for how long.
- Flow notices are thin timeline lines; permission and question cards stand out.
- In Portuguese, Knowledge is now **Cérebro**.

## [0.12.0] - 2026-12-27

Dark Factory in Portuguese.

### Added

- **English or Brazilian Portuguese for the product's own text:** the panel (menus, buttons, forms, Chat notices,
  confirmations and errors), the terminal (messages, questions and `--help`) and the errors of the rules.
  - Panel: a language selector at the top right, kept in the browser; the default follows the machine and then the
    factory's `language`.
  - Terminal: `dark-factory language pt-BR|en|auto`, or `DARK_FACTORY_LANG` for one command; the system locale
    otherwise.
  - Errors come back in the language of whoever asked: the panel sends its language with each request.
- Translations live in `src/dark_factory/i18n/<language>/*.json`, keyed by the English text; a test checks that
  every marked text has its translation with the same placeholders.
- Established terms stay in English in Portuguese too: Chat, Specs, Board, Runs, MCPs, Skills, Roles, Merge, PR,
  Commit, Worktree, Supervisor and QA.
- The panel header wraps its buttons as a group, so longer labels never hide menu items.

### Unchanged

- What the agents read (MCP tools, prompts, roles) stays in English; their work keeps following the factory's
  `language`. Code, files, commands and docs stay in English.
- JSON outputs and the CSV export stay in English: they are data formats.

## [0.11.1] - 2026-12-27

### Changed

- Roles, skills and MCP servers can always be deleted from the panel. Deleting a role that agents use asks which
  role they take instead (`--replace-with` in the CLI, `replace_with` in the admin MCP). Deleting a skill or MCP
  server that agents have, after confirming, also takes it out of them (`--detach`, `detach`). A skill listed only
  in FACTORY.md leaves that list.
- **New role** in the panel starts blank. The generic role templates no longer show there; they stay in the
  terminal (`role new --template`) and the admin MCP.

### Fixed

- Removing an agent (Team) or a role, skill or MCP server showed "Unexpected end of JSON input": the panel read
  the empty answer of a removal as JSON. The removal itself worked.

## [0.11.0] - 2026-12-27

One conversation with the whole factory.

### Added

- **Chat tab, the new home screen.** A single conversation with the factory: your messages, the assistant's
  answers with collapsible tool calls, replies of the agents you mention, their questions with an answer box,
  and short notices (requests, drafts, delivered tasks, PRs, merges, stuck agents, budgets) linking to each
  agent's thread and each spec's timeline.
- **The assistant is a real CLI session.** Claude Code, Cursor, OpenCode or Antigravity, unmodified, in the
  factory folder with the admin MCP and the factory's skills; you pick the CLI, the model and its own permission
  mode (side panel, `PUT /api/assistant` or `dark-factory assistant`). The session resumes after a restart; **New
  conversation** starts a fresh one. It is not part of the team.
- **Allow / Deny in the chat.** Claude Code (through a permission prompt tool) and Antigravity (through ACP) ask
  you before what their mode does not allow, and wait for your answer.
- **@mentions.** Typing `@` completes the agents' names; `@Name` delivers the message straight to that agent and
  its reply comes back to the conversation.
- **Requests without a fixed Supervisor.** A request names who takes it (`to`) and, optionally, a spec writer
  (`writer`) who drafts the spec for them: `submit_request(to, writer)`, `dark-factory request --to --writer`,
  the New request form and the Chat's assistant, which picks them from the team (the agent whose role or about
  covers the work, or its manager). The draft waits for your **Start** (or `admin_start_spec`); **Ask for
  changes** sends it back (`revise_draft`).
- **An agent can do its own spec.** The agent given a request creates the spec; with no reports, it creates the
  tasks for itself and integrates its own work.

### Changed

- The Supervisor is optional: requests that name nobody go to it, and without one a request must name who takes
  it. The setup banner, `doctor` and the docs say so.
- Without a PR reviewer, the merge waits for your **Approve merge** in the Chat; an assistant running unattended
  (`bypassPermissions` in Claude Code, `force` in Cursor) approves it and tells you.
- `admin_list_agents` shows what each agent is about and who is the Supervisor.

### Fixed

- A spec writer and the owner of the spec it drafted can message each other while the spec is open.
- Without a Supervisor, the flow's notices (failed merge, PR problems, merged) go to the spec owner.
- `get_spec` says how to read the project's code before the agent has a worktree.
- A project created with `--new-project` on a local repository takes the merge into its checked-out `main`;
  another local target that refuses the push says how to fix it, instead of blaming a host policy.

## [0.10.0] - 2026-12-27

Build the team yourself, from what you already use.

### Added

- **Import from this machine.** The subagents, `SKILL.md` skills and MCP servers already in Claude Code, Cursor,
  OpenCode and Antigravity (your user folders and the target repository) are listed in the Roles, Skills and MCPs
  tabs, `dark-factory found` and the admin MCP, and imported as copies the factory owns. An imported MCP server
  never carries a secret: literal keys become `${NAME}` placeholders and the import names the variables to define.
- **Roles tab:** new role (blank or from a template: supervisor, dev, code-reviewer, reviewer, qa, librarian and the
  new spec-writer), upload a `.md`, delete an unused role. CLI: `role templates`, `role new`, `role import`,
  `role delete`.
- **Skills tab and `dark-factory skill`:** the factory's skills in `skills/<name>.md`; write, upload, edit and
  delete. A skill's body now goes into the context of every agent that has it.
- **MCPs tab and `dark-factory mcp`:** http and stdio MCP servers; a literal secret is refused (write `${NAME}`),
  and placeholders are filled from the environment when the agent's session starts.
- **Remove an agent** (panel, `dark-factory agent remove`, `admin_remove_agent`): the session, worktree and files
  go, and the name stays in the history. Refused while the agent has reports or open work.
- **Supervisor choice:** `dark-factory supervisor <name>`, `admin_set_supervisor` and the Supervisor field next to
  the validators in the panel.
- **Build the team with your AI:** 13 new admin MCP tools (`admin_found_on_machine`, `admin_import`,
  `admin_role_templates`, `admin_new_role`, `admin_delete_role`, `admin_list_skills`, `admin_save_skill`,
  `admin_delete_skill`, `admin_list_mcps`, `admin_save_mcp`, `admin_delete_mcp`, `admin_set_supervisor`,
  `admin_remove_agent`); `/df-team` and `/df-start` walk through building a team from scratch.
- A banner in the panel says what the factory still lacks (agents, a Supervisor) and which validators are missing.

### Changed

- **A new factory starts clean:** no agents and no roles unless `--team` names a template. `quickstart` asks for
  the team and offers to start clean.
- **Validators are optional.** Without a code reviewer, tasks are integrated without code review; without a PR
  reviewer, the owner approves every merge. Requests are refused only when there is no Supervisor.
- Agent names are unique in the factory.
- The role list shows only the factory's roles; the built-in ones are templates (old factories keep resolving them).
- The agent editor offers skills and MCP servers as checkboxes from the factory's catalogs, instead of free text.
- `dismiss_agent` removes the agent instead of disabling it; the Supervisor and the validators are removed only by
  the owner.
- The Files tab shows each agent folder with the agent's name.

## [0.9.3] - 2026-12-26

### Fixed

- Antigravity's MCP calls showed in the timeline as `call_mcp_tool`. They now show as `mcp__<server>__<tool>`, with
  the tool's own arguments, as Claude Code names them.

### Documentation

- The how-it-works diagram shows the code review of each task and the parallel QA and PR review.
- Known limitations: the whole-process sandbox of Cursor and Antigravity is untested on macOS.

## [0.9.2] - 2026-12-26

### Fixed

- Cursor agents could write files anywhere outside their folder with the file tool: Cursor's deny rules always win
  over allow rules, so they cannot say "write only here". From the `rules` level the whole Cursor process now runs in
  the operating system's sandbox, like Antigravity (Linux needs bubblewrap; `doctor` and `serve` say so). Its login,
  chats and chat locks stay writable, so `--resume` keeps working.
- OpenCode agents worked in the wrong folder: OpenCode takes its project root from `PWD`, which the agent inherited
  from the factory process. Every provider process now gets `PWD` set to the folder it starts in.

## [0.9.1] - 2026-12-26

### Fixed

- Claude Code agents could write files outside their folder with the Write and Edit tools (for example in
  `/tmp`): under `bypassPermissions` only paths named by an `Edit` rule were refused. The settings now turn on
  `blockWritesOutsideWorkingDirectories`, with the agent's temp folder as a working directory. Found in a real
  run: a QA wrote a probe script to a temp folder outside its own.

## [0.9.0] - 2026-12-26

### Added
- **Validators per spec.** The factory has three groups, `code_reviewers`, `qa` and `reviewers`, and each spec
  picks its own from them, each with a focus ("business rules", "React"). The owner names them in the request
  (`dark-factory request --code-reviewer "Name: focus" --qa ... --reviewer ... [--no-qa] [--generic]`, the panel
  form, the API or the admin MCP `submit_request`), or the agent picks them with `create_spec`; with nothing said,
  it asks the owner. `set_spec_validators` changes them before their stage starts.
- **Code review of every task**, before it is integrated: the spec's code reviewers decide with `code_review`;
  changes go back to the developer and, after the fix, only who asked looks again. A new `code-reviewer` role, and
  every new factory and team template gets a Code Reviewer.
- **QA and PR review in parallel**: every QA and every PR reviewer of the spec decides, and everyone must
  approve. A rejection creates the fix tasks at once, and after them only who rejected decides again. Each PR
  reviewer's review is recorded on the PR with their name. `no_qa` skips the QA agents for a simple spec.
- **Questions for the owner.** `ask_owner` lets an agent ask you; the question shows up at the top of the panel,
  in `dark-factory questions`, in the admin MCP (`open_questions`) and as the `question` notification. Answer with
  the panel, `dark-factory answer Q-001 "..."` or `answer_question`, and it reaches the agent as a message from you.
  An agent waiting for an answer is not counted as idle.
- Edit the validator groups on the **Factory** screen, with `dark-factory agent hire ... --validator-of qa`, the
  admin MCP `admin_set_validators` or an agent's `hire_agent(validator_of=...)`. The spec cards show each
  validator with its focus and verdict, and the admin overview shows who a spec is waiting on.

### Changed
- `FACTORY.md` writes `code_reviewers`, `qa` and `reviewers` as lists; the 0.8 `qa: <uuid>` and
  `reviewer: <uuid>` are read as groups of one.
- `create_spec` refuses a spec nobody said who validates, and a factory without a code reviewer creates no specs
  (`doctor` warns). The `supervisor`, `code-reviewer`, `qa` and `reviewer` roles are built in, so a factory created
  before 0.9 can hire them.
- A stage that comes back after everyone approved it (a failed merge check, the owner's rejection, a task whose
  approved code changed) asks everyone again.

## [0.8.2] - 2026-12-26

### Changed
- The product is named **Dark Factory** in the UI, the dashboard, the `serve` banner and the PRs it opens; the
  package, the command and the repository keep their names. The README opens with a banner, shows the flow and the
  hierarchy as images (they also render on PyPI, unlike the Mermaid diagrams) and has screenshots of a real run.
- Every other label says **Dark Factory** too: the notices agents receive (`[Dark Factory] ...`), the commit author,
  the CLI help, the dashboard title, the agents' rules, the admin MCP and the Claude Code and Cursor commands and skills.
  Internal ids (the `dark_factory` sender in message files, the module and the package) stay as they are.
- The repository moved to `FERRARINI1234/dark-factory`; every link points there (GitHub redirects the old one).

### Fixed
- A Claude Code manager could not read the integration worktree at the `rules` and `sandbox` levels, so every
  conflict on the sync with the base got stuck: Claude Code ignores an additional directory that does not exist
  when the session starts, and the first spec's integration worktree only appears later. The folder now exists
  before any session opens.

## [0.8.1] - 2026-12-26

### Fixed
- Package metadata for the first PyPI release: the package is `dark-factory-cli` (PyPI refuses `dark-factory`,
  too close to an existing project; the command stays `dark-factory`), the description lists all four providers,
  and the README links point to GitHub, so they work on the PyPI page.

## [0.8.0] - 2026-12-26

### Added
- **Antigravity provider** (`provider: antigravity`, CLI `agy`, Gemini models), over the Agent Client Protocol
  (`agy acp`): the factory's MCPs and the composed context per session, the model per session, resume with
  `session/load`, tokens and context window per turn, cost estimated from `prices_usd_per_mtok`. The factory
  answers its permission requests and refuses the denied commands. Its file tools ignore rules, so from the
  `rules` level it runs in the system sandbox; `serve` refuses to start without it, and `doctor` says why.
  `doctor`, `check-providers`, the quickstart and the panel know it.

### Fixed
- A request with an unknown priority is refused: the CLI lists `low`, `normal` and `high`, the API answers 422
  and the admin MCP returns the error.
- The specs' integration worktrees (`worktrees/integration/`), which the factory hands to QA, the PR reviewer and
  whoever resolves a conflict, were denied to every agent by the isolation boundary. Now every agent reads them,
  and managers (agents with reports), QA and the PR reviewer also write there.
- New factory MCP tool `task_diff`: the reviewer (or the assignee) sees what the assignee's branch adds to the
  spec branch, plus what was left uncommitted. Reviews no longer depend on git in a shell, which the `sandbox`
  level does not allow for another agent's branch.
- A task whose work is not in the repository (a knowledge map, an analysis) no longer stalls its spec: the
  reviewer ends it with `integrate_task(without_changes=true)`, done without a commit (`without_changes: true`
  in the task). It is refused when the assignee's worktree has changes, so no work is lost.
- At the `sandbox` level, git works in the agent's worktree: the system sandbox lets git read and write the
  factory's shared clone (`repo/`), where a worktree keeps its objects, refs and index. Before, no agent could
  commit inside the sandbox. The file tools still cannot read `repo/`.
- A PR the host squashed or rebased on merge keeps its history: the merge commit comes from the host (GitHub
  `mergeCommit`, Azure DevOps `lastMergeCommit`), and the trace, the history API (`trace.squashed`), the UI and
  the knowledge note say that the task commits are kept in the PR.
- `dark-factory migrate` reports an old per-project install (`connect --project`) in the target repository and
  the command that replaces it.

## [0.7.0] - 2026-12-25

### Changed
- **Breaking:** everything is in English with simple business names: code, file format, CLI, MCP tools, API,
  UI, skills and commands. The glossary: factory, agent (was persona), role (was base agent), manager and
  reports, request (was demand), spec, task, checks (was gate), Reviewer, owner approval, budget (was cap),
  board, history and trace (was lineage), report, runs, team, knowledge (was brain), Librarian, pause and
  resume. The old command names, flags, API routes, MCP tools and fields are gone, with no aliases.
- A 0.6 factory migrates automatically when it is opened (folders, files, front matter, knowledge links and
  relations, `.runtime` files and the old Claude Code and Cursor skills and commands), with the commit
  `migrate to 0.7 format`; `dark-factory migrate [--factory] [--dry-run]` does it by hand. The factory
  repository must have no uncommitted changes.
- Task status `block` is now `blocked` (also the folder `tasks/blocked/`).
- `README.pt-BR.md` and `tests/README.pt-BR.md` were removed; the documentation is in English only.
- Delivery report counts every pull request opening (a new PR, or the same one reopened after being closed) and
  every close without merge; going back to review with the same PR open is not a new opening.
- Delivery report takes the requester's time zone (`tz`, an IANA name; the UI sends the browser's) for
  date-only bounds and for weeks, instead of the server's.
- Exporting the report checks the response first: an error is shown on the page instead of being saved as the
  file.
- The history note of a merged spec (`knowledge/history/<spec>.md`) lists the commit of each task, the PR and
  the merge commit, so an agent can find where something was done.
- The spec's History page opens with a **Trace**: the spec, its pull request and, for each task, the commit
  that implemented it, with links. The full commit list, superseded attempts included, moves to a collapsed
  "All commits" section. `GET /api/specs/{id}/history` gains a `trace` field and `dark-factory spec history`
  prints the trace as a tree.
- Board: a task is stalled when neither the task nor its assignee shows activity past the limit (a turn in
  progress or a finished turn counts) and never while its checks run; long silent work no longer shows as
  stalled.

### Added
- Factory `language` (e.g. `en`, `pt-BR`): the agents write specs, tasks, commit messages, pull requests,
  knowledge notes and messages in it. New factories take it from the system locale
  (`quickstart --language`, `factory new --language`); migrated factories get `pt-BR`.
- Delivery report compares each number with the previous period of the same length (▲/▼ on the cards, a
  `previous` field in `GET /api/report` and a line in the Markdown export). "All" has no previous period.

## [0.6.0] - 2026-12-24

### Added
- Task board: a **Quadro** tab with all tasks of all open specs in four columns, live, with the time in the
  column, running gates and what is stalled (derived from the turn timeout and `ociosidade_max_h`, or a stuck
  owner), filters, swimlanes and a task drawer with its history and a chat button. Also `GET /api/quadro`,
  `dark-factory quadro` and the admin MCP tool `admin_quadro`.
- Spec lineage: a page per spec (`#/specs/SPEC-012/lineage`) with its numbers, its path from demand to merge,
  each task over time and the commits, including the replaced ones and why. Commits are recorded in the spec
  timeline as they happen (attempt, integration, rebase, merge), so the lineage survives the cleanup after the
  merge. Also `GET /api/specs/{id}/lineage`, `dark-factory spec lineage` and `admin_lineage_spec`.
- Delivery report: a **Relatório** tab with how much the factory delivered in a period (7, 30, 90 days or all
  time): specs delivered (by merge date) and opened, pull requests opened, merged and closed without merge,
  approval on the first review, median demand → merge, cost, pull requests per week, where the time of the specs
  goes and the delivered specs, each linked to its lineage. Exports to CSV and Markdown. Also
  `GET /api/relatorio` (`.csv`, `.md`), `dark-factory relatorio` and `admin_relatorio`.
- The header stays on one line on desktop and wraps on narrow screens instead of overflowing.
- New commits carry a `Factory-Spec` trailer next to `Factory-Task`.
- Gates publish a `gate_inicio` event when they start; a gate that breaks or is cancelled publishes
  `gate_abortado` (not counted as a failure) and a cancelled gate's process is killed instead of left running.

## [0.5.0] - 2026-12-24

### Added
- Process handling through `psutil` (Linux and macOS), retries for pending deliveries and a clear error for
  unknown recipients; CI runs on macOS too.
- Idle personas wait in `aguardando_ordens`; after `ociosidade_max_h` their superior is told and may dismiss them.
- Isolation without containers: levels `nenhum`, `regras` (CLI rules, the default) and `sandbox` (bubblewrap on
  Linux, Seatbelt on macOS). Worktrees moved to `worktrees/<persona>/<spec>`, so a persona no longer sees the
  others' work. See `docs/ISOLATION.md`.
- `dark-factory verificar-provedores`: contract check of each installed agent CLI; `doctor` warns when the
  installed version differs from the validated one.
- Metrics by persona, model and provider (tasks, returns, approval rate, cost and time per task) in the CLI,
  the API, the admin MCP and a new UI tab.
- Optional QA step before the PR, by a command, a QA persona or both.
- Team templates (`feature`, `bugfix`, `refatoracao`) for `factory new --modelo` and the admin MCP.
- Per-spec timeline (`status --spec X --linha`, a UI drawer, the history note in the brain).
- Notifications to Slack, Discord, Teams, ntfy or any webhook, plus browser notifications.
- Merge approval modes: `automatica` (default), `dono` (the owner approves in the UI, CLI or MCP) and `host`
  (the owner merges on GitHub or Azure DevOps and the factory follows).
- Per-spec spending cap: the spec that reaches it stops alone; `dark-factory spec liberar` raises it.
- `dark-factory quickstart` (interactive, `--sim`, or `--detectar --json` for IDE assistants) and the
  `/df-iniciar` command for Claude Code and Cursor.
- Contribution docs in English: `CONTRIBUTING.md`, `docs/ARCHITECTURE.md`, `docs/NEW_PROVIDER.md`,
  `SECURITY.md`, `CODE_OF_CONDUCT.md`, issue and PR templates.
- Release workflow with Trusted Publishing to TestPyPI and PyPI.
- OpenCode as a third provider (`opencode run --format json`), on a shared per-turn adapter base also used by
  Cursor; demoted to `regras` at the `sandbox` level, like Cursor.
- Demands from anywhere: `dark-factory demanda "<free text>"` picks the factory named in the text, the one of
  the current folder or the only one, and asks otherwise; `--novo-projeto` creates the repository (local,
  GitHub or Azure DevOps) and the factory first; a cited issue (`#12`, GitHub or Azure DevOps URL) goes into
  the demand, the PR closes it and the factory comments on it.
- `dark-factory painel`: a read-only page with every factory on the machine, what waits for the owner and the
  summed cost; `status --fabricas` shows the same in text.
- README in English, with the Portuguese version in `README.pt-BR.md`.

### Security
- Gates no longer inherit the factory's environment: they get an allowlist (PATH, HOME, locale, tool paths) plus
  the names in `gates.ambiente`, so a test cannot print tokens into the log that goes back to a persona.
- Issue numbers are validated as digits before they reach the PR body, `gh` or `az`.
- The turn message goes after `--` for Cursor and OpenCode.
- `serve` warns when a persona runs below the factory's isolation level (Cursor and OpenCode at `sandbox`).

### Fixed
- Azure DevOps: reading a PR's state ignored the JSON output, so `aprovacao: host` never saw a merge.
- A merge that fails on a git or host error is retried by the watchdog instead of leaving the spec stuck in
  `aprovada`; a spec held by a host policy finishes when the PR is merged on the host.
- PR review and QA decisions recheck the spec's status inside the lock, so a repeated call cannot create
  duplicate tasks or a second vote.
- The per-turn adapter reads stderr while the turn runs (a noisy CLI could hang it) and turns any failure into
  an error that ends the session, instead of leaving the persona marked busy.
- A message held by the budget no longer counts as urgent.

## [0.4.0] - 2026-12-24

### Added
- The factory's brain: Markdown notes with a taxonomy, an in-memory graph, BM25 search with centrality, and
  context packs for prompts.
- MCP tools to read and write the brain, lint and gap reports, a Librarian persona and an optional Graphify
  integration for the code region.
- Brain lifecycle: bootstrap, a history note at each merge and capture during review.
- Persona personality and personal memory in four sections.
- A Brain tab in the UI, CLI commands and admin tools.

## [0.3.0] - 2026-12-24

### Added
- Skills and `/df-*` commands to run the factory from Claude Code or Cursor (`dark-factory conectar`).
- Factory panorama in the admin MCP and in `dark-factory status`.
- The Team tab creates, edits, deactivates and reactivates personas.

### Fixed
- A paused factory no longer reopens a session that dropped, and `stop` only kills a real `serve` process.

## [0.2.0] - 2026-12-23

### Added
- Specs always start from the current base and are rebased before the PR and the merge.
- Deterministic gates on each task integration and before the merge.
- Turn watchdog, automatic resume when the provider drops, and the `travada` state.
- `doctor` checks CLI versions; real reliability smoke test.

## [0.1.0] - 2026-12-23

### Added
- First version: domain and state machines in Markdown files, a git service with worktrees (one task = one
  commit), the agent catalog, Claude, Cursor and fake adapters, the factory MCP, the orchestrator, the spec
  flow up to the merge with local, GitHub and Azure DevOps hosts, REST + SSE API, the browser UI, the CLI and
  the admin MCP.

[Unreleased]: https://github.com/FERRARINI1234/dark-factory/compare/v0.15.0...HEAD
[0.15.0]: https://github.com/FERRARINI1234/dark-factory/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/FERRARINI1234/dark-factory/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/FERRARINI1234/dark-factory/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/FERRARINI1234/dark-factory/compare/v0.11.1...v0.12.0
[0.11.1]: https://github.com/FERRARINI1234/dark-factory/compare/v0.11.0...v0.11.1
[0.11.0]: https://github.com/FERRARINI1234/dark-factory/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/FERRARINI1234/dark-factory/compare/v0.9.3...v0.10.0
[0.9.3]: https://github.com/FERRARINI1234/dark-factory/compare/v0.9.2...v0.9.3
[0.9.2]: https://github.com/FERRARINI1234/dark-factory/compare/v0.9.1...v0.9.2
[0.9.1]: https://github.com/FERRARINI1234/dark-factory/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/FERRARINI1234/dark-factory/compare/v0.8.2...v0.9.0
[0.8.2]: https://github.com/FERRARINI1234/dark-factory/compare/v0.8.1...v0.8.2
[0.8.1]: https://github.com/FERRARINI1234/dark-factory/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/FERRARINI1234/dark-factory/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/FERRARINI1234/dark-factory/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/FERRARINI1234/dark-factory/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/FERRARINI1234/dark-factory/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/FERRARINI1234/dark-factory/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/FERRARINI1234/dark-factory/releases/tag/v0.3.0
[0.2.0]: https://github.com/FERRARINI1234/dark-factory/tree/7476fd5
[0.1.0]: https://github.com/FERRARINI1234/dark-factory/tree/7643ca6
