#!/usr/bin/env python3
"""
analyze_sql.py — Structural SQL analysis using sqlglot (Trino dialect).

Usage:
    python3 skills/scripts/analyze_sql.py path/to/query.sql
    python3 skills/scripts/analyze_sql.py path/to/query.sql --spark    # also emit Spark transpilation
    python3 skills/scripts/analyze_sql.py path/to/query.sql --pretty   # pretty-print JSON output
    cat query.sql | python3 skills/scripts/analyze_sql.py -            # read from stdin

Output: JSON written to stdout. Fields documented in skills/sqlglot-analysis/SKILL.md.
"""

import sys
import re
import json
import argparse
from pathlib import Path

try:
    import sqlglot
    from sqlglot import exp
    from sqlglot.errors import SqlglotError
except ImportError:
    print(json.dumps({"error": "sqlglot not installed — run: pip install sqlglot --break-system-packages"}))
    sys.exit(1)


# ---------------------------------------------------------------------------
# Parameter sanitization
# ---------------------------------------------------------------------------

def sanitize_params(sql: str) -> tuple[str, list[str]]:
    """
    Replace ${VAR} placeholders with parseable literals.
    Returns (sanitized_sql, list_of_param_names).

    Rules:
    - Table suffix: table_name_${cid}  →  table_name_id
    - Quoted string: '${date}'         →  'PARAM_date'
    - Bare value: = ${num}, IN (${x})  →  = 'PARAM_num', IN ('PARAM_x')
    """
    params_found = []

    def record(m):
        params_found.append(m.group(1))
        return m.group(0)  # just record, don't replace yet

    # Collect all param names first
    re.sub(r'\$\{(\w+)\}', record, sql)

    # Suffix on table names (e.g., _${cid})
    clean = re.sub(r'_\$\{(\w+)\}', '_id', sql)
    # Quoted string params: '${var}'
    clean = re.sub(r"'\$\{(\w+)\}'", r"'PARAM_\1'", clean)
    # Remaining bare params → quoted string
    clean = re.sub(r'\$\{(\w+)\}', r"'PARAM_\1'", clean)

    return clean, sorted(set(params_found))


# ---------------------------------------------------------------------------
# Core analysis
# ---------------------------------------------------------------------------

