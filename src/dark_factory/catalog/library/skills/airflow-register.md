---
name: airflow-register
description: "Procedimento guiado para registrar uma nova instância do Airflow no cofre de segredos: coleta nome, slug, URL e credenciais, salva o registro e valida pelo endpoint de health. Use para cadastrar um Airflow."
---

# Registro do Airflow

Guia o responsável passo a passo para registrar uma nova instância do Airflow (um cliente ou ambiente). As credenciais vão para o cofre de segredos da fábrica, nunca para o repositório nem para qualquer saída.

## Ferramentas necessárias

- `ask_owner` para coletar os dados de forma interativa.
- Uma ferramenta de banco de dados (o banco configurado) para o INSERT na tabela `clients`.
- Um shell para gravar o arquivo de credenciais com permissões restritas e testar a conexão.

## Fluxo completo

### Passo 1: coletar os dados

Pergunte em sequência:

```
Question 1: "What is the full name of the client?"
Question 2: "What is the slug (short nickname, no spaces, lowercase)?"
  -> Suggest: the name in lowercase without spaces
Question 3: "What is the Airflow base URL? (scheme, host and port, e.g. <host>:8082)"
Question 4: "Airflow user and password?"
  -> Ask for the two separately for clarity
```

### Passo 2: confirmar antes de salvar

Mostre um resumo e peça confirmação:

```
=== Confirm Registration ===
Name   : <name>
Slug   : <slug>
URL    : <url>
User   : <user>
File   : <secret-store>/<slug>.env
```

Prossiga somente depois que o responsável confirmar.

### Passo 3: INSERT do registro

```sql
INSERT INTO clients (name, slug, tenant_id, airflow_url, airflow_env)
VALUES ('<name>', '<slug>', '<tenant-or-placeholder>', '<url>', 'prod')
RETURNING id, name, slug, airflow_url;
```

Em caso de violação de UNIQUE (slug duplicado): informe o responsável e sugira um slug alternativo.

### Passo 4: criar o arquivo de credenciais

```bash
cat > <secret-store>/<slug>.env << 'EOF'
AIRFLOW_USER=<user>
AIRFLOW_PASSWORD=<password>
EOF
chmod 600 <secret-store>/<slug>.env
```

Confirme que o arquivo está dentro do cofre de segredos, que é ignorado pelo controle de versão.

### Passo 5: testar a conexão

```bash
source <secret-store>/<slug>.env
curl -s -u "$AIRFLOW_USER:$AIRFLOW_PASSWORD" <url>/api/v1/health
```

Interprete o resultado:
- `scheduler.status = healthy`: conexão OK, registro concluído.
- HTTP 401: credenciais erradas, peça correção.
- HTTP 403: o usuário não tem permissão; peça ao responsável que verifique o papel na interface do Airflow.
- Connection refused: URL errada ou Airflow fora do ar.

### Passo 6: relatório final

```
=== Client Registered Successfully ===
Name   : <name>
Slug   : <slug>
URL    : <url>
File   : <secret-store>/<slug>.env (chmod 600)
Record ID: <uuid>

Scheduler : healthy
MetaDB    : healthy

Next steps:
  list DAGs      -> see the available DAGs
  check health   -> monitor Airflow health
```

## Regras

- Slug sempre em minúsculas: normalize antes de salvar.
- Nunca exiba a senha em saídas ou logs.
- Sempre teste a conexão antes de declarar sucesso.
- Se o slug já existir no banco: pergunte se deve atualizar a URL ou usar outro slug.
- O cofre de segredos já é ignorado pelo controle de versão, então não é preciso alertar o responsável sobre isso.
