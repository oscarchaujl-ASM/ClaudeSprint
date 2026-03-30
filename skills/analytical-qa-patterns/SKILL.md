---
name: analytical-qa-patterns
description: "Data validation and QA patterns for multi-day analytical projects — validation anchors, dedup gates, escalation triggers, and drift detection. Use when running a multi-step analysis that needs quality gates, when debugging data inconsistencies, or when setting up validation anchors for reproducibility. Triggers on: data validation, QA check, validation anchor, dedup gate, data drift, multi-day analysis, post-mortem, data quality."
---

# Analytical QA Patterns — Data Validation for Multi-Day Projects

**Source:** PH SKU Split February 2026 Backtest post-mortem (2026-03-25)
**See also:** [trino_api_usage.md](../trino-api-usage/SKILL.md) | [trino_query_patterns.md](../trino-query-patterns/SKILL.md)

These patterns apply to any multi-step analytical project involving data pulls, scenario simulations, or metric computations. Following them prevents the class of bugs that caused ~3.5 hours of debugging in the PH SKU Split project.

---

## 1. The Validation Anchor

**Rule:** Before running any analysis, establish a single **validation anchor** — a specific date + known aggregate that has been verified against a prior independent source (Python simulation, historical report, or prior session).

```python
# Define anchor at top of every analysis script
ANCHOR = {
    'date':     '2026-02-01',
    'parcels':  3_017_785,
    'baseline': 47_986_124,   # PHP
    'source':   'SQL v4 run 2026-03-25 (post-dedup, post-settlement)'
}

def validate_anchor(df):
    day = df[df['delivered_date'] == ANCHOR['date']]
    actual_parcels  = day['total_cnt'].sum()
    actual_baseline = day['pay_baseline'].sum()
    for col, expected, actual in [
        ('parcels',  ANCHOR['parcels'],  actual_parcels),
        ('baseline', ANCHOR['baseline'], actual_baseline)
    ]:
        deviation = abs(actual - expected) / expected
        assert deviation < 0.01, (
            f"Anchor mismatch on {col}: got {actual:,.0f}, expected {expected:,} ({deviation:.1%} off). "
            f"Check for triplication, wrong date filter, or table settlement."
        )
    print(f"✅ Anchor OK — parcels {actual_parcels:,}, baseline PHP {actual_baseline:,.0f}")
```

Run `validate_anchor(df)` immediately after loading every CSV. If it fails, stop and diagnose before proceeding.

---

## 2. Deduplication Gate

**Rule:** Every DataFrame loaded from a DataSuite pull must pass a deduplication gate before any computation. Never assume a CSV is clean.

```python
def dedup_gate(df, key_cols, label='DataFrame'):
    before = len(df)
    df_clean = df.drop_duplicates(subset=key_cols)
    removed = before - len(df_clean)

    if removed > 0:
        ratio = before / len(df_clean)
        print(f"⚠️  {label}: {before:,} → {len(df_clean):,} rows ({removed:,} dups removed, {ratio:.1f}x ratio)")
        if abs(ratio - 3.0) < 0.1:
            print("    → Likely API triplication bug (pageSize×3). See trino_api_usage.md.")
        elif abs(ratio - 7.0) < 0.5:
            print("    → Likely SQL UNION ALL fan-out (7×). Run 1-day-at-a-time instead.")
        elif abs(ratio - 21.0) < 1.0:
            print("    → Likely BOTH bugs compounded (3× API × 7× SQL). Fix both.")
        df_clean.to_csv(...)  # overwrite source CSV
    else:
        print(f"✅  {label}: {len(df_clean):,} rows — no duplicates.")

    return df_clean
```

---

## 3. Last-Day Completeness Check

**Rule:** When collecting multi-day data in batches, always verify the last day's row count is not anomalously low. A >50% drop vs the previous comparable day signals API truncation.

```python
def check_last_day(df, parcel_col='total_cnt', date_col='delivered_date'):
    daily = df.groupby(date_col)[parcel_col].sum().sort_index()
    last_date = daily.index[-1]
    last_val  = daily.iloc[-1]
    prev_val  = daily.iloc[-2]

    if last_val < prev_val * 0.5:
        print(f"⚠️  Last day {last_date} looks truncated: {last_val:,} parcels vs {prev_val:,} on {daily.index[-2]}.")
        print("    Do not use this day in totals. Re-pull as a single-day query.")
        return last_date  # caller should exclude this date
    return None
```

---

## 4. Label Estimates Explicitly

**Rule:** Any value that is imputed, estimated, extrapolated, or based on incomplete data must be flagged in the output — never silently presented as exact.

In DataFrames, use a companion column:
```python
df['s3_complete'] = df['delivered_date'].apply(
    lambda d: 'Exact (HC-cut)' if d == '2026-02-01' else 'Estimated (≈S2b)'
)
```

In tables shared with stakeholders:
- Prefix the value with `~` (e.g., `~3.5%`)
- Add a footnote: `* estimated; exact value requires re-pull`
- Use a different color/style in charts (e.g., amber circle vs filled circle)

**Never present an estimated lower bound as the final number without a confidence interval or flag.**

