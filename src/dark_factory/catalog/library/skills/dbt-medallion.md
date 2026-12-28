---
name: dbt-medallion
description: "Especialista em dbt para arquitetura Medallion: cria modelos staging, intermediate e marts, gera YAML de sources e aplica convenções de nomes, camadas e testes. Use ao criar ou alterar modelos dbt."
---

# dbt para arquitetura Medallion

Gera modelos dbt seguindo um layout Medallion (staging, intermediate, marts) e definições de sources. Use sempre que criar ou manipular modelos dbt em qualquer camada.

OBRIGATÓRIO: antes de criar ou modificar QUALQUER modelo intermediate ou marts, consulte o papel de revisão de arquitetura (o papel responsável pelo desenho das camadas Medallion). Não pule esta etapa.

## Operações

Se a solicitação não nomear uma operação, peça os parâmetros necessários.

- staging `<table> <source_system>`: cria um modelo de staging (`stg_<table_name>.sql`).
- intermediate `<model_name>`: cria um modelo intermediate (`int_<model_name>.sql`).
- marts `<type> <table_name>`: cria um modelo de marts (`fato_<table_name>.sql` para fatos ou `dim_<table_name>.sql` para dimensões).
- source create `<source_name> <database> <schema>`: cria um novo arquivo YAML de source.
- source add table `<table>`: adiciona uma tabela a um YAML de source existente.
- source from-file `<path_to_schema.yml>`: lê um YAML de schema e gera um YAML de source com todas as suas tabelas.

## Procedimento - source create

1. Colete os parâmetros (pergunte se não forem fornecidos): `source_name` (nome do source no dbt, ex.: `ERP_SYS`, `CRM`); `database` (nome do banco no warehouse); `schema` (schema completo, ex.: `ERP_SYS.dbo`, `CRM.public`).
2. Localize a pasta de destino. OBRIGATÓRIO: pergunte ao usuário onde salvar o arquivo. Sugira locais comuns encontrados pesquisando o projeto (`models/staging/`, `models/01_staging/`, `models/sources/`). Se o usuário não indicar uma pasta, NÃO prossiga; peça o caminho.
3. Verifique se já existe um `source.yml` ou `_sources.yml` nessa pasta. Se existir: avise o usuário e pergunte se deve substituí-lo ou usar "source add table" para acrescentar tabelas. Se não existir: crie o arquivo com o template padrão (lista de tabelas vazia).
4. Gere o arquivo usando o template de source abaixo.
5. Confirme a saída: mostre o conteúdo gerado e o caminho do arquivo.

## Procedimento - source add table

1. Colete a `table` a adicionar (ex.: `CLIENT`, `ORDER`), se não tiver sido fornecida.
2. Localize o YAML de source existente pesquisando o projeto por `source.yml` ou `_sources.yml`. Um arquivo encontrado: confirme que é o correto. Vários: liste-os e pergunte qual usar. Nenhum: pergunte ao usuário se (a) o caminho está errado e deve ser corrigido, ou (b) um novo arquivo de source deve ser criado via "source create".
3. Leia o arquivo existente.
4. Verifique duplicatas na lista `tables:`. Se a tabela já existir: avise e não duplique. Caso contrário, adicione `- name: <TABLE>` em `tables:`, mantendo a ordem alfabética quando possível.
5. Salve e confirme: edite o arquivo e mostre o diff.

## Procedimento - source from-file

Cria ou popula um YAML de source extraindo todas as tabelas de um `schema.yml` de referência.

Formato de entrada aceito:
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
Campos relevantes: `database` (raiz), `schema[].name` (usado como `source_name` e `schema`), `schema[].tables[].name` (lista de tabelas).

