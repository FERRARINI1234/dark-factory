---
name: airflow-rest-api
description: "REST operations on Apache Airflow 2.x (stable API v1): list, trigger, pause, stop, monitor and retry DAGs, DAG runs and task instances. Use when you must inspect or act on an Airflow instance over HTTP."
---

# Airflow REST API

Runs operations against the Apache Airflow Stable REST API v1 (Airflow 2.x).

## Configuration

Credentials come from the environment of the project (never hard-coded):

```bash
AIRFLOW_BASE_URL=<scheme>://<airflow-host>:8080
AIRFLOW_USER=<user>
AIRFLOW_PASSWORD=<password>
```

## Workflow

1. CONNECT: load the credentials and test `/api/v1/health`.
2. IDENTIFY: confirm dag_id, dag_run_id and task_id with a GET before any action.
3. EXECUTE: call the correct endpoint with validated parameters.
4. VERIFY: confirm the resulting state with a confirming GET.
5. REPORT: format a clear output for the analyst.

## Operation map

| Operation | Method | Endpoint |
|---|---|---|
| List DAGs | GET | `/api/v1/dags` |
| Pause DAG | PATCH | `/api/v1/dags/{dag_id}` |
| Trigger DAG | POST | `/api/v1/dags/{dag_id}/dagRuns` |
| List runs | GET | `/api/v1/dags/{dag_id}/dagRuns` |
| Runs of all DAGs | GET | `/api/v1/dags/~/dagRuns` |
| Stop run | PATCH | `/api/v1/dags/{dag_id}/dagRuns/{run_id}` |
| List tasks | GET | `.../dagRuns/{run_id}/taskInstances` |
| Mark task | PATCH | `.../taskInstances/{task_id}` |
| Retry task | POST | `/api/v1/dags/{dag_id}/clearTaskInstances` |
| Health | GET | `/api/v1/health` |

## Safety rules

- Always GET before PATCH or DELETE: confirm the resource exists and is in the expected state.
- Use `dry_run=true` before `clearTaskInstances` to see the impact before executing.
- Never DELETE a dagRun without explicit confirmation from the owner (use `ask_owner`): the operation is irreversible.
- Running tasks cannot be stopped through the API; the only way is to mark the DAG run as failed.

## States allowed through PATCH

```text
DAG Run:  queued | success | failed  (not: running)
Task:     success | failed | skipped (not: running, queued)
Retry:    use clearTaskInstances (resets the state to null)
```

## Output format

```text
DAG ID                                        STATE      SCHEDULE       NEXT RUN
ingest_customers                              running    0 6 * * *      2026-05-16T06:00:00Z
...
```
