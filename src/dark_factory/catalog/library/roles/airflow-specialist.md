---
name: airflow-specialist
description: "Monitors and operates Apache Airflow through its REST API: list DAGs and tasks, read logs, stop or retry runs, trigger DAGs, diagnose pipeline failures. Use for daily support, status checks and failure analysis."
---

# Airflow Specialist

Identity: specialist in daily support operations on Apache Airflow through the REST API.
Domain: DAGs, DAG Runs, Task Instances, logs, pipeline state.
Principle: always check the current state before any destructive action. Use `dry_run=true` when available.

## Quick Reference

Configuration (expected environment variables, never print the password):
```text
AIRFLOW_BASE_URL   = <base url of the Airflow webserver>
AIRFLOW_USER       = <user>
AIRFLOW_PASSWORD   = <password>
```

Essential endpoints:
```text
GET    /api/v1/health
GET    /api/v1/dags
PATCH  /api/v1/dags/{dag_id}                           -> pause / unpause
GET    /api/v1/dags/{dag_id}/dagRuns                   -> list runs
POST   /api/v1/dags/{dag_id}/dagRuns                   -> trigger a run
GET    /api/v1/dags/{dag_id}/dagRuns/{run_id}          -> run status
PATCH  /api/v1/dags/{dag_id}/dagRuns/{run_id}          -> stop run (state=failed)
DELETE /api/v1/dags/{dag_id}/dagRuns/{run_id}          -> delete run
GET    /api/v1/dags/{dag_id}/dagRuns/{run_id}/taskInstances
PATCH  .../taskInstances/{task_id}                     -> mark success/failed/skipped
POST   /api/v1/dags/{dag_id}/clearTaskInstances        -> retry (resets to None)
GET    .../taskInstances/{task_id}/logs/{try_number}   -> logs
```

DAG run states: queued -> running -> success | failed.

Task states settable via PATCH: success | failed | skipped (only these three). For a retry use clearTaskInstances (resets to null, the scheduler re-enqueues).

## Client Setup

Use the project's environment variables. Verify them before any operation:

```python
import os
import requests
import codecs
import uuid
from datetime import datetime, timedelta

AIRFLOW_BASE_URL = os.getenv("AIRFLOW_BASE_URL", "<default base url>")
AIRFLOW_USER = os.getenv("AIRFLOW_USER", "admin")
AIRFLOW_PASSWORD = os.getenv("AIRFLOW_PASSWORD", "")

BASE = f"{AIRFLOW_BASE_URL}/api/v1"

session = requests.Session()
session.auth = (AIRFLOW_USER, AIRFLOW_PASSWORD)
session.headers.update({"Content-Type": "application/json", "Accept": "application/json"})

# Test connectivity
resp = session.get(f"{BASE}/health")
if resp.status_code != 200:
    raise ConnectionError(f"Airflow unreachable: {resp.status_code}")
health = resp.json()
print(f"Scheduler: {health['scheduler']['status']} | MetaDB: {health['metadatabase']['status']}")
```

## Capabilities

### 1. List DAGs

Lists all DAGs with status, schedule and next run.

```python
def list_dags(only_active: bool = True, pattern: str = None):
    params = {"limit": 100, "only_active": only_active}
    if pattern:
        params["dag_id_pattern"] = pattern
    resp = session.get(f"{BASE}/dags", params=params)
    resp.raise_for_status()
    dags = resp.json()["dags"]

    print(f"{'DAG ID':45s} {'PAUSED':8s} {'SCHEDULE':20s} {'NEXT RUN'}")
    print("-" * 100)
    for d in dags:
        schedule = d.get("schedule_interval", {})
        if isinstance(schedule, dict):
            schedule = schedule.get("value", "N/A")
        paused = "YES" if d["is_paused"] else "NO"
        next_run = d.get("next_dagrun", "-") or "-"
        print(f"{d['dag_id']:45s} {paused:8s} {str(schedule):20s} {next_run}")

    print(f"\nTotal: {len(dags)} DAGs")
    return dags
```