1. Receba o caminho do arquivo de schema; pergunte se não for fornecido.
2. Leia e interprete o arquivo. Extraia: `database` (campo raiz); para cada entrada em `schema:`, `source_name = schema[i].name` e `tables = schema[i].tables[].name`. Se o arquivo não existir ou não seguir o formato esperado, informe o erro e pare.
3. OBRIGATÓRIO: colete e confirme os parâmetros do source com o usuário. NUNCA presuma os valores extraídos do arquivo: eles dependem do adaptador dbt configurado e podem diferir do arquivo de referência. Apresente os valores extraídos (name, database, schema) e peça ao usuário para confirmar ou corrigir os três: `name` (nome do source; aparece em `source('NAME', 'TABLE')`); `database` (banco/catálogo no warehouse; depende do adaptador: o Spark usa catálogo, o Snowflake usa database, etc.); `schema` (schema completo, ex.: `MY_DB.dbo`, `ERP_SYS.public`, `dbo`; depende do banco de origem). Prossiga SOMENTE depois que o usuário confirmar ou fornecer os três.
4. Mostre um resumo e peça confirmação antes de gerar: caminho do arquivo, database confirmado, sources encontrados com contagem de tabelas e nomes de exemplo, "prosseguir?".
5. Localize a pasta de destino: pergunte ao usuário, sugerindo pastas comuns encontradas pesquisando o projeto.
6. Verifique se já existe um YAML de source ali. Se existir, pergunte se deve SUBSTITUIR ou MESCLAR (acrescentar novas tabelas sem duplicatas). Caso contrário, crie-o com todas as tabelas extraídas.
7. Gere o YAML de source para cada source encontrado, seguindo o template de source, usando os valores confirmados no passo 3. Tabelas em ordem alfabética dentro de cada source.
8. Confirme a saída: conteúdo gerado, caminho do arquivo e número total de tabelas incluídas.

## Procedimento - staging

1. Colete os parâmetros base (pergunte se não forem fornecidos): `table_name` (ex.: `CLIENT`, `ORDER`); `source_system` (ex.: `ERP_SYS`, `CRM`); `base_sql` opcional (um SQL de referência para extrair colunas). Se nenhum SQL for fornecido, use `SELECT *` (o padrão).
2. Analise o SQL (somente se fornecido). Extraia: (a) o nome da tabela da cláusula `FROM` principal, ignorando aliases, schemas e subconsultas; se encontrado, use-o como `table_name` (substitui o passo 1; confirme com o usuário); (b) a lista de colunas da cláusula `SELECT`, preservando aliases (`PERSON_SEQ AS person_id` mantém o alias `person_id`), ignorando expressões complexas (inclua a coluna bruta com um comentário `-- verify`) e excluindo colunas de metadados (`INGESTION_DATE`, `add_metadata`) já presentes no SQL. Se o SQL não puder ser interpretado, avise o usuário e use `SELECT *`.
3. Verifique se o modelo de staging já existe (`stg_<table_name>.sql` na pasta de staging do projeto).
   - Cenário A, arquivo EXISTE: leia-o; identifique o bloco `SELECT` existente; insira as colunas extraídas dentro do `SELECT`, ANTES da coluna de data de ingestão e de `add_metadata`; não duplique colunas já presentes; edite o arquivo; mostre o diff e termine (pule os passos 4-6).
   - Cenário B, arquivo NÃO existe: continue no passo 4.
4. (Somente para arquivos novos.) SEMPRE pergunte: "A tabela será incremental? (a) Não, full refresh (PADRÃO); (b) Sim, incremental." Sem resposta ou em dúvida, NÃO é incremental. Se sim, colete também `unique_key` (coluna de chave única) e `incremental_date_column` (coluna de data usada no filtro).
5. Localize a pasta de destino. Se quem chamou forneceu a pasta de destino, use-a diretamente sem perguntar. Caso contrário, pesquise o projeto pela estrutura de staging (`models/staging/`, `models/01_staging/`); se não encontrar, pergunte ao usuário.
6. Gere o arquivo SQL a partir do template correspondente: com SQL -> colunas explícitas extraídas no passo 2; sem SQL -> template padrão `SELECT *`.
7. Confirme a saída: conteúdo gerado, caminho do arquivo e próximos passos do dbt.

## Template de source

