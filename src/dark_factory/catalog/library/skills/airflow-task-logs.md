---
name: airflow-task-logs
description: "Fetch and analyze Airflow task instance logs over the REST API, with continuation-token pagination, escape decoding, automatic try_number and error extraction. Use to see why a task failed or follow a run."
---

# Airflow Task Logs

Retrieves and analyzes task instance logs through the Airflow REST API.

## Workflow

1. IDENTIFY: discover try_number automatically with a GET on the task instance.
2. FETCH: call `/logs/{try_number}`, paginating with continuation_token.
3. DECODE: apply `codecs.escape_decode` to decode escape characters.
4. FILTER: extract ERROR, CRITICAL and Traceback lines for a quick diagnosis.
5. PRESENT: show the last N lines plus a summary of the errors found.

## Endpoint

```
GET /api/v1/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances/{task_id}/logs/{try_number}

Query params:
  full_content=true       -> complete log (first request)
  token=<continuation>    -> next page (subsequent requests)
```

## Log reading strategy

```python
import codecs


def get_logs(dag_id, dag_run_id, task_id, try_number=None):
    if try_number is None:
        task = session.get(f"{BASE}/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances/{task_id}").json()
        try_number = max(1, task.get("try_number", 1))

    chunks, token = [], None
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
            chunks.append(decoded)

        token = data.get("continuation_token")
        if not token:
            break

    return "".join(chunks)
```

If decoding fails, fall back to the raw content. Stop when no continuation token is returned.

## Error analysis

```python
def extract_errors(log_content: str) -> list[str]:
    """Extract error and traceback lines for a quick diagnosis."""
    lines = log_content.split("\n")
    error_lines = []
    in_traceback = False

    for line in lines:
        if any(kw in line for kw in ("ERROR", "CRITICAL", "Exception", "Traceback")):
            in_traceback = True
        if in_traceback:
            error_lines.append(line)
            if line.strip() == "" and in_traceback:
                in_traceback = False

    return error_lines
```

A block of error lines starts at the first line with ERROR, CRITICAL, Exception or Traceback and ends at the next blank line.

## Output format

```text
LOGS - dag_id: ingest_customers | run: scheduled__2026-05-15 | task: load_to_silver | try: 2

[2026-05-15 06:02:10] INFO  - Starting task...
[2026-05-15 06:02:15] ERROR - Connection refused: database host unreachable
[2026-05-15 06:02:15] ERROR - Traceback (most recent call last):
  File "tasks/load.py", line 42, in execute
    conn = driver.connect(...)
OperationalError: could not connect to server

ERRORS FOUND: 2 critical lines
```

## Use cases

- A task failed: see the exact error without opening the Airflow UI.
- A task is stuck: follow progress through the log in near real time.
- Audit: check what was processed in a specific run.
- Comparison: diff the log of attempt 1 (failure) against attempt 2 (success).
