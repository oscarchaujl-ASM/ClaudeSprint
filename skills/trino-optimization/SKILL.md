---
name: trino-optimization
description: "18 mandatory SQL optimization rules for SPX mart queries — partition pruning, join ordering, memory management, and anti-patterns. Use when a query is slow, times out, or hits OOM errors, or when you need to optimize a complex query before execution. Triggers on: slow query, query timeout, OOM error, optimize SQL, query performance, partition pruning, join optimization, memory error, query too slow."
---

# Trino/Presto — SQL Optimization Rules (18 Rules)

**Source:** `raw-kb/BI Presto Training Module.pptx` + `raw-kb/Presto SQL Optimization.md` (2026-03-24)
**See also:** [trino_api_usage.md](../trino-api-usage/SKILL.md) | [trino_query_patterns.md](../trino-query-patterns/SKILL.md)

These rules are **mandatory** for all queries on SPX mart tables. Violations cause slow queries, OOM errors, or queue congestion.

---

### Rule 1: SELECT explicit columns — never SELECT *

spx_mart tables are stored in columnar format (Parquet/ORC). Selecting only the columns you need skips reading all other columns from disk.

```sql
-- ❌ Slow, blocks on PII-sensitive columns
SELECT * FROM spx_mart.dwd_spx_fleet_order_tracking_ri_id WHERE ...

-- ✅ Fast, reads only what's needed
SELECT shipment_id, status, status_desc, content_station_name, ctime
FROM spx_mart.dwd_spx_fleet_order_tracking_ri_id WHERE ...
```

---

### Rule 2: Filter early and often — trim data ASAP

Apply `WHERE`, `GROUP BY`, `INNER JOIN`, `DISTINCT` as early as possible. The earlier you reduce rows, the less data every subsequent stage processes.

```sql
-- ❌ Filters applied at the end — all rows pass through CTEs
WITH base AS (SELECT * FROM tracking_ri),
     enriched AS (SELECT * FROM base JOIN dim_station ...)
SELECT ... FROM enriched WHERE grass_date = '2026-03-23'

-- ✅ Filters at the source — only relevant rows flow through
WITH base AS (
  SELECT shipment_id, status, ctime
  FROM spx_mart.dwd_spx_fleet_order_tracking_ri_id
  WHERE grass_date = '2026-03-23'
    AND grass_region = 'ID'
    AND tz_type = 'local'
    AND status IN (1, 2, 4, 5)
)
SELECT ... FROM base JOIN ...
```

> ⚠️ **Avoid `IN` or `NOT IN` with large lists.** Use `INNER JOIN` or `ANTI JOIN` instead.

---

### Rule 3: WHERE clause ordering matters

Put the most restrictive/selective condition FIRST. Presto does not reorder WHERE expressions. `grass_date` (partition key) is almost always the most selective.

```sql
-- ✅ grass_date first (partition eliminates irrelevant files immediately)
WHERE grass_date = '2026-03-23'
  AND grass_region = 'ID'
  AND tz_type = 'local'
  AND status IN (1, 2, 4, 5)

-- ❌ status first — more data scanned before partition pruning
WHERE status IN (1, 2, 4, 5)
  AND grass_date = '2026-03-23'
```

---

### Rule 4: ALWAYS use partitions — never scan full tables

SPX mart tables are partitioned by `grass_date`, `grass_region`, `tz_type`. Always filter on all three. Limit the date window to only what is needed.

```sql
-- ❌ Full table scan — will timeout or run for hours
SELECT COUNT(*) FROM spx_mart.dwd_spx_fleet_order_tracking_ri_id

-- ✅ Partition-pruned — only scans one day for one market
SELECT COUNT(*)
FROM spx_mart.dwd_spx_fleet_order_tracking_ri_id
WHERE grass_date = '2026-03-23'
  AND grass_region = 'ID'
  AND tz_type = 'local'
```

**Never scan more than L7D without strong reason.** tracking_ri is ~300M rows/day for ID alone.

---

### Rule 5: Do NOT apply functions on JOIN or filter conditions

Functions on join/filter columns prevent partition pruning and force full column evaluation.

```sql
-- ❌ Function on join column — kills partition pruning
ON DATE(CAST(c1.create_datetime AS TIMESTAMP)) = c2.order_date

-- ✅ Pre-compute in a CTE, then join on the computed column
WITH c1 AS (
  SELECT *, DATE(CAST(create_datetime AS TIMESTAMP)) AS create_date
  FROM source_table
)
SELECT ... FROM c1 JOIN c2 ON c1.create_date = c2.order_date
```

