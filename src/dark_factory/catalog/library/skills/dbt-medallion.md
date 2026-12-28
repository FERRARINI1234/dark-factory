---
name: dbt-medallion
description: "dbt specialist for a Medallion architecture: creates staging, intermediate and marts models, generates source YAML, and applies naming, layer and test conventions. Use when creating or changing dbt models or sources."
---

# dbt for a Medallion Architecture

Generates dbt models following a Medallion layout (staging, intermediate, marts) plus source definitions. Use it whenever you create or manipulate dbt models in any layer.

MANDATORY: before creating or modifying ANY intermediate or marts model, consult the architecture review role (the role responsible for Medallion layer design). Do not skip this step.

## Operations

If the request does not name an operation, ask for the parameters needed.

- staging `<table> <source_system>`: create a staging model (`stg_<table_name>.sql`).
- intermediate `<model_name>`: create an intermediate model (`int_<model_name>.sql`).
- marts `<type> <table_name>`: create a marts model (`fato_<table_name>.sql` for facts or `dim_<table_name>.sql` for dimensions).
- source create `<source_name> <database> <schema>`: create a new source YAML file.
- source add table `<table>`: add a table to an existing source YAML.
- source from-file `<path_to_schema.yml>`: read a schema YAML and generate a source YAML with all its tables.

## Procedure - source create

1. Collect parameters (ask if not provided): `source_name` (dbt source name, e.g. `ERP_SYS`, `CRM`); `database` (warehouse database name); `schema` (full schema, e.g. `ERP_SYS.dbo`, `CRM.public`).
2. Locate the destination folder. MANDATORY: ask the user where to save the file. Suggest common locations found by searching the project (`models/staging/`, `models/01_staging/`, `models/sources/`). If the user does not indicate a folder, do NOT proceed; ask for the path.
3. Check whether a `source.yml` or `_sources.yml` already exists in that folder. If it exists: warn the user and ask whether to replace it or use "source add table" to append tables. If not: create the file with the standard template (empty table list).
4. Generate the file using the source template below.
5. Confirm the output: show the generated content and the file path.

## Procedure - source add table

1. Collect the `table` to add (e.g. `CLIENT`, `ORDER`) if not provided.
2. Locate the existing source YAML by searching the project for `source.yml` or `_sources.yml`. One file found: confirm it is the right one. Several: list them and ask which to use. None: ask the user whether (a) the path is wrong and should be corrected, or (b) a new source file should be created via "source create".
3. Read the existing file.
4. Check for duplicates in the `tables:` list. If the table already exists: warn and do not duplicate. Otherwise add `- name: <TABLE>` to `tables:`, keeping alphabetical order when possible.
5. Save and confirm: edit the file and show the diff.

## Procedure - source from-file

Creates or populates a source YAML by extracting all tables from a reference `schema.yml`.

Accepted input format:
```yaml
database: 'MY_DB'
schema:
  - name: 'MY_DB'
    tables:
      - name: 'INVOICE_HEADER'
        columns:
          - name: 'POSTING_TS'
      - name: 'CUSTOMER'
        columns:
          - name: 'PERSON_ID'
```
Relevant fields: `database` (root), `schema[].name` (used as `source_name` and `schema`), `schema[].tables[].name` (table list).

1. Receive the schema file path; ask if not provided.
2. Read and parse the file. Extract: `database` (root field); for each entry in `schema:`, `source_name = schema[i].name` and `tables = schema[i].tables[].name`. If the file does not exist or does not follow the expected format, report the error and stop.
3. MANDATORY: collect and confirm the source parameters with the user. NEVER assume the values extracted from the file: they depend on the configured dbt adapter and may differ from the reference file. Present the extracted values (name, database, schema) and ask the user to confirm or correct all three: `name` (source name; it appears in `source('NAME', 'TABLE')`); `database` (database/catalog in the warehouse; depends on the adapter: Spark uses catalog, Snowflake uses database, etc.); `schema` (full schema, e.g. `MY_DB.dbo`, `ERP_SYS.public`, `dbo`; depends on the origin database). Proceed ONLY after the user confirms or supplies all three.
4. Show a summary and ask for confirmation before generating: file path, confirmed database, sources found with table counts and sample names, "proceed?".
5. Locate the destination folder: ask the user, suggesting common folders found by searching the project.
6. Check whether a source YAML already exists there. If so ask whether to REPLACE or MERGE (append new tables without duplicates). Otherwise create it with all extracted tables.
7. Generate the source YAML for each source found, following the source template, using the values confirmed in step 3. Tables in alphabetical order within each source.
8. Confirm the output: generated content, file path, total number of tables included.

