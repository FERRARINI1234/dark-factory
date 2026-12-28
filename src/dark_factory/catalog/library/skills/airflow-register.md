---
name: airflow-register
description: "Guided procedure to register a new Airflow instance in the factory's secret store: collect name, slug, URL and credentials, save the record, store credentials safely and validate with the health endpoint."
---

# Airflow Register

Guides the owner step by step to register a new Airflow instance (a client or environment). Credentials go to the factory's secret store, never into the repository or into any output.

## Tools needed

- `ask_owner` to collect the data interactively.
- A database tool (the configured database) for the INSERT into the `clients` table.
- A shell to write the credentials file with restricted permissions and to test the connection.

## Full flow

### Step 1: Collect the data

Ask in sequence:

```
Question 1: "What is the full name of the client?"
Question 2: "What is the slug (short nickname, no spaces, lowercase)?"
  -> Suggest: the name in lowercase without spaces
Question 3: "What is the Airflow base URL? (scheme, host and port, e.g. <host>:8082)"
Question 4: "Airflow user and password?"
  -> Ask for the two separately for clarity
```

### Step 2: Confirm before saving

Show a summary and ask for confirmation:

```
=== Confirm Registration ===
Name   : <name>
Slug   : <slug>
URL    : <url>
User   : <user>
File   : <secret-store>/<slug>.env
```

Proceed only after the owner confirms.

### Step 3: INSERT the record

```sql
INSERT INTO clients (name, slug, tenant_id, airflow_url, airflow_env)
VALUES ('<name>', '<slug>', '<tenant-or-placeholder>', '<url>', 'prod')
RETURNING id, name, slug, airflow_url;
```

On a UNIQUE violation (duplicate slug): tell the owner and suggest an alternative slug.

### Step 4: Create the credentials file

```bash
cat > <secret-store>/<slug>.env << 'EOF'
AIRFLOW_USER=<user>
AIRFLOW_PASSWORD=<password>
EOF
chmod 600 <secret-store>/<slug>.env
```

Confirm the file is inside the secret store, which is ignored by version control.

### Step 5: Test the connection

```bash
source <secret-store>/<slug>.env
curl -s -u "$AIRFLOW_USER:$AIRFLOW_PASSWORD" <url>/api/v1/health
```

Interpret the result:
- `scheduler.status = healthy`: connection OK, registration complete.
- HTTP 401: wrong credentials, ask for a correction.
- HTTP 403: the user lacks permission, tell the owner to check the role in the Airflow UI.
- Connection refused: wrong URL or Airflow is down.

### Step 6: Final report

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

## Rules

- Slug always lowercase: normalize before saving.
- Never display the password in outputs or logs.
- Always test the connection before declaring success.
- If the slug already exists in the database: ask whether to update the URL or use another slug.
- The secret store is already ignored by version control, so there is no need to warn the owner about it.