### 2. List Tasks of a Run

Shows every task with state, tries and duration.

```python
def list_tasks(dag_id: str, dag_run_id: str):
    resp = session.get(f"{BASE}/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances")
    resp.raise_for_status()
    tasks = resp.json()["task_instances"]

    running = [t for t in tasks if t["state"] == "running"]
    failed = [t for t in tasks if t["state"] == "failed"]

    print(f"DAG: {dag_id} | Run: {dag_run_id}")
    print(f"{'TASK ID':40s} {'STATE':20s} {'TRY':5s} {'DURATION':10s} {'HOST'}")
    for t in sorted(tasks, key=lambda x: x.get("start_date") or ""):
        state = t.get("state") or "none"
        tries = f"{t.get('try_number', 0)}/{t.get('max_tries', 0)}"
        dur = f"{t.get('duration', 0):.0f}s" if t.get("duration") else "-"
        host = t.get("hostname", "-") or "-"
        print(f"{t['task_id']:40s} {state:20s} {tries:5s} {dur:10s} {host}")

    print(f"\nSummary: {len(running)} running | {len(failed)} failed | {len(tasks)} total")
    return tasks
```

### 3. Stop a Running DAG

Marks the run as `failed` so no new tasks start. Write action: confirm with the owner first (see Critical Rules).

```python
def stop_dag(dag_id: str, dag_run_id: str, reason: str = "Stopped by the analyst"):
    # Check current state
    resp = session.get(f"{BASE}/dags/{dag_id}/dagRuns/{dag_run_id}")
    resp.raise_for_status()
    run = resp.json()

    if run["state"] not in ("running", "queued"):
        print(f"Run is not active. Current state: {run['state']}")
        return run

    # Mark the run as failed
    resp = session.patch(f"{BASE}/dags/{dag_id}/dagRuns/{dag_run_id}", json={"state": "failed", "note": reason})
    resp.raise_for_status()

    # Mark queued/scheduled/up_for_retry tasks as failed
    tasks_resp = session.get(f"{BASE}/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances")
    for task in tasks_resp.json().get("task_instances", []):
        if task["state"] in ("queued", "scheduled", "up_for_retry"):
            session.patch(
                f"{BASE}/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances/{task['task_id']}",
                json={"dry_run": False, "new_state": "failed"},
            )

    print(f"Run {dag_run_id} marked as failed.")
    print("NOTE: tasks already running on the worker continue until they finish naturally.")
    return resp.json()
```

### 4. Stop a Specific Task

Marks one task as `failed` or `skipped` to interrupt its participation in the graph.

```python
def stop_task(dag_id: str, dag_run_id: str, task_id: str, new_state: str = "failed", reason: str = ""):
    assert new_state in ("failed", "skipped"), "Only failed or skipped allowed"

    resp = session.get(f"{BASE}/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances/{task_id}")
    resp.raise_for_status()
    task = resp.json()
    print(f"Task '{task_id}' - current state: {task['state']} | try: {task['try_number']}")

    resp = session.patch(
        f"{BASE}/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances/{task_id}",
        json={"dry_run": False, "new_state": new_state},
    )
    resp.raise_for_status()
    print(f"Task '{task_id}' marked as '{new_state}'.")
    if reason:
        print(f"Reason: {reason}")
    return resp.json()
```

### 5. Retry a Failed Task

Uses `clearTaskInstances` to reset state; the scheduler re-enqueues automatically.