def analyze(sql_text: str, include_spark: bool = False) -> dict:
    """
    Return a structured analysis dict for a single SQL statement (or the
    dominant statement if the file has multiple).
    """
    result = {
        "query_type": None,
        "detected_params": [],
        "parse_errors": [],
        "warnings": [],
        # structural
        "source_tables": [],
        "cte_count": 0,
        "cte_names": [],
        "cte_details": {},
        "cte_dependencies": {},
        # pipeline
        "is_pipeline": False,
        "create_target": None,
        "insert_target": None,
        "storage_format": None,
        "partition_cols": [],
        # patterns
        "window_functions": [],
        "aggregate_functions": [],
        "joins": [],
        "has_subquery": False,
        "has_case_when": False,
        "case_when_branches": [],
        # numbers / magic
        "integer_literals": [],
        "string_literals": [],
        # transpilation
        "trino_only_functions": [],
        "spark_transpilation": None,
    }

    clean_sql, params = sanitize_params(sql_text)
    result["detected_params"] = params

    # Multi-statement: pick the most complex one (longest)
    try:
        statements = sqlglot.parse(clean_sql, dialect="trino",
                                   error_level=sqlglot.ErrorLevel.WARN)
    except Exception as e:
        result["parse_errors"].append(f"Fatal parse error: {e}")
        return result

    if not statements:
        result["parse_errors"].append("No statements found")
        return result

    # Pick dominant statement (longest SQL text) — usually the SELECT/CTAS
    ast = max(statements, key=lambda s: len(str(s)) if s else 0)

    if ast is None:
        result["parse_errors"].append("All statements parsed to None")
        return result

    # ---- Query type ----
    stripped = sql_text.strip().upper()
    if re.search(r'^\s*(CREATE\s+TABLE|CREATE\s+OR\s+REPLACE\s+TABLE)', stripped, re.M):
        result["query_type"] = "pipeline_ctas"
        result["is_pipeline"] = True
    elif re.search(r'^\s*INSERT\s+INTO', stripped, re.M):
        result["query_type"] = "pipeline_insert"
        result["is_pipeline"] = True
    elif len(statements) >= 2:
        result["query_type"] = "pipeline_multi"
        result["is_pipeline"] = True
    else:
        result["query_type"] = "adhoc_or_dashboard"

    # ---- Pipeline targets ----
    create = ast.find(exp.Create)
    if create:
        result["create_target"] = _table_ref(create.this)
        props = create.args.get("properties")
        if props:
            for p in props.expressions:
                p_str = str(p).upper()
                if "FORMAT" in p_str:
                    # Extract format value
                    m = re.search(r"FORMAT='?(\w+)'?", p_str)
                    if m:
                        result["storage_format"] = m.group(1)
                if "PARTITIONED_BY" in p_str:
                    # Extract partition columns
                    pcols = re.findall(r"'([^']+)'", str(p))
                    result["partition_cols"] = pcols

    insert = ast.find(exp.Insert)
    if insert:
        result["insert_target"] = _table_ref(insert.this)

    # ---- CTEs ----
    cte_names_set = set()
    for cte in ast.find_all(exp.CTE):
        alias = cte.alias
        cte_names_set.add(alias)
        inner = cte.this
        if hasattr(inner, "selects"):
            out_cols = [s.alias_or_name for s in inner.selects]
        else:
            out_cols = []
        result["cte_details"][alias] = out_cols

    result["cte_names"] = sorted(cte_names_set)
    result["cte_count"] = len(cte_names_set)

    # CTE dependency graph
    for cte in ast.find_all(exp.CTE):
        alias = cte.alias
        deps = {t.name for t in cte.find_all(exp.Table)}
        cte_refs = sorted(cte_names_set & deps - {alias})
        raw_deps = sorted(deps - cte_names_set)
        result["cte_dependencies"][alias] = {
            "cte_deps": cte_refs,
            "table_deps": raw_deps,
        }

    # ---- Source tables ----
    all_tables_full = set()
    for t in ast.find_all(exp.Table):
        full = (t.db + "." if t.db else "") + t.name
        all_tables_full.add(full)
    # Remove bare CTE names (no schema prefix) and the CREATE target itself
    create_target_name = result.get("create_target") or ""
    # Normalize: strip schema from create_target for comparison
    _create_bare = create_target_name.split(".")[-1] if create_target_name else ""
    source = sorted(
        ref for ref in all_tables_full
        if ref not in cte_names_set
        and not ref.endswith(".")  # malformed
        and ref != create_target_name   # exclude CTAS target (full match)
        and ref != _create_bare         # exclude CTAS target (bare name match)
    )
    result["source_tables"] = source

    # ---- Window functions ----
    for w in ast.find_all(exp.Window):
        fn_name = type(w.this).__name__
        pb = [str(p) for p in (w.args.get("partition_by") or [])]
        ob = str(w.args.get("order") or "")
        result["window_functions"].append({
            "function": fn_name,
            "partition_by": pb,
            "order_by": ob,
        })

    # ---- Aggregate functions ----
    result["aggregate_functions"] = sorted({
        type(a).__name__ for a in ast.find_all(exp.AggFunc)
    })

    # ---- Joins ----
    for j in ast.find_all(exp.Join):
        side = str(j.args.get("side") or "").strip()    # LEFT, RIGHT
        kind = str(j.args.get("kind") or "").strip()    # INNER, OUTER, CROSS
        if side:
            join_type = f"{side} {kind}".strip() if kind and kind != "OUTER" else side
        elif kind:
            join_type = kind
        else:
            join_type = "INNER"
        table = j.this.name if hasattr(j.this, "name") else str(j.this)
        on_expr = str(j.args.get("on") or j.args.get("using") or "")
        result["joins"].append({
            "type": join_type,
            "table": table,
            "on": on_expr[:120],
        })

    # ---- Subqueries ----
    result["has_subquery"] = len(list(ast.find_all(exp.Subquery))) > 0

    # ---- CASE WHEN ----
    cases = list(ast.find_all(exp.Case))
    result["has_case_when"] = len(cases) > 0
    branches = []
    for case in cases:
        for when in case.args.get("ifs", []):
            cond = str(when.args.get("this", ""))[:100]
            res = str(when.args.get("true", ""))[:60]
            branches.append({"when": cond, "then": res})
    result["case_when_branches"] = branches[:20]  # cap at 20

    # ---- Integer literals (magic numbers / status codes) ----
    raw_ints = set()
    for lit in ast.find_all(exp.Literal):
        if lit.is_number:
            s = str(lit.this)  # use .this to get the raw numeric string, not repr
            if s.isdigit() or (s.startswith('-') and s[1:].isdigit()):
                raw_ints.add(s)
    result["integer_literals"] = sorted(raw_ints, key=lambda x: int(x))

    # ---- String literals (excluding PARAM_ placeholders) ----
    strs = sorted({
        str(lit) for lit in ast.find_all(exp.Literal)
        if not lit.is_number and "PARAM_" not in str(lit)
    })
    result["string_literals"] = strs[:30]  # cap at 30

    # ---- Trino-only function detection ----
    trino_funcs = _detect_trino_only_functions(sql_text)
    result["trino_only_functions"] = trino_funcs

    # ---- Spark transpilation ----
    if include_spark:
        try:
            spark_sql = sqlglot.transpile(
                clean_sql, read="trino", write="spark", pretty=False
            )[0]
            result["spark_transpilation"] = spark_sql
            # Identify what changed
            changes = _diff_trino_spark(sql_text, spark_sql)
            result["dialect_changes"] = changes
        except Exception as e:
            result["spark_transpilation"] = None
            result["warnings"].append(f"Spark transpilation failed: {e}")
    else:
        result["spark_transpilation"] = None

    return result


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _table_ref(node) -> str:
    """Extract schema.table string from a Table or similar node."""
    if node is None:
        return None
    if hasattr(node, "db") and node.db:
        return f"{node.db}.{node.name}"
    if hasattr(node, "name"):
        return node.name
    # Strip PARTITION(...) suffix from string repr
    return re.sub(r'\s+PARTITION\(.*\)$', '', str(node), flags=re.I).strip()


