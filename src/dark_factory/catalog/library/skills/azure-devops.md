---
name: azure-devops
description: "Creates branches, sets branch protection policies, and creates, reviews and approves pull requests in Azure DevOps with the az CLI. Use when asked to protect a branch or handle a PR."
---

# Azure DevOps

Manage branches, branch policies and pull requests with the `az repos` and `az devops` commands.

## Prerequisites

- Azure CLI with the devops extension: `az extension add --name azure-devops`.
- Authenticate with a personal access token supplied through the environment (`AZURE_DEVOPS_EXT_PAT`) or `az devops login` reading from stdin. Never pass the token as a command argument or commit it.
- Set defaults once:

      az devops configure --defaults organization=https://dev.azure.com/<organization> project=<project>

- Token scopes: Code (read, write, manage) for branches and PRs; Project and Team (read, write, manage) and Security (manage) for policies and permissions. A 403 usually means a missing scope.
- Resolve IDs first. Policy commands need the repository GUID, not its name:

      az repos list --query "[].{name:name,id:id}" -o table

## 1. Branches

- Create from a commit:

      az repos ref create --name refs/heads/<branch> --object-id <sha> --repository <repo-id>

- List: `az repos ref list --filter heads/ --repository <repo-id>`.
- Delete only after confirming the branch and its tip SHA: `az repos ref delete --name refs/heads/<branch> --object-id <sha> --repository <repo-id>`.

## 2. Branch protection (one repository)

Goal: nobody pushes directly to the protected branch, and at least one approver is required.

1. List existing policies first: `az repos policy list --repository-id <repo-id> --branch <branch> -o table`. Do not create a duplicate of an existing policy.
2. Minimum approvers:

       az repos policy approver-count create --repository-id <repo-id> --branch <branch> \
         --blocking true --enabled true --minimum-approver-count 1 \
         --creator-vote-counts false --reset-on-source-push true

3. Required reviewer, when a named person must approve: `az repos policy required-reviewer create` with `--required-reviewer-ids <identity-id>` and `--blocking true`.
4. If a required-reviewer command is unavailable in the installed version, send the policy configuration JSON with `az devops invoke --area policy --resource configurations --http-method POST --api-version 7.1 --in-file <file>`.

Notes:
- `creator-vote-counts false` stops the author's own vote from satisfying the rule.
- Only `blocking true` enforces the rule. Advisory policies do not stop a merge.
- Bypass rights belong on the Git repository security namespace and go to a single owner account only when the user asks for it.

## 3. Pull requests

- Create:

      az repos pr create --repository <repo-id> --source-branch <feature> --target-branch <branch> \
        --title "<title>" --description "<body>" --reviewers <reviewer-id>

  Add `--draft true` for work in progress.
- Inspect: `az repos pr show --id <pr-id> -o json` and `az repos pr policy list --id <pr-id>`. Check status, draft flag, reviewers and policy results.
- Review: fetch the branch and read the diff locally with `git diff <target>...<source>`. Post comments through the pull request threads API when the CLI lacks a command for it.
- Approve only after a real review: `az repos pr set-vote --id <pr-id> --vote approve`. Other votes: `approve-with-suggestions`, `wait-for-author`, `reject`, `reset`.
- Complete (merge) only when the user asks: `az repos pr update --id <pr-id> --status completed --delete-source-branch true`.

## Rules

- Show the planned change, including the repository ID, branch and policy settings, and get confirmation before writing policies or permissions.
- Verify after each write by listing or showing the object again.
- Keep the operation idempotent: list, then create only what is missing.

## Pitfalls

- A repository name in place of its GUID fails with "object not found". Resolve the ID.
- An interrupted policy run can leave duplicates. List them and delete the extras with `az repos policy delete --id <policy-id> --yes`.
- Policy changes apply to new pushes and new pull requests. Existing approvals may survive or reset depending on `reset-on-source-push`.
- Organization creation rules sit in the identity tenant, not in this API. Report them as manual setup.

