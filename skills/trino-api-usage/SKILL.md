---
name: trino-api-usage
description: "Trino/Presto API connection reference — credentials, DataSuite REST API, partition rules, and queue configuration. Use when troubleshooting API connection issues, understanding partition rules, or setting up a new query connection. Triggers on: Trino connection, API connection, DataSuite API, credentials, JDBC error, access denied, partition rules, queue config, idc region."
---

# Trino/Presto — API Connection, Credentials, Partition Rules

**Source:** `raw-kb/SKILL.md` + DI-PersonalSQLAPIQuickStart PDF + live exploration 2026-03-24
**See also:** [trino_query_patterns.md](../trino-query-patterns/SKILL.md) | [trino_optimization.md](../trino-optimization/SKILL.md)

---

## Connection Method

SPX uses the **Shopee DataSuite Personal SQL REST API** — NOT JDBC.

> ⚠️ Direct JDBC connections blocked since Oct 2025. Never use `pyhive`, `sqlalchemy+Presto`, or `trino-python-client` — they fail with `Access Denied: JDBC access denied`.

### Helper Script

Always use: `scripts/datasuite_api_connect.py`

```python
import sys
sys.path.insert(0, "/sessions/<session>/mnt/ai-sql-agent/scripts")
from datasuite_api_connect import run_query, save_results
```

### Credentials

Stored in `.presto_creds.env`:
```
PERSONAL_TOKEN=your_token_here
END_USER_EMAIL=your.email@shopee.com
```

Load silently before running Python:
```bash
set -a && source .presto_creds.env && set +a && python script.py
```

**Never print, cat, or hardcode credentials.** Never use `&` background processes — they won't inherit env vars.

---

## IDC and Queue

**Always use `idc='SG'`** for all `spx_mart` queries.

| IDC | Result |
|---|---|
| `idc='ID'` | Fails: `No such queue: ID_SeaMoney_regops-adhoc` |
| `idc='USEast'` | Fails: `Table does not exist` (hive catalog, not hudi) |
| `idc='SG'` | ✅ Works for all spx_mart tables |

Queue: `regops-adhoc` (default, do not change)

The API may intermittently return `No catalog 'hudi'` on SG — retry once if this happens.

---

## Mandatory Partition Filters

**ALL queries on spx_mart tables MUST include all three partition filters:**

```sql
WHERE grass_date = '2026-03-23'   -- or a range
  AND grass_region = 'ID'          -- 2-letter uppercase country code
  AND tz_type = 'local'            -- always 'local' for business analysis
```

Omitting any will cause a full table scan or catalog resolution errors.

---

## grass_date Type — CRITICAL

Different tables have different `grass_date` column types:

| Table | grass_date type | Correct syntax |
|---|---|---|
| `dwd_spx_fleet_order_tracking_ri_{cid}` | **VARCHAR** | `grass_date = '2026-03-23'` |
| `dwd_spx_fleet_order_ri_{cid}` | **VARCHAR** | `grass_date = '2026-03-23'` |
| `dwd_spx_fleet_order_df_{cid}` | **DATE** | `grass_date = DATE '2026-03-23'` |
| `dim_spx_station_{cid}` | **DATE** | `grass_date = DATE '2026-03-23'` |
| `dwd_spx_wf_driver_ri_{cid}` | **No partition** | Omit entirely |

Wrong type causes: `Cannot apply operator: varchar <= date` or `IN value and list items must be same type`.

When joining tracking_ri (VARCHAR) to dim_spx_station (DATE):
```sql
ON stn.grass_date = CAST(ot.grass_date AS DATE)
```

Full partition date type list: see [dim_core.md → Partition Date Type Summary](../tables/dim_core.md)

---

## Running a Query — Standard Method

Write SQL in a dedicated `.sql` file, then call the universal runner:

