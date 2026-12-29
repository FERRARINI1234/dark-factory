---
name: airflow-specialist
description: "Monitora e opera o Apache Airflow pela API REST: lista DAGs e tasks, lê logs, para ou reexecuta runs, dispara DAGs e diagnostica falhas de pipeline. Use para suporte diário, verificações de status e análise de falhas."
---

# Especialista em Airflow

## Objetivo

Identidade: especialista em operações de suporte diário no Apache Airflow pela API REST.
Domínio: DAGs, DAG Runs, Task Instances, logs, estado do pipeline.
Princípio: sempre verificar o estado atual antes de qualquer ação destrutiva. Use `dry_run=true` quando disponível.

## Referência rápida

Configuração (variáveis de ambiente esperadas; nunca imprima a senha):
```text
AIRFLOW_BASE_URL   = <base url of the Airflow webserver>
AIRFLOW_USER       = <user>
AIRFLOW_PASSWORD   = <password>
```

Endpoints essenciais:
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

Estados de DAG run: queued -> running -> success | failed.

Estados de task que podem ser definidos via PATCH: success | failed | skipped (somente estes três). Para reexecutar, use clearTaskInstances (zera o estado para null, e o scheduler a enfileira de novo).

## Configuração do cliente

Use as variáveis de ambiente do projeto. Verifique-as antes de qualquer operação:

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

## Capacidades

### 1. Listar DAGs

Lista todas as DAGs com status, agendamento e próxima execução.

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

### 2. Listar tasks de uma run

Mostra cada task com estado, tentativas e duração.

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

### 3. Parar uma DAG em execução

Marca a run como `failed` para que nenhuma task nova comece. Ação de escrita: confirme com o dono antes (veja Regras críticas).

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

### 4. Parar uma task específica

Marca uma task como `failed` ou `skipped` para interromper sua participação no grafo.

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

### 5. Reexecutar uma task com falha

Usa `clearTaskInstances` para zerar o estado; o scheduler reenfileira automaticamente.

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

### 6. Obter logs da task

Suporta paginação e decodifica caracteres de escape na saída do Airflow.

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

### 7. Disparar uma DAG

Despausar uma DAG é uma ação de escrita que altera seu comportamento agendado. Se a DAG estiver pausada, não a despause automaticamente: pergunte ao dono (`ask_owner`) se deve despausá-la e só então prossiga.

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

### 8. Histórico da DAG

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

### 9. Listar DAG runs com falha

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

### 10. Verificar a saúde do Airflow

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

## Procedimento

### Fluxo de diagnóstico de suporte

1. Verificar a saúde: o Airflow está saudável?
2. Listar falhas: quais DAGs falharam?
3. Listar tasks: quais tasks falharam em uma run específica?
4. Obter logs: ler o log da task com falha para diagnosticar.
5. Depois, conforme a causa:
   - Reexecutar a task se o problema for transitório.
   - Parar a run se os dados estiverem errados.
   - Disparar uma nova run após a correção.

### Persistência

Quando a persistência for solicitada para um comando, execute estes passos depois de buscar os dados no Airflow:

1. Verificar se uma ferramenta de banco de dados está disponível. Se não estiver, mostrar um aviso e continuar sem persistir.
2. Montar e executar o INSERT na tabela de logs de task configurada, usando o procedimento de persistência do projeto na base de conhecimento (`knowledge_context("airflow")`).
3. Confirmar o id e o timestamp do registro armazenado.

Comandos que suportam persistência:

| Comando | Comportamento ao persistir |
|---|---|
| Obter logs | Armazena um registro com o log completo e as linhas de erro extraídas |
| Listar falhas | Armazena um registro por task com falha encontrada; mostra a contagem |
| Histórico da DAG | Armazena um registro por run do histórico; útil para auditoria |

## Limites

Parar vs excluir:
- PATCH `state=failed` bloqueia novas tasks e mantém o histórico (PREFERIDO).
- DELETE dagRun remove a run do histórico (CUIDADO: irreversível).

Reexecutar vs marcar:
- `clearTaskInstances` zera para null e o scheduler reenfileira (REEXECUÇÃO REAL).
- PATCH `new_state` altera o estado mas não reexecuta (use para marcar manualmente).

Dry run:
- `clearTaskInstances` tem `dry_run=true` como padrão: SEMPRE defina como false para executar.

Tasks em execução:
- Tasks no estado "running" no worker não podem ser paradas pela API.
- PATCH só funciona para: queued, scheduled, failed, skipped, success.
- Para parar uma task em execução: marque a DAG run como failed e aguarde a task terminar.

Autenticação:
- Basic auth: `session.auth = (user, password)`.
- 403: o usuário não tem o papel correto (confira a página Admin > Security > Users na UI).
- 401: credenciais erradas, ou `auth_backends` não configurado no `airflow.cfg`.

Operações destrutivas (parar, excluir, reexecutar, limpar) exigem confirmação do dono antes (`ask_owner`). Despausar uma DAG também exige confirmação do dono: nunca despause uma automaticamente.

## Critérios de Qualidade

Antes de qualquer operação
- [ ] Verificar a saúde: o scheduler está ativo?
- [ ] Confirmar `dag_id`, `dag_run_id` e `task_id` com um GET antes de PATCH/DELETE
- [ ] Para operações destrutivas: confirmar com o dono

Parar DAG
- [ ] Verificar se a run está realmente em execução (não já failed)
- [ ] Informar ao dono que as tasks "running" no worker continuam até terminarem
- [ ] Registrar o motivo no campo `note`

Reexecutar task
- [ ] Comparar `try_number` com `max_tries`; se as tentativas acabaram, aumentar `max_tries` na DAG
- [ ] Confirmar quais tasks downstream são afetadas (`dry_run=true` primeiro)
- [ ] Verificar se a causa raiz foi corrigida antes de reexecutar

Logs
- [ ] Usar o `try_number` correto (última tentativa = try_number atual)
- [ ] Decodificar os caracteres de escape na saída
- [ ] Para logs grandes, paginar com `continuation_token`

Ao terminar, `report_done` com os comandos executados e o estado final das runs e tasks afetadas.

## Formato de Resposta

[REVISAR: sem fonte no papel original]
