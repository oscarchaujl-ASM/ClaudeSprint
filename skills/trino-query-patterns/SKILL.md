---
name: trino-query-patterns
description: "Trino/Presto SQL query writing rules, patterns, and critical optimization rules for SPX mart tables. Use when writing SQL queries, troubleshooting query errors, or needing Trino-specific syntax (DATE_TRUNC, FROM_UNIXTIME, CAST, JSON extraction, H3 geospatial indexing). Contains the 9 core query rules plus embedded critical optimizations. Triggers on: write SQL, query pattern, Trino syntax, SQL error, DATE_TRUNC, FROM_UNIXTIME, grass_date type, JSON extract, query writing rules, H3, hex, hexagon, geospatial, h3_latlng_to_cell, grid_disk, spatial aggregation."
---

# Trino/Presto — Query Writing Rules, Patterns, and Function Reference

**Source:** `raw-kb/SKILL.md` + live data exploration 2026-03-24
**See also:** [trino_api_usage.md](../trino-api-usage/SKILL.md) | [trino_optimization.md](../trino-optimization/SKILL.md)

---

## ⚡ Critical Optimization Rules (Embedded — full 18 rules in ../trino-optimization/SKILL.md)

These 6 rules cause the most query failures and timeouts. Violating them results in OOM errors, timeouts, or incorrect results.

**O1 — SELECT explicit columns always**
Never `SELECT *` on mart tables. Columnar storage means unused columns are still read from disk. S2 tables also block PII columns, causing permission errors.

**O2 — Partition filters are MANDATORY and must come FIRST in WHERE**
Always include `grass_date`, `grass_region`, `tz_type = 'local'`. Put them first — Presto does not reorder WHERE clauses. Partition filters eliminate entire file scans; non-partition filters do not.
```sql
-- ✅ Correct order
WHERE grass_date = '2026-03-24' AND grass_region = 'ID' AND tz_type = 'local' AND status = 4
-- ❌ Wrong — status first delays partition pruning
WHERE status = 4 AND grass_date = '2026-03-24' ...
```

**O3 — Not all tables partition on grass_date. Check before writing WHERE**

| Pattern | Partition column | Notes |
|---|---|---|
| `dwd_*_ri_*` (most) | `grass_date` (VARCHAR) | `'YYYY-MM-DD'` literal |
| `dwd_*_df_*`, `tracking_di` | `grass_date` (DATE) | `DATE 'YYYY-MM-DD'` literal |
| `dwd_spx_fleet_order_ri_*` | ❌ NO grass_date | Filter via `delivered_timestamp` unix range |
| `dwd_spx_wf_driver_ri_*` | ❌ NO grass_date | No date filter; omit entirely |
| Tables with `grass_hour`, `grass_week`, `grass_month` | Use THAT column | Compulsory partition filter, replaces grass_date |

**O4 — Aggregate at SQL level for large tables (>50M rows/day)**
Never pull raw rows to Python for aggregation. Use `GROUP BY` + `DATE_TRUNC` in SQL. fleet_order_ri_ph has 85M rows/month — pulling raw will always timeout or OOM.
```sql
-- ✅ Returns ~43K rows for February (manageable)
SELECT DATE_TRUNC('month', FROM_UNIXTIME(delivered_timestamp)) AS month,
       dest_station_id, SUM(pay_baseline) AS pay_total, COUNT(*) AS cnt
FROM spx_mart.dwd_spx_fleet_order_ri_ph
WHERE delivered_timestamp BETWEEN {ts_start} AND {ts_end}
GROUP BY 1, 2
```

**O5 — Join largest table LEFT (broadcast join default)**
Presto sends the RIGHT table to ALL worker nodes. Large right table = OOM. Put tracking_ri (300M rows) on left, dim_station on right.

**O6 — Use CASE WHEN for multi-metric single-pass aggregation**
Never join tracking_ri to itself multiple times for different statuses. One scan with `COUNT(CASE WHEN status=4 THEN 1 END)` covers all metrics.

---

## Query Writing Rules

### 1. Always include all three partition filters

```sql
-- ✅ Correct
WHERE grass_date = '2026-03-23'
  AND grass_region = 'ID'
  AND tz_type = 'local'

-- ❌ Wrong — missing grass_region and tz_type
WHERE grass_date = '2026-03-23'
```

### 2. grass_date literal type matters