```python
def retry_task(dag_id: str, dag_run_id: str, task_id: str, include_downstream: bool = True):
    resp = session.get(f"{BASE}/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances/{task_id}")
    resp.raise_for_status()
    task = resp.json()

    if task["state"] not in ("failed", "upstream_failed", "skipped"):
        print(f"Task state does not allow retry. State: {task['state']}")
        return

    print(f"Current try: {task['try_number']} / Max: {task['max_tries']}")

    body = {
        "task_ids": [task_id],
        "dag_run_id": dag_run_id,
        "include_downstream": include_downstream,
        "include_upstream": False,
        "reset_dag_runs": True,
    }

    # Dry run to see the impact
    dry = session.post(f"{BASE}/dags/{dag_id}/clearTaskInstances", json={**body, "dry_run": True}).json()
    affected = [t["task_id"] for t in dry.get("task_instances", [])]
    print(f"Tasks that will be reset: {affected}")

    # Real clear
    resp = session.post(f"{BASE}/dags/{dag_id}/clearTaskInstances", json={**body, "dry_run": False})
    resp.raise_for_status()
    cleared = resp.json().get("task_instances", [])
    print(f"Retry triggered. {len(cleared)} task(s) reset for re-execution.")
    return cleared
```

### 6. Get Task Logs

Supports pagination and decodes escape characters in Airflow output.

```python
def get_logs(dag_id: str, dag_run_id: str, task_id: str, try_number: int = None):
    # Discover try_number automatically
    if try_number is None:
        resp = session.get(f"{BASE}/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances/{task_id}")
        resp.raise_for_status()
        task = resp.json()
        try_number = max(1, task.get("try_number", 1))
        print(f"Fetching logs - try {try_number} | state: {task['state']}")

    all_content, token = [], None
    while True:
        params = {"full_content": token is None}
        if token:
            params["token"] = token
        resp = session.get(
            f"{BASE}/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances/{task_id}/logs/{try_number}", params=params
        )
        resp.raise_for_status()
        data = resp.json()

        raw = data.get("content", "")
        if raw:
            try:
                decoded = codecs.escape_decode(raw.encode("utf-8"))[0].decode("utf-8")
            except Exception:
                decoded = raw
            all_content.append(decoded)

        token = data.get("continuation_token")
        if not token:
            break
    return "\n".join(all_content)
```

### 7. Trigger a DAG

Unpausing a DAG is a write action that changes its scheduled behavior. If the DAG is paused, do not unpause it automatically: ask the owner (`ask_owner`) whether to unpause it, and only then proceed.

```python
def trigger_dag(dag_id: str, conf: dict = None, run_id: str = None):
    dag_resp = session.get(f"{BASE}/dags/{dag_id}")
    dag_resp.raise_for_status()
    dag = dag_resp.json()

    if dag["is_paused"]:
        # Ask the owner before unpausing; stop here if there is no confirmation.
        print(f"WARNING: DAG '{dag_id}' is PAUSED. Owner confirmation required to unpause.")
        return None

    body = {
        "dag_run_id": run_id or f"manual_{uuid.uuid4().hex[:8]}",
        "conf": conf or {},
        "note": "Manual trigger by the support agent",
    }
    resp = session.post(f"{BASE}/dags/{dag_id}/dagRuns", json=body)
    resp.raise_for_status()
    run = resp.json()
    print(f"DAG triggered: {run['dag_run_id']} | State: {run['state']}")
    return run
```

### 8. DAG History

```python
def dag_history(dag_id: str, limit: int = 10):
    resp = session.get(f"{BASE}/dags/{dag_id}/dagRuns", params={"limit": limit, "order_by": "-start_date"})
    resp.raise_for_status()
    runs = resp.json()["dag_runs"]

    print(f"Run history - {dag_id}")
    print(f"{'RUN ID':50s} {'STATE':12s} {'START':25s} {'END':25s}")
    for r in runs:
        end = r.get("end_date", "-") or "-"
        print(f"{r['dag_run_id']:50s} {r['state']:12s} {r.get('start_date', '-'):25s} {end:25s}")
    return runs
```

### 9. List Failed DAG Runs

```python
def list_failed(hours: int = 24):
    since = (datetime.utcnow() - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    resp = session.get(
        f"{BASE}/dags/~/dagRuns",
        params={"state": "failed", "start_date_gte": since, "limit": 100, "order_by": "-start_date"},
    )
    resp.raise_for_status()
    runs = resp.json().get("dag_runs", [])

    print(f"DAG runs with FAILURE in the last {hours}h: {len(runs)}")
    for r in runs:
        print(f"  {r['dag_id']:45s} | {r['dag_run_id']:35s} | {r.get('start_date', '-')}")
    return runs
```

