---
name: dbt-medallion
description: "Builds dbt models for staging, intermediate and marts layers of a medallion lakehouse, with sources, naming, surrogate keys, incremental config and tests. Use when creating or reviewing dbt models."
---

# dbt Medallion Models

Build dbt models that keep each layer in its role. Follow the layer rules even when a shortcut looks faster.

## Layers

| Layer | Folder | Materialization | Holds |
|---|---|---|---|
| Sources | `models/staging/source.yml` | n/a | YAML definitions of raw tables |
| Staging | `models/staging` | table or incremental | 1:1 with the source, plus audit columns |
| Intermediate | `models/intermediate` | view | One model per staging model: casts, dedup, null handling |
| Marts | `models/marts/<domain>` | table | Joins, business rules, keys, facts and dimensions |

Layer rules:
- Staging: `SELECT *` plus audit columns. No joins, no business CASE logic, no business COALESCE.
- Intermediate: no joins, no calculations, no business aliases. Allowed: casts to the production type, dedup by natural key only when staging is append-only, data-cleaning CASE with explicit suffixes such as `_INTEGER` or `_DATE`, and null handling. Keep original table and column names.
- Marts: all joins, calculations, aliases and surrogate keys live here. No dedup. A `row_number` in marts means intermediate is wrong.
- Ask the user for the domain folder. Never name a folder after the source system.

## Naming

- Staging: `stg_<table>.sql`
- Intermediate: `int_<table>.sql` in lowercase, one per staging table
- Marts: `dim_<entity>.sql` and `fact_<process>.sql`
- Surrogate keys: `md5(cast(<natural_key> as varchar))`. Never `hex()` or sequences.
- Column order in a dimension: surrogate key first, attributes, foreign surrogate keys, `processing_date` last.
- Column order in a fact: primary key first, measures, foreign surrogate keys, `processing_date` last.

## Sources

    version: 2
    sources:
      - name: <source_name>
        database: <database>
        schema: <schema>
        tables:
          - name: <TABLE>

- Confirm `name`, `database` and `schema` with the user. They depend on the adapter, so never copy them unverified from a reference file.
- Keep tables alphabetical and unique.

## Staging

- Default to full refresh.
- Make a model incremental only for high-volume tables, roughly above 500k rows, after the user confirms the unique key and the date column.
- Use `SELECT *` unless the user gives a column list. With a column list, name each column in source order.
- If the staging file exists, add the missing columns instead of recreating the file.

Incremental template:

    {{ config(materialized='incremental', unique_key='<key>', on_schema_change='append_new_columns') }}
    SELECT *, current_timestamp AS ingested_at
    FROM {{ source('<source_name>', '<TABLE>') }}
    {% if is_incremental() %}
    WHERE cast(<date_col> as date) >= (select max(cast(<date_col> as date)) from {{ this }})
    {% endif %}

## Intermediate

- Materialize as a view.
- Dedup only when staging is append-only:

      WITH dedup AS (
        SELECT *, row_number() OVER (PARTITION BY <natural_key> ORDER BY processing_date DESC) AS rn
        FROM {{ ref('stg_<table>') }}
      )
      SELECT cast(<col> AS <production_type>) AS <col>, processing_date
      FROM dedup WHERE rn = 1

- Null handling follows the production conventions for that data type (for example, text nulls to a placeholder, numeric nulls to zero, sentinel epoch dates to null). Take the convention from the production SQL, not from memory.

## Marts

- Reference intermediate models with `ref()`.
- Copy joins, filters and calculations from the production SQL when it exists. Do not rebuild logic from memory.
- Cast a calculated result inside the expression where it is computed.

## Tests

In each model's YAML:
- `unique` and `not_null` on every key at every layer.
- `relationships` from fact foreign keys to dimension keys.
- `accepted_values` for status-like columns with a known set.
- Short column descriptions only.

## Commands

    dbt compile --select <model>
    dbt build --select <model>+
    dbt run --select +<model>
    dbt run --full-refresh --select <model>

## Pitfalls

- Skipping a layer, such as marts reading straight from sources, creates hard-to-unwind debt.
- dbt or adapter versions that differ from the runner cause misleading cross-schema ref errors.
- Keep dates in variables, not hard-coded.