```bash
# From repo root, always load credentials first
set -a && source .presto_creds.env && set +a && \
python skills/scripts/run_query.py \
  --query  projects/{project}/scripts/query.sql \
  --output projects/{project}/data/result.csv

# With parameter substitution ({placeholders} in .sql file)
python skills/scripts/run_query.py \
  --query  projects/{project}/scripts/query.sql \
  --output projects/{project}/data/result.csv \
  --params date=2026-03-24 region=ID

# Excel output
python skills/scripts/run_query.py --query ... --output result.xlsx --fmt excel
```

**`scripts/run_query.py` is permanent — never edit it.** See its docstring for full usage.

### Direct Python (KB learning / one-off exploration only)

```python
import sys; sys.path.insert(0, "scripts")
from datasuite_api_connect import run_query, save_results

df = run_query("""
    SELECT status, status_desc, content_station_name, COUNT(*) AS cnt
    FROM spx_mart.dwd_spx_fleet_order_tracking_ri_id
    WHERE grass_date = '2026-03-23'
      AND grass_region = 'ID'
      AND tz_type = 'local'
      AND status IN (1, 2, 4, 5)
    GROUP BY status, status_desc, content_station_name
    ORDER BY cnt DESC
""", idc='SG')
save_results(df, "main-kb/query-cache/result_YYYYMMDD.csv")
```

Use this form only for KB learning queries. For all analytical projects, use `run_query.py` above.

---

## API Flow (handled automatically by helper)

| Step | Method | Endpoint |
|---|---|---|
| Submit | POST | `/dataservice/personal/query/presto` |
| Poll | GET | `/dataservice/personal/status/<jobId>` |
| Fetch | GET | `/dataservice/personal/result/<jobId>` |

Default: `prestoQueue=regops-adhoc`, `idcRegion=SG`, `priority=3`

⚠️ `pageSize` in status response = **total row count**, not page count. Don't loop `pageSize` times.

> 🐛 **KNOWN BUG — ROW TRIPLICATION:** For results exceeding ~20K rows, `pageSize` reports approximately **3× the actual page count**. The pagination loop in `datasuite_api_connect.py` treats this as a signal to keep fetching, so it fetches the same page(s) three times — triplicating every row in the output. This was confirmed during the PH SKU Split Backtest (2026-03-25): a 20K-row result was returned as 60K rows (3×), and a driver-level 140K-row result was actually 20K unique rows.
>
> **Always run this check immediately after any pull that returns > 10K rows:**
> ```python
> DEDUP_COLS = ['delivered_date', 'dest_station_id', ...]  # your grain columns
> before = len(df)
> df = df.drop_duplicates(subset=DEDUP_COLS)
> if len(df) < before:
>     print(f"⚠️ Triplication detected: {before:,} → {len(df):,} rows. Saving deduped version.")
>     df.to_csv(output_path, index=False)
> ```
> For daily analytical data, a useful heuristic: if rows/day > 5,000 for a station-level aggregation, suspect triplication.
> **This bug should be reported to the DataSuite team.**

---

## Saving Results

```python
# KB learning queries → save to query-cache
save_results(df, "main-kb/query-cache/name_YYYYMMDD.csv", fmt="csv")

# Analytical project data → save inside the project folder
save_results(df, "projects/{project}/data/result.csv", fmt="csv")
```

---

## Two-Phase Execution (for large datasets, avoids OOM)

**Phase 1 — Data fetch (minimal imports):**
```python
from datasuite_api_connect import run_query, save_results
df = run_query(sql, idc='SG')
save_results(df, "output.csv")
```

**Phase 2 — Analysis / plotting (load from CSV):**
```python
import pandas as pd
import matplotlib.pyplot as plt
df = pd.read_csv("output.csv")
# ... plot/analyze
```

---

## Post-Pull Data Validation Checklist

Run these checks **every time** after loading a CSV from a DataSuite pull, before any downstream computation:

