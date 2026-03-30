"""
datasuite_api_connect.py
------------------------
Connector for Shopee's Personal SQL API (REST-based).
Replaces the old JDBC/pyhive approach — no direct Presto connection needed.

Docs: DI-PersonalSQLAPIQuickStart

Auth flow:
  POST  /dataservice/personal/query/presto  → jobId
  GET   /dataservice/personal/status/<jobId> → poll until FINISH
  GET   /dataservice/personal/result/<jobId> → fetch rows → DataFrame

Credentials are ALWAYS read from environment variables — never hardcoded.
Required env vars:
    PERSONAL_TOKEN   — your DataService personal token
    END_USER_EMAIL   — your Shopee email (e.g. matheus.aaron01@shopee.com)

StarRocks / Trino mode:
    When both `queue` (prestoQueue) AND `sr_queue` (starRocksQueue) are specified,
    the query runs in StarRocks/Trino mode. If the query fails in StarRocks or is
    ineligible (e.g. unsupported functions), it automatically falls back to Trino.
    To use StarRocks on Hive, you MUST specify both queues.
    Default StarRocks queue: regopssr-adhoc

Usage:
    from datasuite_api_connect import run_query, save_results
    df = run_query("SELECT 1 AS test")                          # Presto only
    df = run_query("SELECT 1", sr_queue="regopssr-adhoc")       # StarRocks/Trino mode
"""

import os
import time
import requests
import pandas as pd

# ── Defaults ──────────────────────────────────────────────────────────────────
BASE_URL       = "https://open-api.datasuite.shopee.io"
DEFAULT_QUEUE  = "regops-adhoc"    # Presto queue
DEFAULT_SR_QUEUE = "regopssr-adhoc" # StarRocks queue (used for StarRocks/Trino mode)
DEFAULT_IDC    = "SG"
DEFAULT_PRIO   = "3"
POLL_INTERVAL  = 5    # seconds between status polls
QUERY_TIMEOUT  = 3600 # seconds before giving up (Presto server timeout = 60 min)


# ── Credentials ───────────────────────────────────────────────────────────────

def _get_headers() -> dict:
    """Build request headers from env vars. Raises EnvironmentError if missing."""
    token = os.environ.get("PERSONAL_TOKEN", "").strip()
    email = os.environ.get("END_USER_EMAIL", "").strip()

    missing = []
    if not token:
        missing.append("PERSONAL_TOKEN")
    if not email:
        missing.append("END_USER_EMAIL")

    if missing:
        raise EnvironmentError(
            f"Missing required environment variable(s): {', '.join(missing)}\n"
            "Set them before running:\n"
            "  export PERSONAL_TOKEN=your_token\n"
            "  export END_USER_EMAIL=your.email@shopee.com"
        )

    return {
        "Authorization":  token,
        "X-End-User":     email,
        "Content-Type":   "application/json",
    }


# ── Submit ────────────────────────────────────────────────────────────────────

def _submit(sql: str, queue: str, idc: str, priority: str, sr_queue: str = "") -> str:
    """POST query to DataSuite. Returns jobId string.

    When sr_queue is non-empty, the request runs in StarRocks/Trino mode:
    the engine tries StarRocks first and automatically falls back to Trino
    if the query fails or uses unsupported functions.
    """
    headers = _get_headers()
    payload = {
        "sql":            sql.strip(),
        "prestoQueue":    queue,
        "starRocksQueue": sr_queue,   # "" = Presto-only; non-empty = StarRocks/Trino mode
        "idcRegion":      idc,
        "priority":       priority,
    }
    resp = requests.post(
        f"{BASE_URL}/dataservice/personal/query/presto",
        headers=headers,
        json=payload,
        timeout=30,
    )
    resp.raise_for_status()
    job_id = resp.json().get("jobId")
    if not job_id:
        raise RuntimeError(f"No jobId in response: {resp.text}")
    return str(job_id)


# ── Poll status ───────────────────────────────────────────────────────────────

def _poll_status(job_id: str) -> dict:
    """Poll until the job finishes. Returns the final status payload."""
    headers = _get_headers()
    url     = f"{BASE_URL}/dataservice/personal/status/{job_id}"
    start   = time.time()

    while True:
        resp = requests.get(url, headers=headers, timeout=30)
        resp.raise_for_status()
        data   = resp.json()
        status = data.get("status", "UNKNOWN")

        print(f"  [{job_id}] status: {status}")

        if status == "FINISH":
            return data
        if status in ("FAILED", "CANCELLED", "ERROR"):
            raise RuntimeError(
                f"Query {status}: {data.get('message', 'no message')}"
            )
        if time.time() - start > QUERY_TIMEOUT:
            raise TimeoutError(
                f"Query timed out after {QUERY_TIMEOUT}s (jobId={job_id})"
            )

        time.sleep(POLL_INTERVAL)