Arquivo: `models/staging/source.yml` (ou a pasta indicada pelo usuário).
```yaml
version: "2"

sources:
  - name: <SOURCE_NAME>
    database: <DATABASE>
    schema: <SOURCE_NAME>.dbo

    tables:
      - name: <TABLE>
```
Regras:
- `name` do source: exatamente como aparece no sistema de origem (ex.: `ERP_SYS`).
- `database`: nome do banco no warehouse.
- `schema`: padrão `<SOURCE_NAME>.dbo`, salvo se o usuário indicar outra coisa.
- Cada tabela é um item `- name:` dentro de `tables:`.
- Mantenha as tabelas em ordem alfabética.

Exemplo com várias tabelas: source `ERP_SYS`, database `ANALYTICS_DB`, schema `ERP_SYS.dbo`, tabelas `CLIENT`, `RIGHTS`, `ORDER`, `PAYMENTS` (em ordem alfabética no arquivo).

## Templates de staging

Staging full refresh sem SQL (padrão), arquivo `models/staging/stg_<table_name>.sql`:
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

Staging full refresh COM SQL (colunas explícitas): mesmo arquivo, mas substitua `*` pela lista explícita de colunas (`<COLUMN_A>, <COLUMN_B>, <COLUMN_C>`) na mesma ordem do SQL original. Quando as colunas forem extraídas de um SQL, NÃO use `*`.

Observações: `table_name` em MAIÚSCULAS, sem aspas externas, na variável Jinja; `source_system` com aspas simples internas; a macro `add_metadata` adiciona as colunas padronizadas de metadados.

Staging incremental (com ou sem SQL; mesmo corpo acima, com colunas explícitas quando houver SQL), com um cabeçalho de config e um filtro incremental:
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

## Template de intermediate

Arquivo: `models/intermediate/int_<original_table_name>.sql`: um modelo por tabela de staging, nomeado com o nome original da tabela em minúsculas (ex.: `int_ledger_entry` para `LEDGER_ENTRY`). Materialização: SEMPRE `view` (`+materialized: view`).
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
Regras de intermediate (OBRIGATÓRIAS):
- 1 tabela = 1 modelo. Os nomes de tabelas e colunas são os originais, nunca renomeados.
- SEM JOIN. O modelo int lê de um único modelo de staging via `ref('stg_...')`.
- SEM regra de negócio: nada de somas, subtrações, fórmulas, agregações, COALESCE de negócio ou aliases de negócio. Isso pertence ao mart.
- Permitido: `CAST` usando o tipo que a produção usa (quando a produção só usa a coluna bruta em join ou filtro, mantenha o tipo original); `CASE WHEN` de tratamento de dados (proteção para texto não numérico, valores sentinela) e colunas novas de tratamento com sufixo explícito (`_INTEGER`, `_DATE`); tratamento de NULL equivalente à rotina de tratamento de nulos da produção (abaixo); deduplicação pela chave natural (`ROW_NUMBER`) SOMENTE se o modelo de staging for incremental append. Se o staging for `table` ou `merge` com `unique_key`, não há deduplicação.
- Tratamento de NULL (rotina da produção): STRING nulo -> `'N/I'`; INTEGER/DOUBLE nulo -> `0`; DECIMAL nulo -> `0.0`; DATE `1970-01-01` -> NULL; TIMESTAMP `1970-01-01 03:00:00` -> NULL. Aplique no modelo int como casts/CASE WHEN.
- Inclua `processing_date` (fuso do projeto, igual ao do staging).
- Proibido: prefixo `dim_` ou `fato_`, nomes no plural ou renomeados.
- O DECODE do Oracle continua via a macro `{{ decode('col', "'v1'", "'r1'") }}` quando for tratamento de dados, não regra de negócio.

## Templates de marts

Dimensão, arquivo `models/marts/<domain>/dim_<table_name>.sql`:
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

Fato, arquivo `models/marts/<domain>/fato_<table_name>.sql`:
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
Domínio: SEMPRE pergunte ao usuário antes de criar o arquivo (exemplos: `sales`, `inventory`, `finance`, `logistics`). NUNCA use o nome do banco ou sistema de origem como pasta.

