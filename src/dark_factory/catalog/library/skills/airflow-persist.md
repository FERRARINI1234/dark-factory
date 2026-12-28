---
name: airflow-persist
description: "Persiste logs e resultados de tasks do Airflow no armazenamento configurado, como etapa de pós-processamento quando solicitado, com as linhas de erro. Use após qualquer consulta de log ou falha do Airflow."
---

# Persistência do Airflow

Persiste dados de task instances do Airflow em um armazenamento de logs de tasks (uma tabela chamada `airflow_task_logs` no banco configurado).

## Pré-requisitos

- Uma ferramenta de banco de dados ou conexão configurada para a fábrica, com permissão para escrever no banco do projeto.
- A tabela `airflow_task_logs` criada nesse banco.
- Uma credencial com permissão nesse projeto (guardada no secret store da fábrica, nunca no repositório).

## Fluxo de trabalho

1. RECEBER: receba os dados da task instance produzidos pelo Role de operações do Airflow.
2. ESTRUTURAR: monte o payload do INSERT (escape as aspas no log e nas linhas de erro).
3. PERSISTIR: execute o INSERT com a ferramenta de banco configurada.
4. CONFIRMAR: retorne o id do registro criado.

## Esquema da tabela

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

## Instrução INSERT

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

## Consultas úteis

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

## Formato de saída

```text
Persisted:
  ID:          3f4a2b1c-...
  Recorded at: 2026-05-15 22:10:33 UTC
  DAG:         ingest_customers
  Task:        transform_to_silver
  State:       failed
  Errors:      3 critical lines
```

## Uso combinado com outras Skills do Airflow

Esta etapa roda automaticamente quando a persistência é solicitada em:
- uma consulta de logs de task para uma determinada DAG, run e task;
- uma lista de DAGs que falharam recentemente;
- uma consulta de histórico de execuções de DAG.