---

## 5. Escalation Triggers

Stop immediately and diagnose if any of these conditions occur:

| Trigger | What it means | First action |
|---|---|---|
| Any savings figure is **negative** | DataFrame merge inflated baseline or scenario cost via duplicate rows | Check `len(df)` and run dedup gate on BOTH source CSVs |
| Baseline sum is **>20% different** from prior run on same date range | Table settlement effect, triplication, or wrong date filter | Cross-check row count and anchor; do NOT proceed until resolved |
| `len(df_raw) / len(df_dedup)` is exactly **3.0** | API triplication bug | Dedup and re-save; add to post-pull validation |
| `len(df_raw) / len(df_dedup)` is exactly **7.0** | SQL UNION ALL multi-day fan-out | Switch to 1-day-at-a-time execution |
| `len(df_raw) / len(df_dedup)` is exactly **21.0** | Both bugs compounded | Fix both independently, in order |
| Last day parcel count is **<50% of previous day** | Batch truncation at API row limit | Exclude last day; re-pull as standalone single-day query |
| Query fails with `HashAggregationOperator=82.52GB` | Table CTE scanning too much history | Try off-peak hours first; then narrow CTE date filter; then restructure to aggregate earlier |

---

## 6. Query Metadata — Always Record

Any CSV produced from a live query should have an accompanying metadata record. Either a JSON sidecar file or a print statement captured in logs:

```python
import json
from datetime import datetime

metadata = {
    'query_script':      'feb_main_sim_query.sql',
    'query_run_datetime': datetime.now().isoformat(),
    'date_start':        DATE_START,
    'date_end':          DATE_END,
    'market':            'PH',
    'idc':               'SG',
    'raw_rows':          raw_row_count,
    'rows_after_dedup':  len(df),
    'dedup_key':         MAIN_DEDUP_COLS,
    'baseline_sum_php':  float(df['pay_baseline'].sum()),
    'days_covered':      int(df['delivered_date'].nunique()),
}
with open(output_csv.replace('.csv', '_metadata.json'), 'w') as f:
    json.dump(metadata, f, indent=2)
```

This matters particularly for tables with settlement effects (`fleet_order_ri`): the same query on the same dates run a month later will produce different numbers. Without a `query_run_datetime`, you cannot know which version of reality a CSV represents.

---

## 7. Formula Verification on a Cohort

**Rule:** Before declaring a simulation correct, verify the core formula on a small, manually checkable cohort. Match the Python formula output against the SQL output on the same subset.

```python
# Pick one fleet type + one station + one day
cohort = df[(df['fleet_cat'] == '3W') &
            (df['dest_station_id'] == SOME_STATION) &
            (df['delivered_date'] == '2026-02-01')]

# Apply Python formula
py_pay = cohort.apply(lambda r: calc_pay(r['pts_before'], r['threshold'],
                                          r['inc_rate'], r['base_pay']), axis=1).sum()
sql_pay = cohort['pay_baseline'].sum()

deviation = abs(py_pay - sql_pay) / sql_pay
assert deviation < 0.01, f"Formula mismatch: Python {py_pay:,.0f} vs SQL {sql_pay:,.0f} ({deviation:.2%})"
print(f"✅ Formula verified: {deviation:.3%} deviation on 3W cohort")
```

A deviation < 1% is acceptable (floating-point rounding). A deviation > 5% requires root cause analysis before proceeding.

---

## 8. Config File for Parameters — Never Hard-Code in Multiple Places

**Rule:** Any parameter used in more than one script (date range, market, FX rate, threshold values) must live in a single `config.py` or `config.yaml`. Hard-coding the same date range in both the main sim script and the S3 driver script is a silent mismatch waiting to happen.

```python
# config.py
DATE_START   = '2026-02-01'
DATE_END     = '2026-03-01'
MARKET       = 'PH'
GRASS_REGION = 'PH'
IDC          = 'SG'
FX_PHP_USD   = 58.94
MAIN_DEDUP   = ['delivered_date','dest_station_id','dest_station_name','allowance_region','fleet_cat']
S3_DEDUP     = ['delivered_date','driver_id','dest_station_id']
```

---

## 9. Incremental Save Pattern

**Rule:** For any multi-day data collection loop, save the accumulated result to disk **after each day completes** — not just at the end. This ensures a crash or OOM on day N preserves days 1 through N–1.

```python
frames = [df_existing] if not df_existing.empty else []

for day in missing_days:
    df_day = run_query(sql_for(day))
    df_day = df_day.drop_duplicates(subset=DEDUP_KEY)
    frames.append(df_day)

    # Save after every day
    combined = pd.concat(frames).drop_duplicates(subset=DEDUP_KEY)
    combined.to_csv(output_csv, index=False)
    print(f"  ✅ {day}: {len(df_day):,} rows saved. Total: {len(combined):,} rows, {combined['delivered_date'].nunique()} days.")
```

---

*Added: 2026-03-25 from PH SKU Split Backtest post-mortem. 7 bugs catalogued, ~3.5h debugging time. All patterns above would have prevented or shortened at least one of those bugs.*
