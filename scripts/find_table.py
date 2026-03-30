#!/usr/bin/env python3
"""
find_table.py — Search the SPX mart table catalog (CSV-backed)
==============================================================
Searches `main-kb/query-cache/data_map_spx_mart_tables.csv` for tables
matching a keyword. Returns name, column count, sensitivity, 7d query count,
and description.

This script is PERMANENT and NEVER EDITED. It is the standard mechanism for
table discovery — replacing the deprecated table_catalog.md list.

Usage:
    python scripts/find_table.py <keyword>
    python scripts/find_table.py fleet_order
    python scripts/find_table.py assignment_task
    python scripts/find_table.py dim_spx_station
    python scripts/find_table.py --top 20          # show top 20 most-queried tables

For detailed schema of a specific table, read the corresponding KB file in:
    main-kb/tables/

For tables not yet documented in KB, run the learning protocol (data_map query
+ live sample) and write a new KB file.
"""

import sys
import os
import argparse
import pandas as pd

# Resolve the catalog path relative to this script's location
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
CATALOG_PATH = os.path.join(REPO_ROOT, "main-kb", "query-cache", "data_map_spx_mart_tables.csv")

# KB file lookup — known detailed schema docs
KB_TABLE_DOCS = {
    "fleet_order_tracking_ri": "main-kb/tables/dwd_spx_fleet_order_tracking_ri.md",
    "fleet_order_ri":          "main-kb/tables/dwd_spx_fleet_order_ri.md",
    "wf_driver":               "main-kb/tables/dwd_wf_driver.md",
    "assignment_task":         "main-kb/tables/dwd_ops_references.md",
    "dim_spx_station":         "main-kb/tables/dim_core.md",
    "dim_spx_service_point":   "main-kb/tables/dim_core.md",
    "dim_spx_tracking_status": "main-kb/tables/dim_core.md",
    "dim_spx_agency":          "main-kb/tables/dim_core.md",
    "dim_spx_sort_code":       "main-kb/tables/dim_ops.md",
    "dim_spx_vehicle":         "main-kb/tables/dim_ops.md",
    "dim_spx_state":           "main-kb/tables/dim_geo.md",
    "dim_spx_city":            "main-kb/tables/dim_geo.md",
    "dim_spx_district":        "main-kb/tables/dim_geo.md",
    "dim_spx_onhold_reason":   "main-kb/tables/dim_restricted.md",
}


def load_catalog() -> pd.DataFrame:
    if not os.path.isfile(CATALOG_PATH):
        print(f"[ERROR] Catalog not found at: {CATALOG_PATH}", file=sys.stderr)
        print("Run the data_map query to refresh it:", file=sys.stderr)
        print("  SELECT table_name, column_count, sensitivity_level_v2, description,", file=sys.stderr)
        print("         last7_day_query_count, market_region, status", file=sys.stderr)
        print("  FROM data_map.data_map_hive_table_info_tab", file=sys.stderr)
        print("  WHERE schema = 'spx_mart' AND idc_region = 'SG' AND status = 'Active'", file=sys.stderr)
        print("  LIMIT 2000", file=sys.stderr)
        sys.exit(1)
    return pd.read_csv(CATALOG_PATH)


def search(df: pd.DataFrame, keyword: str) -> pd.DataFrame:
    mask = df["table_name"].str.contains(keyword, case=False, na=False)
    return df[mask].copy()


def display(result: pd.DataFrame, keyword: str):
    if result.empty:
        print(f"No tables found matching '{keyword}'.")
        print(f"Catalog has {len(pd.read_csv(CATALOG_PATH)):,} entries.")
        return

    # Sort by 7d query count descending
    sort_col = "last7_day_query_count" if "last7_day_query_count" in result.columns else result.columns[0]
    result = result.sort_values(sort_col, ascending=False)

    print(f"\n{'='*80}")
    print(f"  Tables matching '{keyword}'  ({len(result)} found)")
    print(f"{'='*80}")

    cols_to_show = [c for c in [
        "table_name", "column_count", "sensitivity_level_v2",
        "last7_day_query_count", "market_region", "description"
    ] if c in result.columns]

    for _, row in result.iterrows():
        name = row.get("table_name", "")
        cols = row.get("column_count", "?")
        sens = row.get("sensitivity_level_v2", "?")
        queries = row.get("last7_day_query_count", "?")
        market = row.get("market_region", "?")
        desc = str(row.get("description", ""))[:80]

        print(f"\n  📋 {name}")
        print(f"     Cols: {cols} | Sensitivity: {sens} | 7d queries: {queries} | Market: {market}")
        if desc and desc != "nan":
            print(f"     {desc}")

        # Suggest KB file if known
        for key, kb_file in KB_TABLE_DOCS.items():
            if key in name:
                print(f"     📖 KB doc: {kb_file}")
                break

    print(f"\n{'='*80}")
    print(f"  Tip: For full schema, read the KB file listed above.")
    print(f"  For undocumented tables, run the Learning Protocol (CLAUDE.md Step 1-5).")
    print(f"{'='*80}\n")


def main():
    parser = argparse.ArgumentParser(description="Search SPX mart table catalog")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("keyword", nargs="?", help="Keyword to search for in table names")
    group.add_argument("--top", type=int, metavar="N", help="Show top N most-queried tables")

    args = parser.parse_args()
    df = load_catalog()

    if args.top:
        sort_col = "last7_day_query_count" if "last7_day_query_count" in df.columns else df.columns[0]
        result = df.sort_values(sort_col, ascending=False).head(args.top)
        display(result, f"top {args.top} by 7d queries")
    else:
        result = search(df, args.keyword)
        display(result, args.keyword)


if __name__ == "__main__":
    main()