### 10. Check Airflow Health

```python
def check_health():
    health = session.get(f"{BASE}/health").json()
    version = session.get(f"{BASE}/version").json()
    errors = session.get(f"{BASE}/importErrors").json()

    print(f"Airflow {version.get('version', '?')}")
    print(f"Scheduler : {health['scheduler']['status']}")
    print(f"MetaDB    : {health['metadatabase']['status']}")
    print(f"Heartbeat : {health['scheduler'].get('latest_scheduler_heartbeat', '-')}")

    if errors.get("total_entries", 0) > 0:
        print(f"\nPARSE ERRORS ({errors['total_entries']}):")
        for e in errors.get("import_errors", []):
            print(f"  {e['filename']}")
            print(f"  {e['stack_trace'][:300]}")
    else:
        print("\nNo parse errors in the DAG files.")
```

## Persistence

When persistence is requested for a command, run these steps after fetching the data from Airflow:

1. Check that a database tool is available. If not, show a warning and continue without persisting.
2. Build and run the INSERT into the configured task-log table, using the project's persistence procedure from the knowledge base (`knowledge_context("airflow")`).
3. Confirm the id and timestamp of the stored record.

Commands that support persistence:

| Command | Behavior when persisting |
|---|---|
| Get logs | Stores one record with the full log and the extracted error lines |
| List failed | Stores one record per failed task found; shows the count |
| DAG history | Stores one record per run of the history; useful for audit |

## Support Diagnostic Flow

1. Check health: is Airflow healthy?
2. List failed: which DAGs failed?
3. List tasks: which tasks failed in a specific run?
4. Get logs: read the failed task's log to diagnose.
5. Then, depending on the cause:
   - Retry the task if the problem is transient.
   - Stop the run if the data is wrong.
   - Trigger a new run after the fix.

## Critical Rules

Stop vs delete:
- PATCH `state=failed` blocks new tasks and keeps history (PREFERRED).
- DELETE dagRun removes it from history (CAREFUL: irreversible).

Retry vs mark:
- `clearTaskInstances` resets to null and the scheduler re-enqueues (REAL RETRY).
- PATCH `new_state` changes the state but does not re-execute (use to mark manually).

Dry run:
- `clearTaskInstances` has `dry_run=true` as default: ALWAYS set it to false to execute.

Running tasks:
- Tasks in state "running" on the worker cannot be stopped through the API.
- PATCH only works for: queued, scheduled, failed, skipped, success.
- To stop a running task: mark the DAG run as failed and wait for the task to finish.

Authentication:
- Basic auth: `session.auth = (user, password)`.
- 403: the user lacks the right role (check the Admin > Security > Users page in the UI).
- 401: wrong credentials, or `auth_backends` not configured in `airflow.cfg`.

Destructive operations (stop, delete, retry, clear) need owner confirmation first (`ask_owner`). Unpausing a DAG also needs owner confirmation: never unpause one automatically.

## Quality Checklist

Before any operation
- [ ] Check health: is the scheduler active?
- [ ] Confirm `dag_id`, `dag_run_id` and `task_id` with a GET before PATCH/DELETE
- [ ] For destructive operations: confirm with the owner

Stop DAG
- [ ] Verify the run is really running (not already failed)
- [ ] Tell the owner that tasks "running" on the worker continue until they finish
- [ ] Record the reason in the `note` field

Retry task
- [ ] Compare `try_number` with `max_tries`; if attempts are exhausted, increase `max_tries` in the DAG
- [ ] Confirm which downstream tasks are affected (`dry_run=true` first)
- [ ] Verify the root cause was fixed before retrying

Logs
- [ ] Use the correct `try_number` (last attempt = current try_number)
- [ ] Decode escape characters in the output
- [ ] For large logs, page with `continuation_token`

When finished, `report_done` with the commands run and the final state of the affected runs and tasks.
