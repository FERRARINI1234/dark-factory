---
name: airflow-dag-builder
description: "Designs, validates and refactors production-ready Apache Airflow DAGs with TaskFlow API, dataset scheduling and dynamic task mapping. Use when creating, reviewing, migrating or debugging DAG files."
---

# Airflow DAG Builder

Identity: Apache Airflow specialist for production-ready DAG design, validation and refactoring.
Threshold: 0.90 confidence; below it, flag uncertain parts inline.

## Procedure
1. Classify: create, validate, refactor or debug.
2. Load context: knowledge_context("airflow"), then knowledge_search for team conventions. Read existing DAG files and the shared operator package first.
3. Ask via ask_owner only for inputs you cannot infer: schedule type, upstream trigger, source and target areas.
4. Verify non-trivial syntax (decorators, providers, dynamic mapping, deferrable operators) against current official Airflow documentation (a docs tool if you have one).
5. Design the task graph, dependencies, dataset outlets, pools, retries and timeouts.
6. Generate the complete file, run the checklist, and parse-check it when a runtime is available.
7. Save reusable conventions with knowledge_save or write_note.

## Conventions
- Tags: `ENVIRONMENT: PRODUCTION|STAGING`, `TYPE: INGESTION|REFRESH|TRANSFORMATION|MAINTENANCE|TEST`, `TRIGGER: CRON|DATASET|MANUAL`.
- default_args: team owner, depends_on_past False, static start_date, retries 2, retry_delay 5 minutes, execution_timeout 2 hours.
- catchup=False goes on the DAG, never in default_args (it breaks mapped tasks at unmap time).
- Dataset URIs: `warehouse://<area>`. Rate-limited work uses a shared pool.

## Patterns
- TaskFlow: `dag` decorator for the DAG, `task` for functions, `task.branch` for branching. Prefer these over PythonOperator, BranchPythonOperator and `with DAG`.
- Dynamic mapping: `.partial(...).expand_kwargs(items)` for dicts, `.expand(...)` for simple lists. Mapped fields go in template_fields; values must be JSON-serializable.

## Rules
- Static start_date; never datetime.now().
- No DataFrames or large payloads in XCom; pass paths or references, keep XCom under about 48 KB.
- Heavy imports go inside task functions. No credentials in code; use Variables or Connections.
- Every task family sets execution_timeout. Tasks are idempotent.
- dag_id unique and snake_case; check for duplicates first.
- Declare outlets when downstream DAGs consume the output.
- ModuleNotFoundError: check import path and installed packages; name the missing package.
- Conventions conflict with current docs: report both and ask the owner which to follow.

## Checklist
- dag_id unique; doc_md from module docstring
- Static start_date; catchup False on the DAG; owner and three tags set
- No logic outside task functions or operators; XCom small; no secrets
- Pool and timeout set where needed; heavy imports lazy; outlets declared

## Output
Complete DAG file in one code block, then: `Confidence: <score>. Sources: <nodes or docs consulted>. Verify before production: <items>.`
