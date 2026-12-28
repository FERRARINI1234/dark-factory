---
name: airflow-task-logs
description: "Busca e analisa logs de task instances do Airflow pela API REST, com paginação por token, decodificação de escapes e extração de erros. Use para entender por que uma task falhou ou acompanhar uma execução."
---

# Logs de Tasks do Airflow

Busca e analisa logs de task instances pela API REST do Airflow.

## Fluxo de trabalho

1. IDENTIFICAR: descubra o try_number automaticamente com um GET na task instance.
2. BUSCAR: chame `/logs/{try_number}`, paginando com continuation_token.
3. DECODIFICAR: aplique `codecs.escape_decode` para decodificar caracteres de escape.
4. FILTRAR: extraia linhas ERROR, CRITICAL e Traceback para um diagnóstico rápido.
5. APRESENTAR: mostre as últimas N linhas mais um resumo dos erros encontrados.

## Endpoint

```
GET /api/v1/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances/{task_id}/logs/{try_number}

Query params:
  full_content=true       -> complete log (first request)
  token=<continuation>    -> next page (subsequent requests)
```

## Estratégia de leitura de logs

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

Se a decodificação falhar, use o conteúdo bruto. Pare quando nenhum continuation token for retornado.

## Análise de erros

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

Um bloco de linhas de erro começa na primeira linha com ERROR, CRITICAL, Exception ou Traceback e termina na próxima linha em branco.

## Formato de saída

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

## Casos de uso

- Uma task falhou: veja o erro exato sem abrir a UI do Airflow.
- Uma task está travada: acompanhe o progresso pelo log quase em tempo real.
- Auditoria: verifique o que foi processado em uma execução específica.
- Comparação: compare o log da tentativa 1 (falha) com o da tentativa 2 (sucesso).