```python
# 1. Row count and grain check
print(f"Raw rows: {len(df):,}")
print(f"Days covered: {df['delivered_date'].nunique()}")
print(f"Rows per day avg: {len(df)/df['delivered_date'].nunique():.0f}")

# 2. Dedup on grain key (catches triplication)
DEDUP = ['delivered_date', 'dest_station_id', 'dest_station_name', 'allowance_region', 'fleet_cat']  # adjust to your grain
before = len(df)
df = df.drop_duplicates(subset=DEDUP)
assert len(df) == before, f"DUPLICATES FOUND: {before:,} → {len(df):,}. Do not proceed."

# 3. Validate last day completeness
last_day_cnt = df[df['delivered_date'] == df['delivered_date'].max()]['total_cnt'].sum()
prev_day_cnt = df.groupby('delivered_date')['total_cnt'].sum().iloc[-2]
if last_day_cnt < prev_day_cnt * 0.5:
    print(f"⚠️ Last day looks truncated: {last_day_cnt:,} vs prev {prev_day_cnt:,}")

# 4. Validate known anchor (e.g., Feb 1 PH baseline)
FEB1_ANCHOR = 47_986_124  # PHP — adjust per project
feb1_baseline = df[df['delivered_date'] == '2026-02-01']['pay_baseline'].sum()
deviation = abs(feb1_baseline - FEB1_ANCHOR) / FEB1_ANCHOR
assert deviation < 0.01, f"Anchor mismatch: {feb1_baseline:,.0f} vs expected {FEB1_ANCHOR:,} ({deviation:.1%} off)"
print(f"✅ Anchor check passed ({deviation:.3%} deviation)")
```

**Triplication diagnostic:** If `len(df) / after_dedup == 3.0` exactly, you have the API bug. If `== 7.0` or `== 21.0`, you have SQL fan-out (see `../trino-query-patterns/SKILL.md`).

---

## Error Reference

| Error | Cause | Fix |
|---|---|---|
| `JDBC access denied` | Using pyhive/SQLAlchemy | Switch to `datasuite_api_connect.py` |
| Missing env vars | `.presto_creds.env` not sourced | Tell user to fill and say "run it" |
| `401 Unauthorized` | Token wrong/expired | Regenerate from DataService Portal |
| `No catalog 'hudi'` | Intermittent SG cluster error | Retry; usually resolves on next attempt |
| `No such queue: ID_SeaMoney_*` | Wrong IDC | Always use `idc='SG'` |
| `Table does not exist (hive catalog)` | Wrong IDC for spx_mart | Use `idc='SG'`, not `USEast` |
| `varchar <= date` | DATE literal on VARCHAR grass_date | Use string `'2026-03-23'` for tracking_ri |
| `IN value must be same type` | Mixing DATE and string in IN list | Use one type consistently |
| `Column 'X' cannot be resolved` | Wrong column name | Check KB for correct column list |
| Sensitive column error | `latitude`/`longitude` selected | Use explicit column list, exclude those two |
| `READ on hive.information_schema.columns` | No info_schema access | Use column list from KB file |
| Exit code `137` | OOM kill | Use two-phase execution |
| Exit code `143` | Bash timeout | Increase timeout; query is slow |
| Missing package | Deps not installed | `pip install requests pandas openpyxl scipy matplotlib --break-system-packages` |

---

## 🏗️ Presto Resource Architecture

**Two queue types:**
- **Ad-hoc queue** (`regops-adhoc`) — all personal SQL / DataSuite Personal API queries. Shared across ID BI.
- **Scheduled queue** — for scheduled tasks and dashboards. Do not use for ad-hoc.

**Three resource scenarios:**
1. Sufficient guaranteed resource → query executes immediately
2. Guaranteed depleted → burst resources allocated; slower execution risk
3. Non-guaranteed depleted → query is QUEUED; must wait for idle resources

**Why your query runs slowly:**
- Hit max guaranteed vCores for the queue
- 200 concurrent jobs limit reached
- Full table scan (no partition filter)
- Joining large table on right side (should be left)

**Best practice:** Use tight 1-day date ranges for exploration, LIMIT for schema inspection, full scans only for production queries.