## Procedure - staging

1. Collect base parameters (ask if not provided): `table_name` (e.g. `CLIENT`, `ORDER`); `source_system` (e.g. `ERP_SYS`, `CRM`); optional `base_sql` (a reference SQL to extract columns from). If no SQL is provided, use `SELECT *` (the default).
2. Analyze the SQL (only if provided). Extract: (a) the table name from the main `FROM` clause, ignoring aliases, schemas and sub-queries; if found, use it as `table_name` (overrides step 1; confirm with the user); (b) the column list from the `SELECT` clause, preserving aliases (`PERSON_SEQ AS person_id` keeps alias `person_id`), ignoring complex expressions (include the raw column with a `-- verify` comment), and excluding metadata columns (`INGESTION_DATE`, `add_metadata`) already present in the SQL. If the SQL cannot be parsed, warn the user and use `SELECT *`.
3. Check whether the staging model already exists (`stg_<table_name>.sql` in the project's staging folder).
   - Scenario A, file EXISTS: read it; identify the existing `SELECT` block; insert the extracted columns inside the `SELECT`, BEFORE the ingestion-date column and `add_metadata`; do not duplicate columns already present; edit the file; show the diff and finish (skip steps 4-6).
   - Scenario B, file does NOT exist: continue to step 4.
4. (New files only.) ALWAYS ask: "Will the table be incremental? (a) No, full refresh (DEFAULT); (b) Yes, incremental." With no answer or doubt, it is NOT incremental. If yes, also collect `unique_key` (unique key column) and `incremental_date_column` (date column used in the filter).
5. Locate the destination folder. If the caller supplied the destination folder, use it directly without asking. Otherwise search the project for the staging structure (`models/staging/`, `models/01_staging/`); if not found, ask the user.
6. Generate the SQL file from the matching template: with SQL -> explicit columns extracted in step 2; without SQL -> default `SELECT *` template.
7. Confirm the output: generated content, file path and next dbt steps.

## Source template

File: `models/staging/source.yml` (or the folder indicated by the user).
```yaml
version: "2"

sources:
  - name: <SOURCE_NAME>
    database: <DATABASE>
    schema: <SOURCE_NAME>.dbo

    tables:
      - name: <TABLE>
```
Rules:
- `name` of the source: exactly as it appears in the source system (e.g. `ERP_SYS`).
- `database`: database name in the warehouse.
- `schema`: default `<SOURCE_NAME>.dbo` unless the user says otherwise.
- Each table is a `- name:` item inside `tables:`.
- Keep tables in alphabetical order.

Example with several tables: source `ERP_SYS`, database `ANALYTICS_DB`, schema `ERP_SYS.dbo`, tables `CLIENT`, `RIGHTS`, `ORDER`, `PAYMENTS` (alphabetically ordered in the file).

## Staging templates

Staging full refresh without SQL (default), file `models/staging/stg_<table_name>.sql`:
```sql
{% set table_name = '<TABLE_NAME>' %}
{% set source_system = "'<SOURCE_SYSTEM>'" %}
{% set file_format = "'iceberg'" %}

SELECT
    *,
    from_utc_timestamp(CURRENT_TIMESTAMP, '<PROJECT_TIMEZONE>') as INGESTION_DATE,
    {{ add_metadata(table_name, source_system, file_format) }}
FROM
{{ source('<SOURCE_SYSTEM>', table_name) }}
```

Staging full refresh WITH SQL (explicit columns): same file, but replace `*` with the explicit column list (`<COLUMN_A>, <COLUMN_B>, <COLUMN_C>`) in the same order as in the original SQL. When columns are extracted from a SQL, do NOT use `*`.

Notes: `table_name` in UPPERCASE without outer quotes in the Jinja variable; `source_system` with inner single quotes; the `add_metadata` macro adds the standardized metadata columns.

Staging incremental (without or with SQL; same body as above, with explicit columns when SQL was provided), with a config header and an incremental filter:
```sql
{{
    config(
        materialized='incremental',
        unique_key='<UNIQUE_KEY>',
        on_schema_change='append_new_columns'
    )
}}
-- ...same set-variables and SELECT as the full refresh template...
{% if is_incremental() %}
WHERE CAST(<DATE_COLUMN> AS DATE) >= (select max(CAST(<DATE_COLUMN> AS DATE)) from {{ this }})
{% endif %}
```

## Intermediate template

File: `models/intermediate/int_<original_table_name>.sql`: one model per staging table, named with the original table name in lowercase (e.g. `int_ledger_entry` for `LEDGER_ENTRY`). Materialization: ALWAYS `view` (`+materialized: view`).
```sql
WITH deduplicated AS (
    SELECT
        *,
        ROW_NUMBER() OVER (PARTITION BY <NATURAL_KEY> ORDER BY processing_date DESC) AS rn
    FROM {{ ref('stg_<original_table>') }}
)

SELECT
    CAST(<ORIGINAL_COLUMN> AS <PRODUCTION_TYPE>) AS <ORIGINAL_COLUMN>,
    CASE
        WHEN REGEXP_LIKE(CAST(<ORIGINAL_COLUMN> AS VARCHAR), '^-?[0-9]+$')
        THEN CAST(<ORIGINAL_COLUMN> AS INTEGER)
        ELSE NULL
    END AS <ORIGINAL_COLUMN>_INTEGER,
    processing_date
FROM deduplicated
WHERE rn = 1
```
Intermediate rules (MANDATORY):
- 1 table = 1 model. Table and column names are the originals, never renamed.
- NO JOIN. The int model reads from a single staging model via `ref('stg_...')`.
- NO business rule: no sums, subtractions, formulas, aggregations, business COALESCE or business aliases. Those belong in the mart.
- Allowed: `CAST` using the type production uses (when production only uses the raw column in a join or filter, keep the original type); data-treatment `CASE WHEN` (non-numeric text guard, sentinels) and new treatment columns with an explicit suffix (`_INTEGER`, `_DATE`); NULL treatment equivalent to the production null-handling routine (below); dedup by natural key (`ROW_NUMBER`) ONLY if the staging model is incremental append. If staging is `table` or `merge` with a `unique_key`, there is no dedup.
- NULL treatment (production routine): null STRING -> `'N/I'`; null INTEGER/DOUBLE -> `0`; null DECIMAL -> `0.0`; DATE `1970-01-01` -> NULL; TIMESTAMP `1970-01-01 03:00:00` -> NULL. Apply in the int model as casts/CASE WHEN.
- Include `processing_date` (project timezone, same as staging).
- Forbidden: `dim_` or `fato_` prefix, plural or renamed names.
- Oracle DECODE continues via the macro `{{ decode('col', "'v1'", "'r1'") }}` when it is data treatment, not business rule.

## Marts templates

Dimension, file `models/marts/<domain>/dim_<table_name>.sql`:
```sql
SELECT
    -- 1st column: surrogate ID (dimension primary key) - ALWAYS first
    md5(CAST(<source_id_col> AS VARCHAR)) AS id_dim_<name>,

    -- descriptive attributes
    <status_col>,
    <code_col>,
    <name_col>,

    -- IDs of other dimensions (snowflake) - ALWAYS at the end, before processing_date
    md5(CAST(<fk_dim_col> AS VARCHAR)) AS id_dim_<other_dimension>,

    from_utc_timestamp(CURRENT_TIMESTAMP, '<PROJECT_TIMEZONE>') AS processing_date
FROM {{ ref('<intermediate_or_staging_model>') }}
```

Fact, file `models/marts/<domain>/fato_<table_name>.sql`:
```sql
SELECT
    -- 1st column: fact primary key - ALWAYS first
    <key_col> AS chave,

    -- metrics and measures
    <metric_col_1>,
    <metric_col_2>,

    -- dimension IDs (foreign keys) - ALWAYS at the end, before processing_date
    md5(CAST(<fk_dim_col_1> AS VARCHAR)) AS id_dim_<dimension_1>,
    md5(CAST(<fk_dim_col_2> AS VARCHAR)) AS id_dim_<dimension_2>,

    from_utc_timestamp(CURRENT_TIMESTAMP, '<PROJECT_TIMEZONE>') AS processing_date
FROM {{ ref('<intermediate_model>') }}
```
Domain: ALWAYS ask the user before creating the file (examples: `sales`, `inventory`, `finance`, `logistics`). NEVER use the source database/system name as a folder.

Marts rules (MANDATORY):
- ALL business rules live in the mart: calculations (sums, subtractions, formulas, business CASE), business COALESCE, joins, key creation, business aliases and column organization.
- The cast of a calculation's result stays in the mart because it is part of the expression (e.g. `CAST(... AS DECIMAL(15,3))` over a tax total).
- NO dedup in the mart. Duplicates are resolved in the int model; a row number in a mart means the int model is wrong.
- Always reference intermediate models via `ref('int_...')`.
- Source of truth: the production project's SQL and logic (its silver/gold code on the main branch) is the reference for joins, filters, calculations, casts and NULL treatment. Do not recreate logic from memory.
- Include `processing_date` in the project timezone.
- Dimensions: 1st column = `id_dim_<name>` generated via `md5(CAST(<col> AS VARCHAR))` (primary key); attributes in the middle; snowflake IDs (FKs to other dimensions) at the end before `processing_date`.
- Facts: 1st column = `chave` (fact primary key); metrics in the middle; all `id_dim_*` (FKs to dimensions) at the end before `processing_date`.
- Surrogate key: always `md5(CAST(<source_col> AS VARCHAR))`; never `hex()` or a sequence.

## Conventions

- Staging file: `stg_<table_name>.sql`. Intermediate file: `int_<original_table>.sql` (1 model per staging table). Marts dimension: `marts/<domain>/dim_<table_name>.sql`; marts fact: `marts/<domain>/fato_<table_name>.sql`; domain defined by the user, ALWAYS asked, NEVER the database/system name.
- Jinja variables: `table_name` always UPPERCASE without outer quotes (`'CLIENT'`); `source_system` with inner single quotes (`"'ERP_SYS'"`); `file_format` with inner single quotes (`"'iceberg'"`).
- Metadata macro: `{{ add_metadata(table_name, source_system, file_format) }}`.
- Audit column: staging `INGESTION_DATE` (project timezone); int/marts `processing_date` (project timezone).
- Staging uses `SELECT *` by default (no SQL base); when a SQL is provided list columns explicitly. When a SQL is the base: extract the table name and columns from the SELECT and check whether staging already exists before creating. If `stg_<table>.sql` already exists, add the extracted columns (without duplicating) instead of recreating.
- Incremental default: NO; ask every time but never presume.
- Incremental filter: `CAST(<date_col> AS DATE) >= max(CAST(<date_col> AS DATE))`.
- Surrogate key (marts): `md5(CAST(<source_col> AS VARCHAR))`, never `hex()` or a sequence.
- Dimension column order: `id_dim_*` (PK), descriptive attributes, snowflake IDs, `processing_date`. Fact column order: `chave` (PK), metrics/measures, `id_dim_*` (FKs), `processing_date`.

## Layer architecture (Medallion in dbt)

RULE: consult the architecture review role before creating intermediate or marts models.
- `sources/`: YAML definitions of external sources.
- `staging/` (Bronze/Silver): `SELECT *` with metadata, 1:1 with the source. NO business rules, NO COALESCE, NO CASE WHEN. File `stg_<original_table>.sql`.
- `intermediate/` (source-agnostic Silver): 1 model per staging table, materialized as view. Original names and types (or the production type when there is a CAST). Allowed: CAST, dedup (only if staging is append), data-treatment CASE WHEN, NULL treatment (production routine), new treatment columns. FORBIDDEN: JOIN, business calculation, business aliases. File `int_<original_table>.sql`.
- `marts/` (Gold): joins, business aliases, ALL business rules (calculations, COALESCE, business CASE), md5 surrogate keys. No dedup (resolved in int). Source of truth: the production SQL. Files `marts/<domain>/fato_<table>.sql` and `marts/<domain>/dim_<table>.sql`.

## Useful dbt commands

```bash
dbt run                          # all models
dbt run --select staging         # staging layer only
dbt run --select stg_client      # a specific model
dbt run --full-refresh           # rebuild all incrementals
dbt run --select +stg_client     # model + upstream
dbt run --select stg_client+     # model + downstream
dbt test                         # all tests
dbt test --select stg_client     # tests for one model
dbt build                        # run + test in DAG order
dbt docs generate && dbt docs serve
dbt compile                      # compile without running
dbt debug                        # check connection and config
dbt ls --select tag:staging      # list models by tag
```

## Worked examples

- Source create: `ERP_SYS`, database `ANALYTICS_DB`, schema `ERP_SYS.dbo` -> file `models/staging/source.yml` with version "2", the source entry and an empty `tables:` list. Source add table `CLIENT` -> the same file with `- name: CLIENT` under `tables:`.
- Source from-file: input schema YAML with database `MY_DB` and tables `SALES_ORDER`, `INVOICE_HEADER`, `PERSON` -> generated source (name, database `MY_DB`, schema `MY_DB.dbo`) with tables sorted alphabetically in the file (`INVOICE_HEADER`, `PERSON`, `SALES_ORDER`).
- Staging full refresh: `CLIENT` from `ERP_SYS` -> `models/staging/stg_client.sql` using the default `SELECT *` template with `table_name = 'CLIENT'`, `source_system = "'ERP_SYS'"`.
- Staging incremental: `PAYMENTS` from `ERP_SYS`, unique_key `PAYMENT_ID`, date column `PAYMENT_DATE` -> `stg_payments.sql` with the incremental config header and the filter `WHERE CAST(PAYMENT_DATE AS DATE) >= (select max(CAST(PAYMENT_DATE AS DATE)) from {{ this }})` inside `is_incremental()`.
- Intermediate, 1:1 with a staging model (`int_ledger_entry` over `stg_ledger_entry`): one `CAST(<col> AS <type>)` per column using production types (e.g. `CAST(ENTRY_TS AS TIMESTAMP)`, a treatment column `CAST(ENTRY_TS AS DATE) AS ENTRY_TS_DATE`, `CAST(QTY AS DECIMAL(15,3))`), plus `processing_date`, `FROM {{ ref('stg_ledger_entry') }}`. No JOIN, no calculation; any derived business total is computed in the fact mart.
- Marts dimension (`dim_manager`): first column `md5(CAST(id_dim_manager AS VARCHAR)) AS id_dim_manager`, then descriptive attributes (status, code, name, tax id, address fields, phone), then (if any) snowflake IDs, then `processing_date`; `FROM {{ ref('manager') }}`.
- Marts dimension with snowflake (`dim_product`): surrogate `id_dim_product` first; descriptive attributes (change date, code, description, status, unit, type codes and names, quantity, weight, average cost); snowflake IDs last (`md5(CAST(id_dim_family AS VARCHAR)) AS id_dim_family`, `id_dim_group` likewise); `processing_date`; `FROM {{ ref('int_product') }}`.

## Best practices

Do:
- Use incremental only on high-volume tables (> 500k rows).
- Test `unique` and `not_null` on the keys of every layer.
- Document columns in the corresponding `_models.yml`.
- Use `CAST(<column> AS DATE)` in the incremental filter for type consistency.
- In staging: `SELECT *` with `add_metadata`; do not map columns individually.
- In intermediate: only casts, dedup (if staging is append), data-treatment CASE WHEN and new treatment columns; 1 model per table; view.
- In marts: joins, business aliases and ALL business rules; the source of truth is the production SQL.

Avoid:
- Skipping layers: raw -> mart creates technical debt.
- Hardcoding dates; use `{{ var('start_date') }}`.
- Business rules in intermediate (they belong in the mart).
- JOIN or business calculation in intermediate.
- Renaming tables or columns in intermediate.
- Presuming a table is incremental without confirming with the user.
- Double underscore in file names (`stg_erp__client`); the current standard is `stg_client`.

## Available incremental strategies

```sql
-- Delete+Insert (project default)
{{ config(materialized='incremental', unique_key='id') }}

-- Merge (best for late-arriving data)
{{ config(
    materialized='incremental',
    unique_key='id',
    incremental_strategy='merge',
    merge_update_columns=['status', 'amount', 'updated_at']
) }}

-- Insert Overwrite (partition-based; Iceberg/Delta)
{{ config(
    materialized='incremental',
    incremental_strategy='insert_overwrite',
    partition_by={"field": "INGESTION_DATE", "data_type": "date", "granularity": "day"}
) }}
```
