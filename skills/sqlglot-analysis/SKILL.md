---
name: sqlglot-analysis
description: >
  Structural SQL pre-analysis using sqlglot (Trino dialect). Run before any manual
  deep-dive on a SQL file to extract deterministic structural facts: source tables,
  CTE names and output columns, CTE dependency graph, join types, window functions,
  integer literals (potential magic numbers/status codes), CASE WHEN branches, pipeline
  targets, storage format, partition columns, Trino-specific functions, and optional
  Spark transpilation. Use this skill whenever the study-raw-queries agent (or any
  other agent) is about to analyze a SQL file.
---

# Skill: sqlglot-analysis — Structural SQL Pre-Analysis

**Invoked by:** `agents/study-raw-queries/AGENT.md` (Step 1.5 — after reading the file, before deep-dive)
**Script:** `skills/scripts/analyze_sql.py`
**Dialect:** Trino (primary) — Spark available via `--spark` flag

---

## When to Use

Invoke immediately after reading a SQL file and before any manual analysis:

1. To confirm source tables (ground truth — overrides visual inspection)
2. To map the full CTE structure without missing any CTE
3. To surface all integer literals as a "magic number checklist" for the deep-dive
4. To confirm JOIN types (LEFT vs INNER is frequently misread in dense SQL)
5. To identify Trino-specific functions and their Spark equivalents
6. To confirm pipeline target table name, storage format, and partition columns
7. To detect ${param} variables (for dashboard/parameterized classification)

---

## CLI Usage

```bash
# Standard analysis (Trino dialect, compact JSON)
python3 skills/scripts/analyze_sql.py raw-queries/archive/my_query.sql

# With Spark transpilation (adds spark_transpilation + dialect_changes fields)
python3 skills/scripts/analyze_sql.py raw-queries/archive/my_query.sql --spark

# Pretty-print for readability
python3 skills/scripts/analyze_sql.py raw-queries/archive/my_query.sql --pretty

# From stdin (pipe)
cat my_query.sql | python3 skills/scripts/analyze_sql.py -
```

Run from the project root (`ai-sql-agent/`).

---

## Output Fields Reference

| Field | Type | What it tells you |
|---|---|---|
| `query_type` | str | `pipeline_ctas` / `pipeline_insert` / `pipeline_multi` / `adhoc_or_dashboard` |
| `is_pipeline` | bool | True if any of the pipeline_* types |
| `detected_params` | list[str] | All `${VAR}` parameter names found → confirms dashboard/parameterized |
| `parse_errors` | list[str] | Non-empty = sqlglot couldn't parse; treat as partial result |
| `warnings` | list[str] | Non-fatal issues (e.g., Spark transpilation failed) |
| `source_tables` | list[str] | Schema-qualified real table refs, CTEs and CTAS target excluded |
| `cte_count` | int | Number of CTEs |
| `cte_names` | list[str] | CTE names in alphabetical order |
| `cte_details` | dict | `{cte_name: [output_col1, ...]}` — columns each CTE outputs |
| `cte_dependencies` | dict | `{cte_name: {cte_deps: [...], table_deps: [...]}}` — DAG |
| `create_target` | str\|null | `schema.table_name` for CTAS |
| `insert_target` | str\|null | `schema.table_name` for INSERT INTO |
| `storage_format` | str\|null | `ORC` / `PARQUET` / null |
| `partition_cols` | list[str] | Partition columns declared in CREATE TABLE WITH(...) |
| `window_functions` | list[dict] | `{function, partition_by, order_by}` per window |
| `aggregate_functions` | list[str] | sqlglot class names (e.g., `Count`, `ApproxQuantile`) |
| `joins` | list[dict] | `{type, table, on}` — type is `LEFT`, `INNER`, `RIGHT`, `CROSS`, etc. |
| `has_subquery` | bool | True if any inline subquery (vs. CTE) |
| `has_case_when` | bool | True if any CASE WHEN |
| `case_when_branches` | list[dict] | `{when, then}` pairs — up to 20 |
| `integer_literals` | list[str] | All distinct integer literals sorted ascending |
| `string_literals` | list[str] | All distinct string literals (PARAM_ excluded) |
| `trino_only_functions` | list[dict] | `{trino_function, spark_equivalent, same_name}` |
| `spark_transpilation` | str\|null | Full Spark SQL (only with --spark flag) |
| `dialect_changes` | list[str] | Human-readable diff of Trino→Spark changes (only with --spark) |

---

## Interpreting the Output: Decision Guide for study-raw-queries

### 1. Query type classification

| sqlglot says | Action |
|---|---|
| `pipeline_ctas` or `pipeline_insert` | Classify as `pipeline`. Proceed to Step 2a. |
| `pipeline_multi` | Multiple statements in file — check if it's CREATE+INSERT pair (one pipeline). |
| `adhoc_or_dashboard` | Classify as adhoc or dashboard based on `detected_params` (params → dashboard, no params → adhoc). |

### 2. Source tables