```sql
-- ✅ tracking_ri / fleet_order_ri (VARCHAR grass_date)
WHERE grass_date = '2026-03-23'

-- ✅ fleet_order_df / dim_spx_station (DATE grass_date)
WHERE grass_date = DATE '2026-03-23'

-- ❌ Wrong for tracking_ri (causes: varchar <= date error)
WHERE grass_date = DATE '2026-03-23'
```

### 3. Never SELECT * on large mart tables

Always use an explicit column list. The tracking_ri table has sensitive columns (`latitude`, `longitude`) that cause permission errors with `SELECT *`.

### 4. Always LIMIT exploratory queries

```sql
LIMIT 1000  -- always on exploratory / sample queries
```

### 5. Use station columns correctly

```sql
-- For hub-level grouping — content_station_name, NOT station_name
-- station_name is NULL for TC=2,4,5 (Delivering/Delivered/OnHold)
COALESCE(content_dest_station_name, content_station_name, station_name) AS hub_name
```

### 6. Extract content JSON fields

```sql
-- driver_id and assignment_task_id are NOT top-level columns in tracking_ri
-- They're inside the content JSON for TC=2,4,5
JSON_EXTRACT_SCALAR(content, '$.driver_id') AS driver_id,
JSON_EXTRACT_SCALAR(content, '$.assignment_task_id') AS at_id,
JSON_EXTRACT_SCALAR(content, '$.agency_name') AS agency_name,
JSON_EXTRACT_SCALAR(content, '$.order_flow') AS order_flow
```

### 7. Timestamp conversion

```sql
-- Convert Unix epoch seconds to datetime
FROM_UNIXTIME(ctime) AS event_dt

-- Timezone-aware conversion using TZ offset
FROM_UNIXTIME(ctime - 3600 * 7) AS event_time_id   -- ID is UTC+7
FROM_UNIXTIME(ctime - 3600 * 8) AS event_time_sg   -- SG is UTC+8
```

### 8. Exclude intercept/sweeper statuses for LM KPIs

```sql
AND status NOT IN (580, 570, 571, 572, 573, 574, 575, 629, 650, 646, 581)
-- 580 Parcel_Sweeper_Scan | 570-575 Intercept | 629 ASM_Rejected
```

### 9. Timestamps in dim_spx_station join

```sql
FROM spx_mart.dwd_spx_fleet_order_tracking_ri_id ot
INNER JOIN spx_mart.dim_spx_station_id stn
    ON stn.grass_date = CAST(ot.grass_date AS DATE)  -- string → date cast
    AND stn.status = 0
    AND stn.id = COALESCE(ot.content_dest_station_id, ot.content_station_id, ot.station_id)
    AND stn.station_type IN (3, 12, 17)
```

---

## Table Naming Cheatsheet

| What you want | Table pattern |
|---|---|
| Tracking events (LM analysis) | `spx_mart.dwd_spx_fleet_order_tracking_ri_{cid}` |
| Order current state (1 row/order) | `spx_mart.dwd_spx_fleet_order_ri_{cid}` |
| Order daily full snapshot | `spx_mart.dwd_spx_fleet_order_df_{cid}` |
| Station/hub metadata | `spx_mart.dim_spx_station_{cid}` |
| Status label lookup | `spx_mart.dim_spx_tracking_status_{cid}` |
| On-hold reasons | `spx_mart.dim_spx_on_hold_reason_mapping_{cid}` |
| Assignment tasks | `spx_mart.dwd_spx_lm_assignment_task_ri_{cid}` |
| Driver info | `spx_mart.dwd_spx_wf_driver_ri_{cid}` |
| SP/Locker SPSSO orders | `spx_mart.dwd_spx_spsso_order_full_info_di_{cid}` |
| 3PL waybill data | `sls_mart.shopee_ssc_static_data_{cid}_db__threepl_waybill_data_tab__reg_continuous_s0_live` |
| Ops-built pipeline tables (LM CFR, L4, HVI, SS, etc.) | `dev_regops_logistics.*` or `dev_regops_spx.*` or `regops_logistics.*` or `regops_spx.*` — see schema rules below |

CID lowercase: `id`, `sg`, `my`, `th`, `vn`, `ph`, `tw`, `br`

### Schema Family Rules

**`spx_mart`** — Official source of truth, maintained by SPX Data Engineers.
- Always use `spx_mart.*` as the primary data source for raw tracking, orders, dimensions.
- `dev_spx_mart` and `staging_spx_mart` exist but should be **ignored** — they are not the source of truth and may be inconsistent.
- All `spx_mart` tables use IDC = SG.

