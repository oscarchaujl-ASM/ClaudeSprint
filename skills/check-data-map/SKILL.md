---
name: check-data-map
description: "Discover and look up SPX mart table metadata via the data_map catalog. Use this skill whenever you need to find if a table exists, check column count, sensitivity level, or business description of a table, search for tables by keyword, or refresh the local CSV catalog. Triggers on: find table, table exists, what table has, column count, sensitivity level, data_map, table search, unknown table, unfamiliar table."
---

# Skill: Check Data Map — Table Discovery and Metadata Lookup

**Invoked by:** `../study-raw-kb/SKILL.md`, `../analytics-project/SKILL.md`, or directly.
**Sub-skills used:** `../pull-data/SKILL.md` (to run the SQL)

---

## When to Use

- Need to know if a table exists in `spx_mart`
- Need column count, sensitivity level, or business description
- Unsure of exact table name (partial keyword search)
- Refreshing the local CSV catalog

---

## CLI Tool (fastest — no SQL needed)

The master table list is cached at `main-kb/query-cache/data_map_spx_mart_tables.csv`.
Use `find_table.py` to search it without running a query:

```bash
# Find tables by keyword
python scripts/find_table.py fleet_order
python scripts/find_table.py assignment_task
python scripts/find_table.py dim_spx_station

# Show top 20 most-queried tables
python scripts/find_table.py --top 20
```

**Always check the CSV first.** Only run live data_map queries when the CSV is stale or the table is not found.

---

## Live data_map SQL

```sql
-- Generic table search by keyword
SELECT table_name, column_count, data_warehouse_layer, sensitivity_level_v2,
       description, last7_day_query_count, market_region, status
FROM data_map.data_map_hive_table_info_tab
WHERE schema = 'spx_mart'
  AND idc_region = 'SG'
  AND status = 'Active'
  AND table_name LIKE '%{keyword}%'
LIMIT 100

-- Refresh the full spx_mart catalog
SELECT table_name, column_count, data_warehouse_layer, sensitivity_level_v2,
       description, last7_day_query_count, market_region, status
FROM data_map.data_map_hive_table_info_tab
WHERE schema = 'spx_mart' AND idc_region = 'SG' AND status = 'Active'
LIMIT 2000
```

**Rules:**
- Always filter `schema`, `idc_region`, `status` — the full table has 440K+ rows (will timeout without filters)
- LIMIT 500 max per targeted query; LIMIT 2000 for full catalog refresh
- Save full-catalog results to `main-kb/query-cache/data_map_spx_mart_tables.csv`

---

## What data_map Tells You

| Field | Use |
|---|---|
| `column_count` | **Authoritative** — supersedes any documentation |
| `sensitivity_level_v2` | `S2` = PII-heavy; `None` = safe to SELECT * |
| `description` | Business purpose of the table |
| `last7_day_query_count` | How important/actively used the table is |
| `market_region` | Which markets have data for this table |
| `status` | `Active` = queryable; others = deprecated |

**Column count is authoritative.** If `column_count` from data_map differs from KB documentation, trust data_map.

---

## After Getting data_map Results

1. Save raw results to `main-kb/query-cache/data_map_{topic}.csv`
2. Note sensitivity level before sampling: `S2` = never SELECT *
3. Proceed to live sampling (Step 2 in `../study-raw-kb/SKILL.md`)