# Known Trino functions that differ in Spark
_TRINO_TO_SPARK = {
    "APPROX_PERCENTILE": "PERCENTILE_APPROX",
    "JSON_EXTRACT_SCALAR": "GET_JSON_OBJECT",
    "FROM_UNIXTIME": "FROM_UNIXTIME",         # exists in both but syntax differs
    "ARBITRARY": "FIRST",
    "ARRAY_AGG": "COLLECT_LIST",
    "MAP_AGG": "MAP_FROM_ARRAYS",
    "MULTIMAP_AGG": None,                      # no direct equivalent
    "REDUCE": None,                            # no direct equivalent
    "TRANSFORM": "TRANSFORM",                  # same name, different syntax
    "FILTER": "FILTER",                        # same name
    "ZIP": "ARRAYS_ZIP",
    "CONTAINS": "ARRAY_CONTAINS",
    "ELEMENT_AT": "ELEMENT_AT",
    "DATE_DIFF": "DATEDIFF",
    "DATE_ADD": "DATE_ADD",
    "AT_TIMEZONE": None,
    "WITH_TIMEZONE": None,
    "TO_UNIXTIME": "UNIX_TIMESTAMP",
    "CARDINALITY": "SIZE",
    "REGEXP_EXTRACT_ALL": "REGEXP_EXTRACT_ALL",
    "REGEXP_LIKE": "RLIKE",
    "STRPOS": "LOCATE",
    "SUBSTR": "SUBSTR",
    "SPLIT": "SPLIT",
    "FLATTEN": "FLATTEN",
    "SEQUENCE": "SEQUENCE",
    "TYPEOF": None,
    "TRY": "TRY",
    "IF": "IF",
    "COALESCE": "COALESCE",
    "NULLIF": "NULLIF",
    "GREATEST": "GREATEST",
    "LEAST": "LEAST",
}


