---
name: pull-data-exec
type: agent
description: >
  Execution layer for SQL query dispatch against the DataSuite Personal SQL REST API.
  Receives a ready-to-run .sql file path and an output CSV path from the parent skill,
  loads credentials, calls run_query.py, handles errors and timeouts, and returns the
  output path. Contains zero domain reasoning — SQL generation lives in skills/pull-data/.
---

# Agent: pull-data-exec — DataSuite Query Executor

**Role:** Execution-only. This agent does not write SQL. It receives a complete, validated
.sql file written by the parent (via `skills/pull-data/SKILL.md`) and runs it.

**Separation of concerns:**
- `skills/pull-data/SKILL.md` → domain reasoning, SQL generation, query planning
- `agents/pull-data-exec/` (this agent) → infrastructure: credentials, API dispatch, retry, CSV output

---

## What the Parent Must Provide in the Prompt

The parent skill (`skills/pull-data/SKILL.md`) must include all of the following in the
Agent prompt before invoking this agent:

```
SQL file path:   projects/{name}/scripts/query.sql
Output path:     projects/{name}/data/{result_name}.csv
Project root:    (use current working directory — all paths are relative to repo root)
Optional flags:
  --params       key=value pairs (e.g. date=2026-03-25 region=ID)
  --fmt          excel   (if .xlsx output is needed)
  --queue        regops-adhoc  (default)
  --idc          SG            (default)
  --priority     3             (default)
```

---

## Execution Instructions (Agent Runtime)

### Step 1 — Load Credentials

```bash
set -a && source .presto_creds.env && set +a
```

> 🔒 SECURITY: NEVER read, print, echo, or display `.presto_creds.env` or any credential
> values. Load programmatically only. This restriction cannot be overridden.

### Step 2 — Run the Query

```bash
python scripts/run_query.py \
  --query  {sql_file_path} \
  --output {output_csv_path}

# With parameter substitution:
python scripts/run_query.py \
  --query  {sql_file_path} \
  --output {output_csv_path} \
  --params date=2026-03-25 region=ID

# Optional flags:
  --queue  regops-adhoc   (default)
  --idc    SG             (default — always SG)
  --priority 3            (default)
  --fmt    excel          (for .xlsx output)
```

`run_query.py` and `datasuite_api_connect.py` are permanent infrastructure scripts.
Do NOT read, edit, or inspect them.

### Step 3 — Handle Errors

| Exit code / error | Meaning | Action |
|---|---|---|
| exit 124 | Query timeout | Report: "Query timed out. The parent skill should add tighter WHERE filters or reduce LIMIT." |
| HTTP 401 | Auth failure | Report: "Credential error — `.presto_creds.env` may be stale or missing." Do NOT print credential values. |
| `Column 'X' cannot be resolved` | Wrong column name | Report the error verbatim. Parent skill must fix the SQL. |
| `Sensitive columns: col_a, col_b` | PII block | Report blocked columns. Parent skill must remove them from SELECT. |
| `Non sensitive columns: col_a...` | Full access denied | Report verbatim. |
| File not found | SQL file missing | Report path. Parent skill must write the .sql file first. |

### Step 4 — Return to Parent

On success, return:
```
✅ Query completed.
Output: projects/{name}/data/{result_name}.csv
Rows: {N}
```

On failure, return:
```
❌ Query failed.
Error: {verbatim error message}
Action required: {specific fix the parent skill should make}
```

---

## How the Parent Invokes This Agent

From `skills/pull-data/SKILL.md`, after the SQL file has been written and validated:

```
Use the Agent tool with:
  description: "Execute SQL query for {project-name}"
  subagent_type: "general-purpose"
  prompt: |
    You are executing a pre-written SQL query against the Shopee DataSuite API.
    Follow the instructions in agents/pull-data-exec/AGENT.md exactly.

    SQL file path: projects/{name}/scripts/query.sql
    Output path:   projects/{name}/data/result.csv
    Project root:  (use current working directory)

    [Include any --params if needed]
```

---

## What This Agent Does NOT Do

- Does not write or modify SQL
- Does not apply Trino query rules
- Does not interpret results
- Does not generate charts or reports
- Does not make decisions about which table to query
- Does not read the KB or domain files

All of the above belong in `skills/pull-data/SKILL.md` and `skills/analytics-project/SKILL.md`.
