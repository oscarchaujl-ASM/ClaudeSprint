#!/usr/bin/env python3
"""
run_query.py — Universal SQL query runner for DataSuite Personal API
=====================================================================
This script is PERMANENT and NEVER EDITED. Write all SQL in dedicated .sql files
and call this runner from the command line.

Usage:
    python run_query.py --query path/to/query.sql --output path/to/output.csv
    python run_query.py --query query.sql --output out.csv --params date=2026-03-25 region=ID
    python run_query.py --query query.sql --output out.csv --queue regops-adhoc --idc SG --priority 3
    python run_query.py --query query.sql --output out.csv --fmt excel

    # StarRocks / Trino mode (runs on StarRocks, falls back to Trino automatically):
    python run_query.py --query query.sql --output out.csv --sr-queue regopssr-adhoc

Parameter substitution in .sql files:
    Use {param_name} placeholders in your SQL files. Pass values via --params.
    Example SQL:  WHERE grass_date = '{date}' AND grass_region = '{region}'
    Example call: --params date=2026-03-25 region=ID

Credentials:
    Always load before running:
        set -a && source .presto_creds.env && set +a && python scripts/run_query.py ...

Output formats:
    --fmt csv    (default) — saves as CSV
    --fmt excel  — saves as .xlsx

Exit codes:
    0 = success
    1 = error (credential missing, query failed, file not found, etc.)
"""

import argparse
import os
import sys

# ── Allow import from parent scripts/ dir regardless of call location ──────────
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

from datasuite_api_connect import run_query, save_results


def load_sql(sql_path: str, params: dict) -> str:
    """Read SQL file and substitute {param} placeholders."""
    if not os.path.isfile(sql_path):
        raise FileNotFoundError(f"SQL file not found: {sql_path}")
    with open(sql_path, "r", encoding="utf-8") as f:
        sql = f.read()
    if params:
        try:
            sql = sql.format(**params)
        except KeyError as e:
            raise KeyError(
                f"SQL placeholder {e} not provided. "
                f"Add --params {str(e).strip(chr(39))}=<value>"
            )
    return sql


def parse_params(raw: list[str]) -> dict:
    """Parse ['key=val', 'key2=val2'] → {'key': 'val', 'key2': 'val2'}."""
    result = {}
    for item in raw or []:
        if "=" not in item:
            raise ValueError(f"Invalid --params entry: '{item}'. Expected format: key=value")
        k, v = item.split("=", 1)
        result[k.strip()] = v.strip()
    return result


def main():
    parser = argparse.ArgumentParser(
        description="Run a Trino/Presto SQL file via DataSuite Personal API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--query", required=True,
        help="Path to the .sql file to execute"
    )
    parser.add_argument(
        "--output", required=True,
        help="Path to write results (e.g. data/result.csv or outputs/result.xlsx)"
    )
    parser.add_argument(
        "--params", nargs="*", default=[],
        metavar="KEY=VALUE",
        help="Substitution params for {placeholders} in the SQL file"
    )
    parser.add_argument(
        "--queue", default="regops-adhoc",
        help="Presto queue name (default: regops-adhoc)"
    )
    parser.add_argument(
        "--idc", default="SG",
        help="IDC region (default: SG)"
    )
    parser.add_argument(
        "--priority", default="3",
        help="Query priority 3-5 (default: 3)"
    )
    parser.add_argument(
        "--sr-queue", default="", dest="sr_queue",
        help=(
            "StarRocks queue name to enable StarRocks/Trino mode "
            "(default: '' = Presto-only). "
            "When set, the query runs on StarRocks first and automatically "
            "falls back to Trino if it fails or uses unsupported functions. "
            "Standard queue: regopssr-adhoc"
        )
    )
    parser.add_argument(
        "--fmt", default="csv", choices=["csv", "excel"],
        help="Output format: csv (default) or excel"
    )

    args = parser.parse_args()

    # ── Parse substitution params ─────────────────────────────────────────────
    try:
        params = parse_params(args.params)
    except ValueError as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)

    # ── Load SQL ──────────────────────────────────────────────────────────────
    try:
        sql = load_sql(args.query, params)
    except (FileNotFoundError, KeyError) as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)

    print(f"SQL file    : {args.query}")
    if params:
        print(f"Params      : {params}")
    print(f"Output      : {args.output}")
    queue_info = f"{args.queue} / {args.idc}"
    if args.sr_queue:
        queue_info += f"  [StarRocks/Trino mode: sr-queue={args.sr_queue}]"
    print(f"Queue/IDC   : {queue_info}")
    print("-" * 60)
    print("SQL preview (first 5 lines):")
    for line in sql.strip().splitlines()[:5]:
        print(f"  {line}")
    print("-" * 60)

    # ── Run query ─────────────────────────────────────────────────────────────
    try:
        df = run_query(sql, queue=args.queue, idc=args.idc, priority=args.priority, sr_queue=args.sr_queue)
    except EnvironmentError as e:
        print(f"[ERROR] Credential error:\n{e}", file=sys.stderr)
        sys.exit(1)
    except RuntimeError as e:
        print(f"[ERROR] Query failed:\n{e}", file=sys.stderr)
        sys.exit(1)
    except TimeoutError as e:
        print(f"[ERROR] Query timed out:\n{e}", file=sys.stderr)
        sys.exit(1)

    # ── Save results ──────────────────────────────────────────────────────────
    try:
        save_results(df, args.output, fmt=args.fmt)
    except Exception as e:
        print(f"[ERROR] Failed to save results: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"\n✅ Done — {len(df):,} rows saved to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