Use `source_tables` as the authoritative list for:
- `tables_used` field in the JSONL record
- The **Source Tables** table in the pipeline MD file
- Checking against Data Map (`check-data-map` skill) for unknown tables

> ⚠️ sqlglot resolves `${cid}` suffixes to `_id` (Indonesia placeholder). The real table pattern is `{schema}.{base_table}_{cid}`. Replace `_id` suffix with `_{cid}` in the JSONL record.

### 3. CTE dependency graph

Use `cte_dependencies` to write the **CTE Breakdown** section in correct execution order:

```
# Execution order from cte_dependencies:
# 1. CTEs with empty cte_deps → they read from source tables directly
# 2. CTEs that depend on those → second tier
# 3. Etc.
```

If `cte_deps` is non-empty for a CTE, that CTE's description must reference what it receives from upstream CTEs.

### 4. Integer literals checklist

`integer_literals` is a **complete list of all hardcoded integers** sqlglot found. Every item must be accounted for in `magic_numbers` in the JSONL record. Common mappings in SPX context:

| Value | Likely meaning — verify against KB |
|---|---|
| 1 | Status: LMHub_Received — or ROW_NUMBER() dedup filter |
| 2 | Status: Delivering |
| 4 | Status: Delivered |
| 5 | Status: OnHold |
| 3, 12, 17 | `station_type` values for LM hubs (hub type filter) |
| 24 | Same-day delivery window in hours |
| 1000 | Millisecond-to-second conversion (UNIX timestamps) |

> If an integer appears that you don't recognize, it's a mandatory SMART call.

### 5. Window functions

Each entry in `window_functions` identifies a deduplication or ranking pattern. For study-raw-queries:
- `RowNumber` → confirm PARTITION BY + ORDER BY → document dedup logic in cte_logic
- `Rank` / `DenseRank` → same treatment
- `Lag` / `Lead` → flag for time-series logic documentation
- `Sum` / `Count` with window → running total pattern

### 6. JOIN types

sqlglot-reported join types are ground truth. Correct common misreadings:
- LEFT JOIN: rows in left table even without match → outer join semantics
- INNER JOIN: only matching rows → filtering effect
- If the final output uses LEFT JOIN but cte_dependencies shows INNER JOINs inside CTEs, both are significant

### 7. Trino-specific functions

`trino_only_functions` identifies functions that will fail or behave differently on Spark. For the JSONL record:
- Add to `hidden_logic` if the function carries non-obvious semantics
- Add to `reusable_sql_components` if the pattern is commonly reused (e.g., JSON_EXTRACT_SCALAR for content parsing)

### 8. ${param} variables

If `detected_params` is non-empty:
- The query is parameterized → `query_type = "dashboard"` in JSONL
- List the parameters in `filters_constraints` under `nl_question`
- Note: sqlglot replaces `_{cid}` table suffixes with `_id` — the JSONL should use `_{cid}`

---

## What sqlglot Cannot Do — Do Not Rely On It For:

| Limitation | Why it matters |
|---|---|
| **Business semantics** | `status = 4` being "Delivered" requires KB cross-reference — sqlglot only sees the integer 4 |
| **JSON path semantics** | `$.driver_id` is extracted as a string literal — no type info or business meaning |
| **Infer CID from table suffix** | `_id` placeholder ≠ Indonesia necessarily — always use `_{cid}` in JSONL |
| **Comment content** | SQL comments are discarded — manual read required for business context in comments |
| **Variable-based IN lists** | `IN (${status_list})` cannot be parsed as an integer list — document separately |
| **Trino-specific CREATE TABLE syntax variations** | If `parse_errors` is non-empty, the structural result is partial — still useful but not complete |
| **Stored procedures / EXECUTE / dynamic SQL** | Not parseable |
| **Multi-statement files with mixed DDL** | Partial parse — use `pipeline_multi` type with caution |

---

## Known Parse Failures and Mitigations

| SQL Pattern | Behavior | Mitigation |
|---|---|---|
| `CREATE TABLE ... WITH (partitioned_by = ARRAY[...])` | Parses correctly via CTAS path | None needed |
| `INSERT INTO ... PARTITION (col1, col2)` | `insert_target` includes PARTITION clause — strip it | `result['insert_target']` strips automatically |
| `${cid}` in table name suffix | Replaced with `_id` for parsing | In JSONL, substitute `_id` → `_{cid}` |
| `${status_list}` in `IN()` | Parsed as string literal `'PARAM_status_list'` | Document in `detected_params`; resolve manually |
| Very long SQL (>500 CTEs) | May parse slowly | No action — sqlglot handles it |
| CREATE TABLE with no CTAS (DDL only) | `source_tables` will be empty | Expected — no SELECT = no source tables |

---

## Dependency

`sqlglot` must be installed:

```bash
pip install sqlglot --break-system-packages
```

Current tested version: **30.1.0** (2026-03). The script is forward-compatible — sqlglot follows semantic versioning.
