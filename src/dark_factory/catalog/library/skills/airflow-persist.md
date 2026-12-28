---
name: airflow-persist
description: "Persist Airflow task logs and results into the configured task-log store as a post-processing step when requested, recording extracted error lines. Use after any Airflow log or failure query."
---

# Airflow Persist

Persists task instance data from Airflow into a task-log store (a table called `airflow_task_logs` in the configured database).

## Prerequisites

- A database tool or connection configured for the factory, with permission to write to the project database.
- The `airflow_task_logs` table created in that database.
- A credential with permission on that project (kept in the factory's secret store, never in the repository).

## Workflow

1. RECEIVE: take the task instance data produced by the Airflow operations role.
2. STRUCTURE: build the INSERT payload (escape quotes in the log and in error lines).
3. PERSIST: execute the INSERT with the configured database tool.
4. CONFIRM: return the id of the created record.

## Table schema

```sql
CREATE TABLE airflow_task_logs (
  id            uuid DEFAULT gen_random_uuid() PRIMARY KEY,
  captured_at   timestamptz DEFAULT now(),
  dag_id        text NOT NULL,
  dag_run_id    text NOT NULL,
  task_id       text NOT NULL,
  try_number    int DEFAULT 1,
  state         text,
  duration_s    numeric,
  start_date    timestamptz,
  end_date      timestamptz,
  error_lines   text[],
  error_count   int GENERATED ALWAYS AS (array_length(error_lines, 1)) STORED,
  full_log      text,
  environment   text DEFAULT 'prod',
  captured_by   text DEFAULT 'agent'
);
```

## INSERT statement

```sql
INSERT INTO airflow_task_logs (
  dag_id, dag_run_id, task_id, try_number,
  state, duration_s, start_date, end_date,
  error_lines, full_log, environment
) VALUES (
  '{dag_id}', '{dag_run_id}', '{task_id}', {try_number},
  '{state}', {duration_s}, '{start_date}', '{end_date}',
  ARRAY[{error_lines_quoted}], '{full_log_escaped}', '{environment}'
)
RETURNING id, captured_at;
```

## Useful queries

```sql
-- Failures in the last 24h
SELECT dag_id, task_id, captured_at, error_count, error_lines[1]
FROM airflow_task_logs
WHERE state = 'failed' AND captured_at > now() - interval '24 hours'
ORDER BY captured_at DESC;

-- DAGs with the most failures this month
SELECT dag_id, COUNT(*) as total_failures
FROM airflow_task_logs
WHERE state = 'failed' AND captured_at > date_trunc('month', now())
GROUP BY dag_id ORDER BY total_failures DESC;

-- Average execution time per task
SELECT dag_id, task_id, ROUND(AVG(duration_s), 2) as avg_seconds
FROM airflow_task_logs
WHERE state = 'success'
GROUP BY dag_id, task_id ORDER BY avg_seconds DESC;
```

## Output format

```text
Persisted:
  ID:          3f4a2b1c-...
  Recorded at: 2026-05-15 22:10:33 UTC
  DAG:         ingest_customers
  Task:        transform_to_silver
  State:       failed
  Errors:      3 critical lines
```

## Combined use with other Airflow skills

This step runs automatically when persistence is requested on:
- a task log retrieval for a given DAG, run and task;
- a list of recently failed DAGs;
- a DAG run history query.