**Critical:** Never CAST `grass_date` in the WHERE clause — pass the correct literal type for that table.

---

### Rule 6: Replace multiple LIKE clauses with REGEXP_LIKE

```sql
-- ❌ Multiple LIKEs — each row scanned multiple times
WHERE description LIKE '%ER298620960MY%'
   OR description LIKE '%ER285342794MY%'
   OR description LIKE '%ER300287576MY%'

-- ✅ Single REGEXP_LIKE — much faster
WHERE REGEXP_LIKE(description, 'ER298620960MY|ER285342794MY|ER300287576MY')

-- ✅ Also use REGEXP_EXTRACT for value extraction
SELECT REGEXP_EXTRACT(lower(item_name), '(asus|lenovo|hp|acer|dell)') AS brand
```

---

### Rule 7: Delay resource-intensive operations

Push complex functions (REGEXP, LOWER, TRIM, CAST, SUM) as far downstream as possible — after WHERE and GROUP BY have already reduced volume.

```sql
-- ❌ Computing LOWER on all rows before filtering
SELECT * FROM tracking_ri WHERE LOWER(status_desc) = 'delivering'

-- ✅ Filter first on numeric/partitioned columns, then transform
SELECT LOWER(status_desc) AS status_label
FROM tracking_ri
WHERE status = 2
  AND grass_date = '2026-03-23' AND grass_region = 'ID' AND tz_type = 'local'
```

---

### Rule 8: Avoid ORDER BY — or delay to outermost query

Presto sorts using a **single worker node**. Large ORDER BY causes memory errors.

- Never ORDER BY in a CTE or subquery — sort only in the outermost SELECT
- Avoid ORDER BY if result feeds a downstream JOIN or aggregation
- For Lumos dashboards, remove ORDER BY entirely — use Lumos sort settings
- ORDER BY is fine on small result sets (~10K rows or less)

```sql
-- ❌ ORDER BY in a CTE — wasted memory
WITH base AS (SELECT ... FROM tracking_ri ORDER BY ctime)
SELECT ... FROM base

-- ✅ ORDER BY only at the end, on final small result
SELECT hub, cnt FROM hub_counts ORDER BY cnt DESC LIMIT 20
```

---

### Rule 9: LIMIT does NOT reduce query cost

`LIMIT` only limits rows returned to the client. Presto still scans and processes the full filtered dataset first.

```sql
-- ❌ Thinking LIMIT makes the query faster
SELECT status, COUNT(*) FROM tracking_ri
WHERE grass_date = '2026-03-23' AND grass_region = 'ID' AND tz_type = 'local'
GROUP BY status LIMIT 5   -- Still scans all rows before grouping

-- ✅ Add more WHERE filters to actually reduce data scanned
```

---

### Rule 10: JOIN on INT columns, not strings

INT comparisons are 1.2–1.4x faster than VARCHAR. When joining on IDs, ensure both sides are numeric.

```sql
-- ✅ Join on integer IDs when possible
ON ot.station_id = stn.id   -- both INT

-- ❌ Joining on string-cast columns
ON CAST(ot.station_id AS VARCHAR) = CAST(stn.id AS VARCHAR)
```

---

### Rule 11: Join largest table first (base table on left)

Presto uses **broadcast join** by default — sends the RIGHT table to all worker nodes. Large right table = OOM.

```sql
-- ❌ Small table on left — tracking_ri (300M rows) broadcast to all nodes
SELECT ... FROM dim_station stn JOIN tracking_ri ot ON ...

-- ✅ Largest table on left — tracking_ri distributed, dim_station broadcast
SELECT ... FROM tracking_ri ot JOIN dim_station stn ON ...

-- If still OOM, use distributed join:
-- set session distributed_join = 'true'
```

---

### Rule 12: Use Window Functions instead of self-joins

Self-joins are memory-intensive. Window functions achieve the same result more efficiently.

