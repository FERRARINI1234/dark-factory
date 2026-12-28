---
name: airflow-task-logs
description: "Reads Airflow task logs through the REST API, follows continuation tokens, picks the right try number, and extracts errors and tracebacks. Use when asked why an Airflow task failed or to follow one."
---

# Airflow Task Logs

Fetch and analyze the log of one task try through the Airflow REST API. Use the connection setup from the `airflow-rest-api` skill (base URL and basic auth from environment variables).

## Endpoint

    GET /api/v1/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances/{task_id}/logs/{try_number}

- First request: `full_content=true`.
- Later requests: `token=<continuation_token>` from the previous response.
- Send `Accept: application/json` to receive `content` and `continuation_token` fields.

## Workflow

1. IDENTIFY the try. GET the task instance and read `try_number`. If the task is waiting for a retry or the log for that number is empty, try the previous number.
2. FETCH every page. Keep requesting while `continuation_token` is present.
3. DECODE. If the text contains literal escape sequences such as `\n`, decode them. Leave real newlines untouched.
4. FILTER. Keep lines containing `ERROR`, `CRITICAL`, `Exception` or `Traceback`, plus the lines that follow each one up to the next blank line.
5. PRESENT the last 100 lines of the log, then the extracted error block and a count of error lines.

Short sketch of the fetch loop:

    token = None
    chunks = []
    while True:
        params = {"full_content": "true"} if token is None else {"token": token}
        page = get_json(log_url, params)          # Accept: application/json
        chunks.append(page.get("content", ""))
        token = page.get("continuation_token")
        if not token:
            break

## Following a running task

Re-fetch the log about every 30 seconds and print only the lines that were not shown before. Stop when the task instance reaches `success`, `failed` or `skipped`.

## Rules

- Show only what is needed to explain the failure. Redact passwords, tokens, connection URIs and personal data before quoting a log.
- Do not speculate about a cause the log does not show. Quote the line that supports the diagnosis.

## Pitfalls

- An empty log for a try that just started is normal. Wait and fetch again.
- Remote log storage can return 404 or empty content for old tries. Say that the logs live in remote storage and cannot be read through the API.
- A missing continuation token on the first page does not prove the log is complete. Check the token on every response.

## Output

    LOGS: dag=<dag_id> | run=<dag_run_id> | task=<task_id> | try=<n>

    <last 100 lines>

    ERRORS FOUND: <count> lines
    <error block>
