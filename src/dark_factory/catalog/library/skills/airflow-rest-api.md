---
name: airflow-rest-api
description: "Operações REST no Airflow 2.x (API estável v1): listar, disparar, pausar, parar, monitorar e reexecutar DAGs, runs e tasks. Use quando precisar inspecionar ou agir numa instância do Airflow via HTTP."
---

# API REST do Airflow

Executa operações contra a API REST Estável v1 do Apache Airflow (Airflow 2.x).

## Configuração

As credenciais vêm do ambiente do projeto (nunca fixas no código):

```bash
AIRFLOW_BASE_URL=<scheme>://<airflow-host>:8080
AIRFLOW_USER=<user>
AIRFLOW_PASSWORD=<password>
```

## Fluxo de trabalho

1. CONECTAR: carregue as credenciais e teste `/api/v1/health`.
2. IDENTIFICAR: confirme dag_id, dag_run_id e task_id com um GET antes de qualquer ação.
3. EXECUTAR: chame o endpoint correto com parâmetros validados.
4. VERIFICAR: confirme o estado resultante com um GET de confirmação.
5. REPORTAR: formate uma saída clara para o analista.

## Mapa de operações

| Operação | Método | Endpoint |
|---|---|---|
| Listar DAGs | GET | `/api/v1/dags` |
| Pausar DAG | PATCH | `/api/v1/dags/{dag_id}` |
| Disparar DAG | POST | `/api/v1/dags/{dag_id}/dagRuns` |
| Listar runs | GET | `/api/v1/dags/{dag_id}/dagRuns` |
| Runs de todas as DAGs | GET | `/api/v1/dags/~/dagRuns` |
| Parar run | PATCH | `/api/v1/dags/{dag_id}/dagRuns/{run_id}` |
| Listar tasks | GET | `.../dagRuns/{run_id}/taskInstances` |
| Marcar task | PATCH | `.../taskInstances/{task_id}` |
| Reexecutar task | POST | `/api/v1/dags/{dag_id}/clearTaskInstances` |
| Health | GET | `/api/v1/health` |

## Regras de segurança

- Sempre faça GET antes de PATCH ou DELETE: confirme que o recurso existe e está no estado esperado.
- Use `dry_run=true` antes de `clearTaskInstances` para ver o impacto antes de executar.
- Nunca faça DELETE de um dagRun sem confirmação explícita do dono (use `ask_owner`): a operação é irreversível.
- Tasks em execução não podem ser paradas pela API; a única forma é marcar o DAG run como failed.

## Estados permitidos via PATCH

```text
DAG Run:  queued | success | failed  (not: running)
Task:     success | failed | skipped (not: running, queued)
Retry:    use clearTaskInstances (resets the state to null)
```

## Formato de saída

```text
DAG ID                                        STATE      SCHEDULE       NEXT RUN
ingest_customers                              running    0 6 * * *      2026-05-16T06:00:00Z
...
```