def _detect_trino_only_functions(sql_text: str) -> list[str]:
    """Return list of Trino-specific functions found in the SQL text."""
    sql_upper = sql_text.upper()
    found = []
    for fn in _TRINO_TO_SPARK:
        pattern = r'\b' + fn + r'\s*\('
        if re.search(pattern, sql_upper):
            spark_equiv = _TRINO_TO_SPARK[fn]
            found.append({
                "trino_function": fn,
                "spark_equivalent": spark_equiv if spark_equiv else "NO_DIRECT_EQUIVALENT",
                "same_name": fn == spark_equiv,
            })
    return found


def _diff_trino_spark(original: str, transpiled: str) -> list[str]:
    """
    Identify high-level syntactic changes between Trino and Spark SQL.
    Returns human-readable change notes.
    """
    changes = []
    orig_upper = original.upper()
    trans_upper = transpiled.upper()

    checks = [
        ("APPROX_PERCENTILE", "PERCENTILE_APPROX", "APPROX_PERCENTILE → PERCENTILE_APPROX"),
        ("JSON_EXTRACT_SCALAR", "GET_JSON_OBJECT", "JSON_EXTRACT_SCALAR → GET_JSON_OBJECT"),
        ("ARRAY_AGG", "COLLECT_LIST", "ARRAY_AGG → COLLECT_LIST"),
        ("ARBITRARY", "FIRST", "ARBITRARY → FIRST"),
        ("DATE_DIFF", "DATEDIFF", "DATE_DIFF → DATEDIFF"),
        ("TO_UNIXTIME", "UNIX_TIMESTAMP", "TO_UNIXTIME → UNIX_TIMESTAMP"),
        ("CARDINALITY", "SIZE", "CARDINALITY → SIZE"),
        ("REGEXP_LIKE", "RLIKE", "REGEXP_LIKE → RLIKE"),
    ]

    for trino_fn, spark_fn, msg in checks:
        if trino_fn in orig_upper and spark_fn in trans_upper:
            changes.append(msg)

    # NULLS LAST in ORDER BY (sqlglot adds this for Spark)
    if "NULLS LAST" not in orig_upper and "NULLS LAST" in trans_upper:
        changes.append("ORDER BY: NULLS LAST added (Spark default differs from Trino)")

    return changes


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Structural SQL analysis via sqlglot (Trino dialect)"
    )
    parser.add_argument("file", help="Path to .sql file, or '-' for stdin")
    parser.add_argument("--spark", action="store_true",
                        help="Include Spark transpilation in output")
    parser.add_argument("--pretty", action="store_true",
                        help="Pretty-print JSON output (default: compact)")
    args = parser.parse_args()

    if args.file == "-":
        sql_text = sys.stdin.read()
    else:
        p = Path(args.file)
        if not p.exists():
            print(json.dumps({"error": f"File not found: {args.file}"}))
            sys.exit(1)
        sql_text = p.read_text(encoding="utf-8")

    result = analyze(sql_text, include_spark=args.spark)
    indent = 2 if args.pretty else None
    print(json.dumps(result, indent=indent, ensure_ascii=False))


if __name__ == "__main__":
    main()