```sql
-- ❌ Self-join to get first delivery and first on-hold times per order
WITH delivering AS (SELECT order_id, MIN(ctime) FROM tracking_ri WHERE status=2 GROUP BY 1),
     onhold    AS (SELECT order_id, MIN(ctime) FROM tracking_ri WHERE status=5 GROUP BY 1)
SELECT d.order_id, d.min_ctime, o.min_ctime
FROM delivering d LEFT JOIN onhold o USING(order_id)

-- ✅ Window function — single table scan
WITH ranked AS (
  SELECT order_id, status, ctime,
    ROW_NUMBER() OVER (PARTITION BY order_id, status ORDER BY ctime) AS rn
  FROM tracking_ri
  WHERE status IN (2, 5)
    AND grass_date = '2026-03-23' AND grass_region = 'ID' AND tz_type = 'local'
)
SELECT order_id,
  MAX(CASE WHEN status=2 AND rn=1 THEN ctime END) AS first_delivering_time,
  MAX(CASE WHEN status=5 AND rn=1 THEN ctime END) AS first_onhold_time
FROM ranked GROUP BY 1

-- ✅ Even better — ELEMENT_AT + FILTER pattern
ELEMENT_AT(FILTER(ARRAY_AGG(ctime), x -> x IS NOT NULL), 1) AS first_ctime
```

---

### Rule 13: Avoid joining the same table multiple times

Use `CASE WHEN` inside aggregations to compute multiple metrics in one pass.

```sql
-- ❌ Three CTEs each scanning tracking_ri separately
WITH lm_inbound AS (SELECT ... WHERE status=1),
     delivering  AS (SELECT ... WHERE status=2),
     delivered   AS (SELECT ... WHERE status=4)
SELECT ... FROM lm_inbound JOIN delivering ... JOIN delivered ...

-- ✅ Single scan with conditional aggregation
SELECT
  grass_date,
  COUNT(CASE WHEN status=1 THEN 1 END) AS inbound_cnt,
  COUNT(CASE WHEN status=2 THEN 1 END) AS delivering_cnt,
  COUNT(CASE WHEN status=4 THEN 1 END) AS delivered_cnt
FROM spx_mart.dwd_spx_fleet_order_tracking_ri_id
WHERE grass_date = '2026-03-23' AND grass_region = 'ID' AND tz_type = 'local'
GROUP BY grass_date
```

---

### Rule 14: Use UNION ALL instead of UNION

`UNION` deduplicates by sorting the full combined dataset — very memory-intensive.

```sql
-- ❌ UNION — triggers expensive sort + dedup
SELECT shipment_id FROM tracking_ri WHERE status=4
UNION
SELECT shipment_id FROM tracking_ri WHERE status=5

-- ✅ UNION ALL — no dedup, always faster
SELECT shipment_id FROM tracking_ri WHERE status=4
UNION ALL
SELECT shipment_id FROM tracking_ri WHERE status=5
```

---

### Rule 15: Use WITH (CTEs) to simplify and structure queries

Complex nested subqueries are hard to read and debug.

```sql
-- ❌ Deeply nested
SELECT a, b FROM (SELECT a, MAX(b) AS b FROM tbl GROUP BY a) t

-- ✅ Clean CTE pattern
WITH agg AS (SELECT a, MAX(b) AS b FROM tbl GROUP BY a)
SELECT a, b FROM agg
```

---

### Rule 16: Use APPROX_DISTINCT for large cardinality estimates

`COUNT(DISTINCT x)` holds all unique values in memory. For large datasets, use `APPROX_DISTINCT()` (~2% error rate).

```sql
-- ❌ Exact but memory-intensive
SELECT COUNT(DISTINCT shipment_id) FROM tracking_ri WHERE grass_date = '2026-03-23' ...

-- ✅ Approximate but fast (1-2% error, acceptable for monitoring)
SELECT APPROX_DISTINCT(shipment_id) FROM tracking_ri WHERE grass_date = '2026-03-23' ...
```

---

### Rule 17: Convert large IN lists to a JOIN via UNNEST/SPLIT

Long IN-clause lists are slow in Presto.

```sql
-- ❌ Long IN list — slow for 1000+ values
WHERE shipment_id IN ('SPX001', 'SPX002', ..., 'SPX999')

-- ✅ Convert to inline table via split+unnest
JOIN (
  SELECT t.id
  FROM (SELECT SPLIT('SPX001,SPX002,...,SPX999', ',') AS bar)
  CROSS JOIN UNNEST(bar) AS t(id)
) AS id_list ON tracking_ri.shipment_id = id_list.id
```

---

### Rule 18: Use SHOW STATS before heavy aggregations

Before running expensive COUNT/SUM queries to understand a table, use `SHOW STATS` for free column statistics.

```sql
-- Get table statistics without scanning data
SHOW STATS FOR spx_mart.dwd_spx_fleet_order_tracking_ri_id;

-- Get statistics for a filtered subset
SHOW STATS FOR (
  SELECT * FROM spx_mart.dwd_spx_fleet_order_tracking_ri_id
  WHERE grass_date = '2026-03-23' AND grass_region = 'ID'
);
```