# ── Fetch results ─────────────────────────────────────────────────────────────

def _fetch_results(job_id: str, total_rows: int) -> pd.DataFrame:
    """
    GET result pages and assemble into a DataFrame.

    NOTE: `total_rows` is the total row count from the status response
    (the API calls this field 'pageSize' confusingly).
    The result endpoint returns rows in batches; we paginate using ?page=N
    until we have collected all rows.
    """
    headers    = _get_headers()
    base_url   = f"{BASE_URL}/dataservice/personal/result/{job_id}"
    all_values = []
    schema     = None
    page       = 1

    while True:
        params = {"page": page} if page > 1 else {}
        resp   = requests.get(base_url, headers=headers, params=params, timeout=60)
        resp.raise_for_status()
        data = resp.json()

        # Capture schema once
        if schema is None:
            schema = [
                col["columnName"]
                for col in data.get("resultSchema", [])
            ]

        rows = data.get("rows", [])
        if not rows:
            break  # no more data

        for row in rows:
            all_values.append(row.get("values", {}))

        collected = len(all_values)
        print(f"  Page {page}: {len(rows)} rows  (total so far: {collected:,} / {total_rows:,})")

        if collected >= total_rows:
            break  # got everything

        page += 1

    if not all_values:
        return pd.DataFrame(columns=schema or [])

    df = pd.DataFrame(all_values)

    # Reorder columns to match schema order
    if schema:
        df = df.reindex(columns=schema)

    return df


# ── Public API ────────────────────────────────────────────────────────────────

def run_query(
    sql:      str,
    queue:    str = DEFAULT_QUEUE,
    idc:      str = DEFAULT_IDC,
    priority: str = DEFAULT_PRIO,
    sr_queue: str = "",
) -> pd.DataFrame:
    """
    Submit a SQL query via the Personal SQL API and return a DataFrame.

    Args:
        sql:      TrinoSQL/Presto SQL string. Use DATE 'YYYY-MM-DD' literals.
        queue:    Presto queue name (default: regops-adhoc).
        idc:      IDC region — SG, USEast, ID (default: SG).
        priority: Query priority — 3, 4, 5 (default: 3).
        sr_queue: StarRocks queue name (default: "" = Presto-only mode).
                  When non-empty, enables StarRocks/Trino mode: the engine runs
                  the query on StarRocks first; if it fails or is ineligible
                  (unsupported functions), it automatically falls back to Trino.
                  Use DEFAULT_SR_QUEUE ("regopssr-adhoc") for the standard queue.

    Returns:
        pd.DataFrame with query results (max 2,000 rows per API limit).

    Examples:
        # Presto only (default):
        df = run_query("SELECT * FROM dev_regops_spx.some_table LIMIT 100")

        # StarRocks / Trino mode (faster for large aggregations):
        df = run_query("SELECT COUNT(*) FROM ...", sr_queue="regopssr-adhoc")
    """
    mode = f"StarRocks/Trino [{sr_queue} → {queue}]" if sr_queue else f"Presto [{queue}]"
    print(f"Submitting query to DataSuite ({mode} / {idc})…")
    job_id = _submit(sql, queue, idc, priority, sr_queue=sr_queue)
    print(f"  Job ID: {job_id}")

    status_data = _poll_status(job_id)
    total_rows  = int(status_data.get("pageSize", 0))  # 'pageSize' = total row count
    print(f"  Fetching results (~{total_rows:,} rows)…")

    df = _fetch_results(job_id, total_rows)
    print(f"  Done — {len(df):,} rows returned.")
    return df


def save_results(df: pd.DataFrame, path: str, fmt: str = "csv") -> str:
    """
    Save a DataFrame to a file.

    Args:
        df:   pandas DataFrame to save.
        path: Full file path (e.g. "/path/to/output.csv").
        fmt:  "csv" or "excel".

    Returns:
        The path where the file was saved.
    """
    import pathlib
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)

    if fmt == "csv":
        df.to_csv(path, index=False)
    elif fmt == "excel":
        df.to_excel(path, index=False, engine="openpyxl")
    else:
        raise ValueError(f"Unknown format '{fmt}'. Use 'csv' or 'excel'.")

    print(f"Saved {len(df):,} rows → {path}")
    return path


# ── Quick test ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("Testing DataSuite Personal API connection…")
    try:
        df = run_query("SELECT 1 AS connection_test")
        print("Connection successful!")
        print(df)
    except EnvironmentError as e:
        print(f"Credential error:\n{e}")
    except Exception as e:
        print(f"Connection failed: {e}")