**`regops_logistics` / `regops_spx`** — Ops-built pipeline schemas, maintained by Ops Analysts.
- These schemas contain pre-aggregated pipeline tables (L4, CFR, HVI, Smart Sorting, etc.) built on top of `spx_mart` raw data.
- `dev_` and `staging_` prefixes follow the same naming convention, BUT **source of truth can live in any environment** — some pipelines are only deployed in Dev; some in Prod. Always verify via Data Map.
- Default assumption for unqualified tables: **`regops_logistics`** (prod). But always confirm with Data Map before querying.
- Environment mapping: `regops_*` = Prod, `dev_regops_*` = Dev, `staging_regops_*` = Staging.

---

## Cross-Market Schema Differences — CRITICAL

### `on_hold_reason_code` column type varies by market

| Market | Column type | Safe filter |
|---|---|---|
| **ID** | **INT** | `on_hold_reason_code != 0` |
| MY, SG, TH, VN, PH | **VARCHAR** | `CAST(on_hold_reason_code AS VARCHAR) NOT IN ('0', '')` |

**Always use the cross-market safe pattern:**
```sql
AND CAST(on_hold_reason_code AS VARCHAR) NOT IN ('0', '')
```

### SG uses Hub_* statuses (not LMHub_*)

```sql
-- For inbound:
-- Standard markets: status = 1   (LMHub_Received)
-- SG:               status = 400 (Hub_Received)

-- For assigning:
-- Standard: status IN (49, 50)    (LMHub_Assigning/Assigned)
-- SG:       status IN (417, 418)  (Hub_Assigning/Assigned)

-- Delivering/Delivered/OnHold: TC=2,4,5 same across all markets
```

---

## Confirmed Live Schema Notes

### `dwd_spx_fleet_order_tracking_ri_id` (verified 2026-03-24)
- **37 columns** accessible (47 total − 2 blocked lat/lng − 8 other inaccessible)
- `grass_date` = VARCHAR
- `status` = INT (tracking code)
- `driver_id`, `assignment_task_id` = inside `content` JSON only (for TC=2/4/5)
- `on_hold_reason_code = 0` means no hold (not NULL)
- `extern_visiable` has a typo — this IS the actual column name
- Scale: ~300M rows/day for ID | 187 distinct statuses

### `dwd_spx_fleet_order_df_id` (verified 2026-03-24)
- `grass_date` = DATE type (use DATE literals)
- Scale: ~9.5B rows for ID on a single grass_date (full accumulated history)

### `dwd_spx_fleet_order_ri_id`
- `grass_date` = VARCHAR (same as tracking_ri)
- 199 columns
- `driver_id`, `assignment_task_id` ARE top-level columns (unlike tracking_ri)

---

## Multi-Day Query Pitfalls — Learned from PH SKU Split Backtest (2026-03-25)

### UNION ALL fan-out in multi-day queries

**Symptom:** Query returns correct row counts for a single-day run, but for a multi-day range produces N× the expected rows (where N is often 7 or 21).

**Root cause:** A CTE using `UNION ALL` to scan two partitions of the same underlying table (e.g., `mp_order` with `grass_date = CURRENT_DATE - 1 UNION ALL grass_date = DATE '9999-01-01'`) can fan out when the WHERE clause spans multiple days. Each matching order may join to rows from both UNION ALL branches for each date in the range.

**Detection test — always do this before running a multi-day query for the first time:**
```python
# Run for exactly 2 days first
df_1day = run_query(sql.replace('{DATE_START}','2026-02-01').replace('{DATE_END}','2026-02-02'))
df_2day = run_query(sql.replace('{DATE_START}','2026-02-01').replace('{DATE_END}','2026-02-03'))
ratio = len(df_2day) / len(df_1day)
assert 1.5 < ratio < 2.5, f"Fan-out suspected: 2-day rows ({len(df_2day)}) / 1-day rows ({len(df_1day)}) = {ratio:.1f}x"
```

**Fix:** Run the query one day at a time and append incrementally. Save after each day so a crash doesn't lose prior work.

```python
from datetime import date, timedelta
frames = []
for d in [date(2026,2,d) for d in range(1,29)]:
    ds, de = d.isoformat(), (d + timedelta(days=1)).isoformat()
    df_day = run_query(load_sql(ds, de))
    df_day = df_day.drop_duplicates(subset=DEDUP_KEY)
    frames.append(df_day)
    pd.concat(frames).to_csv(output_csv, index=False)  # incremental save
```