Regras de marts (OBRIGATÓRIAS):
- TODAS as regras de negócio ficam no mart: cálculos (somas, subtrações, fórmulas, CASE de negócio), COALESCE de negócio, joins, criação de chaves, aliases de negócio e organização de colunas.
- O cast do resultado de um cálculo permanece no mart, porque faz parte da expressão (ex.: `CAST(... AS DECIMAL(15,3))` sobre um total de imposto).
- SEM deduplicação no mart. Duplicatas são resolvidas no modelo int; um número de linha no mart significa que o modelo int está errado.
- Sempre referencie modelos intermediate via `ref('int_...')`.
- Fonte da verdade: o SQL e a lógica do projeto de produção (seu código silver/gold na branch principal) é a referência para joins, filtros, cálculos, casts e tratamento de NULL. Não recrie a lógica de memória.
- Inclua `processing_date` no fuso do projeto.
- Dimensões: 1ª coluna = `id_dim_<name>` gerada via `md5(CAST(<col> AS VARCHAR))` (chave primária); atributos no meio; IDs de snowflake (FKs para outras dimensões) no final, antes de `processing_date`.
- Fatos: 1ª coluna = `chave` (chave primária do fato); métricas no meio; todos os `id_dim_*` (FKs para dimensões) no final, antes de `processing_date`.
- Chave substituta: sempre `md5(CAST(<source_col> AS VARCHAR))`; nunca `hex()` nem sequência.

## Convenções

- Arquivo de staging: `stg_<table_name>.sql`. Arquivo de intermediate: `int_<original_table>.sql` (1 modelo por tabela de staging). Dimensão de marts: `marts/<domain>/dim_<table_name>.sql`; fato de marts: `marts/<domain>/fato_<table_name>.sql`; domínio definido pelo usuário, SEMPRE perguntado, NUNCA o nome do banco ou sistema.
- Variáveis Jinja: `table_name` sempre em MAIÚSCULAS, sem aspas externas (`'CLIENT'`); `source_system` com aspas simples internas (`"'ERP_SYS'"`); `file_format` com aspas simples internas (`"'iceberg'"`).
- Macro de metadados: `{{ add_metadata(table_name, source_system, file_format) }}`.
- Coluna de auditoria: `INGESTION_DATE` no staging (fuso do projeto); `processing_date` em int/marts (fuso do projeto).
- O staging usa `SELECT *` por padrão (sem SQL de base); quando há um SQL, liste as colunas explicitamente. Quando um SQL é a base: extraia o nome da tabela e as colunas do SELECT e verifique se o staging já existe antes de criar. Se `stg_<table>.sql` já existir, acrescente as colunas extraídas (sem duplicar) em vez de recriá-lo.
- Incremental por padrão: NÃO; pergunte sempre, mas nunca presuma.
- Filtro incremental: `CAST(<date_col> AS DATE) >= max(CAST(<date_col> AS DATE))`.
- Chave substituta (marts): `md5(CAST(<source_col> AS VARCHAR))`, nunca `hex()` nem sequência.
- Ordem de colunas da dimensão: `id_dim_*` (PK), atributos descritivos, IDs de snowflake, `processing_date`. Ordem de colunas do fato: `chave` (PK), métricas/medidas, `id_dim_*` (FKs), `processing_date`.

## Arquitetura de camadas (Medallion no dbt)

REGRA: consulte o papel de revisão de arquitetura antes de criar modelos intermediate ou marts.
- `sources/`: definições YAML das fontes externas.
- `staging/` (Bronze/Silver): `SELECT *` com metadados, 1:1 com a origem. SEM regras de negócio, SEM COALESCE, SEM CASE WHEN. Arquivo `stg_<original_table>.sql`.
- `intermediate/` (Silver independente de origem): 1 modelo por tabela de staging, materializado como view. Nomes e tipos originais (ou o tipo da produção quando houver CAST). Permitido: CAST, deduplicação (somente se o staging for append), CASE WHEN de tratamento de dados, tratamento de NULL (rotina da produção), colunas novas de tratamento. PROIBIDO: JOIN, cálculo de negócio, aliases de negócio. Arquivo `int_<original_table>.sql`.
- `marts/` (Gold): joins, aliases de negócio, TODAS as regras de negócio (cálculos, COALESCE, CASE de negócio), chaves substitutas md5. Sem deduplicação (resolvida no int). Fonte da verdade: o SQL de produção. Arquivos `marts/<domain>/fato_<table>.sql` e `marts/<domain>/dim_<table>.sql`.

