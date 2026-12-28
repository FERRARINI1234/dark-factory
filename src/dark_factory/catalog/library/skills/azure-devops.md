---
name: azure-devops
description: "Azure DevOps branch protection and organization permissions: blocking policy on main, required approver, owner bypass, restricting project creation, org-wide idempotent template. Use to protect one repo or all repos."
---

# Azure DevOps: Branch Policies and Permissions

Manages protection of the main branch, mandatory approvers and organization-level permissions. The policy script is the source of truth; where it differs from the written docs, the difference is noted.

## Prerequisites

- An Azure DevOps configuration step that resolves the context (organization, project, PAT) from a slug.
- A credentials file for that slug in the factory's secret store holding the PAT and context.
- A PAT with widened scopes: Code (read, write, manage), Project and Team (read, write, manage), Security (manage).
- Write access to the repository (requirements 1 to 3) and to the organization (requirement 4).
- Validate the PAT scopes before executing.

## Default policy applied

```
1. The main branch is blocked for direct commits.
2. A designated approver is the only mandatory approver.
3. The approver bypasses policies on their own PRs (creator-vote-counts=false plus a bypass permission).
4. Only the designated approver can create projects (organization-level permissions).
```

A fifth requirement, restricting who can create organizations, is not scriptable through the Azure DevOps API: it lives in the identity tenant policy and needs a manual runbook, once per tenant.

## Available operations

### 1. Apply protection of main on one repository

Documented CLI form:

```bash
az repos policy approver-count create \
  --repository <repo> --branch main \
  --minimum-approver-count 1 --creator-vote-counts false \
  --blocking true --enabled true
```

The script creates the same policy through the REST policy configurations endpoint (api-version 7.1) with:
- policy type id `fa4e907d-c16b-4a4c-9dfa-4906e5d171dd` (minimum reviewer count);
- `isEnabled: true`, `isBlocking: true` (blocking is required for enforcement, otherwise it is only a suggestion);
- settings: `minimumApproverCount: 1`, `creatorVoteCounts: false` (critical: the approver does not need their own vote), `allowDownvotes: false`, `resetOnPush: true`, `requireNoActiveComments: false`;
- scope: the repository id, ref `refs/heads/<branch>`, `matchKind: Exact`.

### 2. Define the mandatory approver

Documented CLI form:

```bash
az repos policy required-reviewer create \
  --repository <repo> --branch main \
  --required-reviewer-ids <approver-email>
```

The script uses a second policy configuration: type id `fd2167ab-b0be-447a-8ec8-39368250530e` (required reviewers), blocking and enabled, with `requiredReviewerIds: [<user-id>]`, empty `filenamePatterns`, and the same scope as above. The user id is resolved from the approver email by listing users and matching the mail address.

### 3. Grant policy bypass to the approver

Intent: let the approver complete PRs without being bound by their own policies (permission "PullRequestBypassPolicy", bit 16 in the git repositories security namespace `2e9eb7ed-3c0a-47d4-87c1-0ff7f726cbe7`, token starting with `repoV2/`). Documented CLI form:

```bash
az devops security permission update \
  --namespace-id 2e9eb7ed-3c0a-47d4-87c1-0ff7f726cbe7 \
  --token "repoV2/..." --allow-bit 16 --user <approver-email>
```

Important: in the script this function is NOT implemented. It returns `skipped_cli_limitation` because resolving descriptors through the CLI is complex. Bypass is only partially achieved through `creatorVoteCounts=false`. Do not report the bypass permission as granted.

### 4. Restrict project creation (organization level)

Only the designated approver can create projects. Needs organization administrator rights.

```bash
az devops security permission update \
  --namespace-id 4ae0db5d-8437-4ee8-a18b-1f6fb38bd34c \
  --token '$ PROJECT_COLLECTION' --deny-bit 1 --group-id Contributors
```

The script resolves the descriptor of the Contributors group, then (1) denies bit 1 (CreateNewProjects) to that group, treating an "already" message as already denied, and (2) allows bit 1 to the approver by email, using subject-based updates. It returns status `restricted_to_user`.

## Scripted entry points

Functions: apply branch protection, set required reviewer, grant bypass, restrict project creation, apply org template. They take a slug, a repo name (as listed, with its `.git` suffix), a branch (default main) and the approver email.

```python
# Protect one repo
apply_branch_protection(slug=<slug>, repo=<repo>, branch='main', approver=<approver-email>)

# Protect every repo of the organization, excluding some
apply_org_template(slug=<slug>, approver=<approver-email>, exclude_repos=['archived-repo'])

# Restrict project creation
restrict_project_creation(slug=<slug>, allowed_user=<approver-email>)
```

Command line: an `apply` subcommand (`--repo`, `--slug`, `--approver`, `--branch`) for one repository and a `template` subcommand (`--slug`, `--approver`, `--exclude` as a comma-separated list) for org-wide application. Exit code 1 when any repository fails.

## Org-wide template

`apply_org_template` lists all repositories of the project, skips the excluded ones, and for each repository applies branch protection and then the bypass step. It collects the result as `succeeded`, `failed` (with the error) and `skipped`. After the loop, when permissions are enabled (default), it restricts project creation once; an error there is only reported as a warning and does not fail the run. A failure in one repository does not stop the others. Safe to re-run periodically as maintenance, for example every quarter.

## Idempotency pattern

Documented behaviour: list first, create or update only when needed, never Deny (always Allow or leave neutral, unless explicit). Actual script behaviour: it does not list before creating the branch policies; it POSTs and treats an error containing "already exists" as `already_exists`. The policy listing helper (filter by ref `refs/heads/<branch>` and repository id) exists but is not wired into the apply path. If two active policies appear after an interrupted run, delete the duplicate manually through the REST API. Also, the project-creation step does deny the Contributors group, so "never Deny" is not strictly true for that operation.

## Restrictions and edge cases

| Case | Behaviour | Mitigation |
|---|---|---|
| Approver's own PR blocked indefinitely | With `creator-vote-counts=true` and at least 1 reviewer, the approver cannot self-approve | `creator-vote-counts=false` plus the bypass permission (the latter not scripted, see operation 3) |
| Duplicate policy on re-run | Creating a policy twice yields two active policies | Intended idempotency; the script relies on the "already exists" error |
| Repository id versus name | `az repos policy` needs the repository id (GUID) | The script resolves it with `az repos list` filtered by name |
| Insufficient PAT scopes | Security permission updates fail with 403 without Security (manage) | Validate PAT scopes first |
| Identity tenant policy (organization creation) | Not scriptable through the Azure DevOps REST API | Manual runbook, once per tenant |

## Troubleshooting

| Error | Cause | Action |
|---|---|---|
| `TF100026: Object not found` | Invalid repository id | Check `az repos list` |
| `403 Forbidden` | Insufficient PAT scopes | Widen the PAT in the Azure DevOps UI under personal access tokens |
| `TF201015: The policy configuration already exists` | Duplicate policy | Idempotency failed: list and delete through the REST API manually |
| `VSS_E_INVALID_USER` | Approver email invalid or not synchronized | Validate the user with `az devops user show --user-id` or `az devops user list` |
| `The input object is not valid` | Invalid GUID (repository, group, etc.) | Validate the resolved GUIDs with `az repos list --query` |
| Repository not found | Repo name without `.git` or wrong | Validate with `az repos list` |

## Not covered by the source

The source does not describe PR creation, review or approval commands, branch creation, or pipeline management; do not assume commands for them. It states only that the script passes the PAT through the Azure DevOps extension PAT environment variable and sets the organization and project defaults before each call.