### `mp_order` partition behaviour (PH confirmed, 2026-03-25)

`mp_order.dwd_order_item_all_ent_df__reg_s0_live` has two active partitions to query:
- `grass_date = CURRENT_DATE - INTERVAL '1' DAY` — contains only very recent orders (current day's batch)
- `grass_date = DATE '9999-01-01'` — contains the bulk of historical orders (all Feb 2026 orders were here, not in the daily partition)

Always scan **both** partitions with UNION ALL. Do not assume the daily partition is sufficient for historical analysis.

### Batch truncation — always validate the last day

When collecting multi-day data, always compare the last day's aggregate to the previous day of the same weekday type. A sudden 60–70% drop on the final day means the API hit its row limit mid-result — that day is **incomplete**.

```python
daily_parcels = df.groupby('delivered_date')['total_cnt'].sum()
for i in range(1, len(daily_parcels)):
    ratio = daily_parcels.iloc[i] / daily_parcels.iloc[i-1]
    if ratio < 0.4:  # >60% drop vs previous day
        print(f"⚠️ Possible truncation on {daily_parcels.index[i]}: {daily_parcels.iloc[i]:,} vs {daily_parcels.iloc[i-1]:,}")
```

### Always aggregate at SQL level for large tables

For tables with >50M rows per day (e.g., `fleet_order_ri`, `mp_order`), **never return row-level data to Python**. Always use `GROUP BY` + `SUM`/`COUNT` at the SQL level.

```sql
-- ❌ Returns 85M rows for February → OOM guaranteed
SELECT shipment_id, chargeable_weight, delivery_driver_id, ...
FROM spx_mart.dwd_spx_fleet_order_ri_ph
WHERE delivered_timestamp BETWEEN {ts_start} AND {ts_end}

-- ✅ Returns ~43K rows for February — manageable
SELECT DATE(FROM_UNIXTIME(delivered_timestamp, 'Asia/Manila')) AS delivered_date,
       dest_station_id, fleet_cat,
       SUM(pay_baseline) AS pay_baseline,
       COUNT(DISTINCT shipment_id) AS total_cnt
FROM spx_mart.dwd_spx_fleet_order_ri_ph
WHERE delivered_timestamp BETWEEN {ts_start} AND {ts_end}
GROUP BY 1, 2, 3
```

---

## H3 Geospatial Indexing — Quick Reference

> Full reference: [34_H3_GEOSPATIAL.md](trino-docs/34_H3_GEOSPATIAL.md) — 48 functions via [h3-presto plugin](https://github.com/foursquare/h3-presto)

H3 partitions the Earth into hexagonal cells at 16 resolutions (0–15). All H3 cell values are **BIGINT**. Key resolutions for LM: res 7 (district, ~5 km²), res 8 (neighbourhood, ~0.74 km²), res 9 (street, ~0.1 km²).

```sql
-- Index a coordinate into a hex cell
h3_latlng_to_cell(lat, lng, 9)                     -- → BIGINT cell

-- Convert cell ↔ string for display
h3_h3_to_string(cell)                               -- → VARCHAR '89754e64993ffff'
h3_string_to_h3('89754e64993ffff')                  -- → BIGINT cell

-- Roll up to coarser resolution (res 9 → res 7)
h3_cell_to_parent(cell, 7)                          -- → BIGINT parent cell

-- Find neighbors within k hops
h3_grid_disk(cell, 2)                               -- → ARRAY(BIGINT), 19 cells for k=2

-- Grid distance (hop count) between two cells
h3_grid_distance(cell_a, cell_b)                    -- → BIGINT hops

-- Great-circle distance between two lat/lng points
h3_great_circle_distance(lat1, lng1, lat2, lng2, 'km')  -- → DOUBLE km

-- Fill a polygon with hex cells
h3_polygon_to_cells(geometry, 9)                    -- → ARRAY(BIGINT)

-- Check adjacency
h3_are_neighbor_cells(cell_a, cell_b)               -- → BOOLEAN
```

**Performance rules:**
- `h3_latlng_to_cell` is CPU-only — safe on 100M+ row tables
- Always UNNEST arrays from `h3_grid_disk` / `h3_cell_to_children` — beware row fan-out
- Use BIGINT cells in JOINs and GROUP BYs — convert to string only for export
- H3 functions do NOT replace partition filters — always include grass_date/grass_region/tz_type

---

## Common Pitfalls

1. **Don't filter on `grass_date` only** — always include `grass_region` and `tz_type = 'local'`
2. **`status` in tracking table ≠ `order_status`** — `status` is a tracking code integer
3. **Multiple rows per parcel in tracking_ri** — use `MAX(ctime)` or `ROW_NUMBER()` for latest state
4. **`content` is a JSON string** — use `JSON_EXTRACT_SCALAR(content, '$.field')` to extract
5. **`extern_visiable` has a typo** — write exactly as `extern_visiable` in SQL (in tracking_ri)
6. **Different grass_date types** — tracking_ri=VARCHAR, fleet_order_df=DATE. Never mix.
7. **IDC is always SG** — do not pass `idc='ID'` or `idc='USEast'` for spx_mart tables
8. **Never SELECT * on tracking_ri** — will fail due to latitude/longitude PII columns

---

## Trino Function Reference Index

Complete Trino v479 function reference: `../trino-docs/`
Index: [trino-docs/00_INDEX.md](../trino-docs/00_INDEX.md) — 32 categories.

| Task | File | Key functions |
|---|---|---|
| Boolean logic, NULL truth tables | `01_LOGICAL.md` | AND, OR, NOT (three-valued logic) |
| Comparisons, BETWEEN, LIKE, IN | `02_COMPARISON.md` | =, <>, BETWEEN, IS NULL, IS DISTINCT FROM |
| IF/CASE/COALESCE/NULLIF | `03_CONDITIONAL.md` | CASE WHEN, COALESCE, NULLIF, IF() |
| Data types, CAST | `05_DATA_TYPES.md` | CAST, ::, typeof(), VARCHAR/DATE/TIMESTAMP |
| Math, rounding | `06_MATH.md` | round(), floor(), ceil(), pow(), abs(), mod() |
| Strings: split, replace, regex | `09_STRING.md` | concat, split, split_part, substring, regexp_like |
| Dates: add, diff, trunc, format | `11_DATETIME.md` | date_add, date_diff, date_trunc, from_unixtime |
| Arrays: sort, filter, transform | `12_ARRAY.md` | cardinality, element_at, filter, transform, UNNEST |
| JSON: extract, parse | `14_JSON.md` | JSON_EXTRACT_SCALAR, json_extract, json_parse |
| Aggregates: COUNT, SUM, approx | `15_AGGREGATE.md` | count, sum, avg, approx_distinct, array_agg |
| H3 hex indexing, spatial agg | `34_H3_GEOSPATIAL.md` | h3_latlng_to_cell, h3_grid_disk, h3_cell_to_parent, h3_great_circle_distance |

### Critical patterns for SPX queries:

```sql
-- JSON extraction from content column
JSON_EXTRACT_SCALAR(content, '$.driver_id') AS driver_id
JSON_EXTRACT_SCALAR(content, '$.assignment_task_id') AS at_id

-- Convert Unix epoch to readable datetime
FROM_UNIXTIME(ctime)             -- ctime in seconds (tracking_ri)
FROM_UNIXTIME(ctime / 1000)     -- ctime in milliseconds

-- Date truncation for weekly/monthly rollup
date_trunc('week', DATE '2026-03-23')   -- → 2026-03-23 (Monday)
date_trunc('month', DATE '2026-03-23')  -- → 2026-03-01

-- Date diff for SLA analysis
date_diff('hour', from_unixtime(lmhub_ctime), from_unixtime(delivered_ctime)) AS hours_to_deliver

-- ARRAY + FILTER + ELEMENT_AT for first-non-null extraction
ELEMENT_AT(FILTER(ARRAY_AGG(ctime ORDER BY ctime), x -> x IS NOT NULL), 1) AS first_event_ctime

-- Conditional aggregation (single-pass, avoids multi-scan)
COUNT(CASE WHEN status = 4 THEN 1 END) AS delivered_cnt,
COUNT(CASE WHEN status = 5 THEN 1 END) AS onhold_cnt,
COUNT(CASE WHEN status IN (4,5) THEN 1 END) AS total_attempted

-- Row-level deduplication / latest status per parcel
ROW_NUMBER() OVER (PARTITION BY shipment_id ORDER BY ctime DESC) AS rn
-- then WHERE rn = 1

-- Safe division avoiding divide-by-zero
CAST(delivered AS DOUBLE) / NULLIF(total, 0) AS dsr

-- String matching across multiple patterns
REGEXP_LIKE(station_name, 'HUB|LM|LMH') AS is_lm_station
```