## Comandos úteis do dbt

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

## Exemplos resolvidos

- Source create: `ERP_SYS`, database `ANALYTICS_DB`, schema `ERP_SYS.dbo` -> arquivo `models/staging/source.yml` com version "2", a entrada do source e uma lista `tables:` vazia. Source add table `CLIENT` -> o mesmo arquivo com `- name: CLIENT` em `tables:`.
- Source from-file: schema de entrada com database `MY_DB` e tabelas `SALES_ORDER`, `INVOICE_HEADER`, `PERSON` -> source gerado (name, database `MY_DB`, schema `MY_DB.dbo`) com as tabelas ordenadas alfabeticamente no arquivo (`INVOICE_HEADER`, `PERSON`, `SALES_ORDER`).
- Staging full refresh: `CLIENT` de `ERP_SYS` -> `models/staging/stg_client.sql` usando o template padrão `SELECT *` com `table_name = 'CLIENT'`, `source_system = "'ERP_SYS'"`.
- Staging incremental: `PAYMENTS` de `ERP_SYS`, unique_key `PAYMENT_ID`, coluna de data `PAYMENT_DATE` -> `stg_payments.sql` com o cabeçalho de config incremental e o filtro `WHERE CAST(PAYMENT_DATE AS DATE) >= (select max(CAST(PAYMENT_DATE AS DATE)) from {{ this }})` dentro de `is_incremental()`.
- Intermediate, 1:1 com um modelo de staging (`int_ledger_entry` sobre `stg_ledger_entry`): um `CAST(<col> AS <type>)` por coluna usando os tipos da produção (ex.: `CAST(ENTRY_TS AS TIMESTAMP)`, uma coluna de tratamento `CAST(ENTRY_TS AS DATE) AS ENTRY_TS_DATE`, `CAST(QTY AS DECIMAL(15,3))`), mais `processing_date`, `FROM {{ ref('stg_ledger_entry') }}`. Sem JOIN, sem cálculo; qualquer total de negócio derivado é calculado no mart de fatos.
- Dimensão de marts (`dim_manager`): primeira coluna `md5(CAST(id_dim_manager AS VARCHAR)) AS id_dim_manager`, depois atributos descritivos (status, código, nome, identificação fiscal, campos de endereço, telefone), depois (se houver) IDs de snowflake, depois `processing_date`; `FROM {{ ref('manager') }}`.
- Dimensão de marts com snowflake (`dim_product`): chave substituta `id_dim_product` primeiro; atributos descritivos (data de alteração, código, descrição, status, unidade, códigos e nomes de tipo, quantidade, peso, custo médio); IDs de snowflake por último (`md5(CAST(id_dim_family AS VARCHAR)) AS id_dim_family`, `id_dim_group` idem); `processing_date`; `FROM {{ ref('int_product') }}`.

## Boas práticas

Fazer:
- Use incremental somente em tabelas de alto volume (> 500k linhas).
- Teste `unique` e `not_null` nas chaves de cada camada.
- Documente as colunas no `_models.yml` correspondente.
- Use `CAST(<column> AS DATE)` no filtro incremental para consistência de tipo.
- No staging: `SELECT *` com `add_metadata`; não mapeie colunas individualmente.
- No intermediate: somente casts, deduplicação (se o staging for append), CASE WHEN de tratamento de dados e colunas novas de tratamento; 1 modelo por tabela; view.
- No mart: joins, aliases de negócio e TODAS as regras de negócio; a fonte da verdade é o SQL de produção.

Evitar:
- Pular camadas: ir de raw direto para o mart cria dívida técnica.
- Datas fixas no código; use `{{ var('start_date') }}`.
- Regras de negócio no intermediate (elas pertencem ao mart).
- JOIN ou cálculo de negócio no intermediate.
- Renomear tabelas ou colunas no intermediate.
- Presumir que uma tabela é incremental sem confirmar com o usuário.
- Duplo underscore em nomes de arquivo (`stg_erp__client`); o padrão atual é `stg_client`.

## Estratégias incrementais disponíveis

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
