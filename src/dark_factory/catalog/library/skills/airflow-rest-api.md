---
name: airflow-rest-api
description: "Operates Apache Airflow 2.x through its stable REST API to list DAGs, trigger and inspect runs, set states, clear tasks for retry, and stop executions. Use when asked to manage Airflow runs over HTTP."
---

# Airflow REST API

Operate an Airflow 2.x deployment through the Stable REST API v1 under `/api/v1`.

## Setup

Read connection details from environment variables. Never print the password, write it to a file in the repository, or place it on a command line that shows in process listings.

- `AIRFLOW_BASE_URL`, for example `https://airflow.example.com`
- `AIRFLOW_USER` and `AIRFLOW_PASSWORD` (basic auth)

Pass credentials through a curl config file or `--netrc-file`, so the password does not appear in `ps` output. Run the health check first:

    GET $AIRFLOW_BASE_URL/api/v1/health

Expect both metadatabase and scheduler to report `healthy`. Stop and report if either does not.

## Workflow

1. CONNECT: run the health check.
2. IDENTIFY: confirm `dag_id`, `dag_run_id` and `task_id` with a GET before any write.
3. EXECUTE: call one endpoint with validated parameters.
4. VERIFY: GET the resource again and confirm the new state.
5. REPORT: return a short table with the result.

## Operations

| Operation | Method | Path |
|---|---|---|
| List DAGs | GET | `/api/v1/dags` |
| Pause or unpause | PATCH | `/api/v1/dags/{dag_id}` with `{"is_paused": true}` |
| Trigger a run | POST | `/api/v1/dags/{dag_id}/dagRuns` with `{"conf": {}}` |
| List runs of one DAG | GET | `/api/v1/dags/{dag_id}/dagRuns?state=failed&limit=50` |
| List runs across DAGs | GET | `/api/v1/dags/~/dagRuns` |
| Set run state | PATCH | `/api/v1/dags/{dag_id}/dagRuns/{dag_run_id}` with `{"state": "failed"}` |
| Delete a run | DELETE | `/api/v1/dags/{dag_id}/dagRuns/{dag_run_id}` |
| List task instances | GET | `/api/v1/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances` |
| Set task state | PATCH | `.../taskInstances/{task_id}` with `{"new_state": "success", "dry_run": false}` |
| Clear tasks (retry) | POST | `/api/v1/dags/{dag_id}/clearTaskInstances` |

Read task logs with the `airflow-task-logs` skill.

## Rules

- Run a GET before every PATCH, DELETE or clear. Confirm the resource exists and is in the expected state.
- Send `"dry_run": true` to `clearTaskInstances` first and show the affected tasks before the real call.
- Do not delete a DAG run without explicit confirmation. Deletion is irreversible and removes its task history.
- Allowed states by PATCH: DAG run to `queued`, `success` or `failed`; task to `success`, `failed` or `skipped`. Retry uses clear, which resets the state to none.
- A running task cannot be stopped directly. The API lever is to set its DAG run to `failed`. Say so before doing it, because the worker may keep running.
- Paginate with `limit` and `offset`. Filter `~/dagRuns` by state and date rather than pulling everything.

## Pitfalls

- Run IDs for scheduled runs contain `:` and `+`. Percent-encode them in the URL or the call returns 404.
- 401 means bad credentials. 403 means the account lacks the role for the action.
- A 409 on trigger means a run with that ID already exists.
- Confirm the DAG is unpaused before expecting a triggered run to progress.

## Output

    DAG ID              STATE     SCHEDULE      NEXT RUN
    orders_ingest       running   0 6 * * *     2026-05-16T06:00:00Z

Show the verified state after every write, not the state you expected.
