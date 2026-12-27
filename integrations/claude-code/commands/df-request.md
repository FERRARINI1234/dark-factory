---
description: "Submit a request to a Dark Factory factory"
argument-hint: "<what you need>"
---

Use the `dark-factory-operate` skill.

1. **Which factory.** Run `dark-factory request` without `-f`: it picks the factory named in the request, the one for the current folder (the target repository or the factory folder), or the only one registered. If it lists options and asks for `-f`, ask the user which one in the chat and run it again with `-f <name>`.
2. **New project.** If the request is for something that does not exist yet, or no factory fits, propose:
   1. a name and where to create it: a local repository, or GitHub or Azure DevOps if the user wants;
   2. the team template (`feature` for something new);
   3. show the summary and ask for the go-ahead;
   4. once approved: `dark-factory request "<request>" --new-project <name> [--host github|azure] [--azure org/project] [--team feature]`, then start the factory in the background with `dark-factory serve -f <folder>`.
3. **Issue.** A reference in the request (`#12`, a GitHub issue URL or an Azure DevOps work item URL) is read by the command itself: the issue text goes into the request and the spec's PR closes it.

Before submitting, turn what the user asked for into a request with a short title, the goal, the context (files and modules, if known), the definition of done (with the tests that prove it) and what is out of scope. If the definition of done is missing, ask. Also ask who validates it (the code reviewer, the QA or no QA, the PR reviewer, each with a focus; or the generic ones) and pass it with `--code-reviewer`, `--qa`, `--reviewer`, `--no-qa` or `--generic`. Show the request to the user and, once approved, submit it: `dark-factory request "<title>" --text "<request>"` (with the MCP and a single factory, `submit_request` works too, with `issue` if there is one). Pass who takes it with `--to <agent>` (read the team with `dark-factory agent list`: the agent whose role covers it, or its manager; required when the factory has no Supervisor) and a spec writer, if the team has one, with `--writer <agent>`. At the end, say who will create the spec (and that a draft comes back to the panel's Chat for the user's ok) and how to follow it (`/df-status` or the UI).

The request is `$ARGUMENTS`.
