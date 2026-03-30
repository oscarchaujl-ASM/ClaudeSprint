---
name: study-raw-queries
type: agent
description: >
  Dual-function KB builder and training dataset builder. Receives a batch of SQL files and
  autonomously runs the full pipeline in a single pass: classify, deep-dive, write JSONL
  record (training dataset), write/update domain MD files (KB), write table MD (for
  pipelines), and archive the file. Both outputs are equally important — KB domain files
  serve future analysts directly; JSONL records are the machine-readable training artifact.
  Fully isolated — requires no knowledge of the parent's current work.
---

# Agent: study-raw-queries — KB Builder + Training Dataset Builder

**Role:** Dual-function SQL file processor. For every file processed, two outputs are
produced in a SINGLE PASS:

1. **KB Output** (`query-kb/domain/*.md`, `query-kb/tables/*.md`) — Human-readable reference
   documents. These are the PRIMARY output for future analyst use. A future analyst should
   be able to understand a domain completely from the domain MD file without ever needing
   to re-read the raw SQL. These files must be substantive: business definitions, formula
   variants, detection patterns, SQL templates, magic numbers explained, table roles,
   market-specific logic, open questions.

2. **Training Dataset Output** (`query-kb/training_dataset.jsonl`) — Machine-readable
   structured record for forward-engineering. Every JSONL field must be populated.

**Both outputs are required for every file. Neither is optional.**

**Separation of concerns:**
- Parent session → identifies which files to process and provides domain context
- This agent → reads files, builds KB, writes JSONL records, archives

---

## What the Parent Must Provide in the Prompt

```
Target (one of):
  - Specific file: "raw-queries/archive/{filename}.sql"
  - Next unprocessed: "Process the next unprocessed file in raw-queries/archive/"
  - Batch:           "Process up to N unprocessed files"

Project root: /sessions/blissful-peaceful-hawking/mnt/ai-sql-agent/
Today's date: YYYY-MM-DD
```

---

## Execution Instructions (Agent Runtime)

Execute these steps in order. All steps are mandatory.

### ⚠️ SESSION RESUME RULE

If resuming from a previous context summary or continuing a prior session:

1. **ALWAYS run Step 0 first** — do NOT trust the summary's file list. Session summaries can contain hallucinated or stale filenames.
2. Run the Step 0 Python script to get the true unprocessed set.
3. Only proceed to Step 1 after Step 0 confirms your file list. The filesystem is ground truth.

### 🔴 NO SCRIPTED PROCESSING

SQL files **MUST** be read manually, one at a time, using the `Read` tool.

**NEVER** write a script, Python loop, or bash `for f in *.sql` to batch-read or auto-extract SQL files.

Why: scripts produce mechanical records that fail the 90% forward-engineering quality standard. Manual reading forces genuine understanding of each query — which is the entire point of this agent.

```
Allowed:   Read tool on a single file → analyze → write JSONL → archive → repeat
Forbidden: Python loops, bash for-loops, parallel file reads, automated extraction scripts
```

---

### Step 0 — Check Current State (ALWAYS FIRST, even if resuming)

The parent will provide the **source directory** containing files to process (e.g., `raw-queries/regops_spx/adhoc/`).
Files are read from the source directory first and moved to `raw-queries/archive/` **only after** processing is complete (Step 7).

```python
python3 -c "
import json, os, sys
JSONL = 'query-kb/training_dataset.jsonl'
SOURCE_DIR = sys.argv[1] if len(sys.argv) > 1 else 'raw-queries/regops_spx/adhoc'
ARCHIVE = 'raw-queries/archive'
with open(JSONL) as f:
    recs = [json.loads(l) for l in f]
processed = set()
for r in recs:
    sf = r.get('source_file', '')
    if isinstance(sf, list):
        for s in sf: processed.add(os.path.basename(str(s)))
    else:
        processed.add(os.path.basename(str(sf)))
# Collect unprocessed from source dir (not yet archived)
source_files = set(os.listdir(SOURCE_DIR)) if os.path.isdir(SOURCE_DIR) else set()
# Also include files already in archive that haven't been processed (resuming an interrupted batch)
archive_files = set(os.listdir(ARCHIVE)) if os.path.isdir(ARCHIVE) else set()
unprocessed_source = sorted([f for f in source_files if f not in processed and f.endswith(('.sql','.ipynb'))])
unprocessed_archive = sorted([f for f in archive_files if f not in processed and f.endswith(('.sql','.ipynb'))])
print('=== Unprocessed in SOURCE DIR ===')
print(unprocessed_source)
print(f'  Count: {len(unprocessed_source)}')
print('=== Unprocessed in ARCHIVE (interrupted batch) ===')
print(unprocessed_archive)
print(f'  Count: {len(unprocessed_archive)}')
print(f'Total unprocessed: {len(unprocessed_source) + len(unprocessed_archive)}')
" raw-queries/regops_spx/adhoc
```

> Replace `raw-queries/regops_spx/adhoc` with the actual source directory the parent provides.

Do NOT trust the parent's file list. The filesystem is ground truth.

**File location rule:**
- Files in SOURCE_DIR → not yet processed; read from there in Step 1
- Files in ARCHIVE that are unprocessed → interrupted batch; read from archive in Step 1
- Process source-dir files before archive-residuals (newest batch first)

---

### Step 1 — Read the SQL File

Read the full file using the `Read` tool. Do not analyze yet — just read it.

Resolve the file path as follows:
- If the file is in SOURCE_DIR (not yet archived): `Read` from `{SOURCE_DIR}/{filename}`
- If the file is in ARCHIVE only (interrupted batch): `Read` from `raw-queries/archive/{filename}`

Do NOT move the file before reading. The move to archive happens at Step 7 (after all processing is done).

---

### Step 1.5 — Run sqlglot Structural Analysis (MANDATORY)

Immediately after reading, run the structural pre-analysis script. This is not optional — it surfaces facts that are easy to miss by visual inspection alone (missed CTEs, wrong JOIN types, hidden integer literals).

```bash
python3 skills/scripts/analyze_sql.py raw-queries/archive/{filename}.sql --pretty
```

> If the file has Spark-context relevance or you need to confirm Trino-specific functions, add `--spark`.

**Read `skills/sqlglot-analysis/SKILL.md` to interpret the output.** Key fields to extract immediately:

| sqlglot field | How you use it |
|---|---|
| `query_type` | First signal for pipeline vs. adhoc classification |
| `detected_params` | Non-empty → `dashboard` (parameterized); empty → adhoc or pipeline |
| `source_tables` | Authoritative table list for `tables_used` in JSONL; strip `_id` suffix → `_{cid}` |
| `cte_names` + `cte_details` | CTE inventory with output columns — basis for CTE Breakdown section |
| `cte_dependencies` | Execution order for writing CTE descriptions in dependency sequence |
| `integer_literals` | **Complete magic number checklist** — every integer must be explained in `magic_numbers` |
| `joins` | Ground-truth JOIN types — LEFT vs INNER is frequently misread in dense SQL |
| `window_functions` | Confirms deduplication method (ROW_NUMBER, RANK, etc.) and partition keys |
| `create_target` / `insert_target` | Pipeline target table name (for 2a-i) |
| `storage_format` + `partition_cols` | Direct input for the pipeline MD file |
| `trino_only_functions` | Flags functions requiring business-logic explanation in `hidden_logic` |
| `parse_errors` | Non-empty → partial result; note in JSONL `hidden_logic` |

> ⚠️ `source_tables` replaces `_${cid}` suffixes with `_id` (parsing placeholder). In the JSONL record, always write `_{cid}`.

**After running the script, hold these structural facts in context.** They augment — but do not replace — your manual deep-dive in Step 2.

---

### Step 2 — Classify the SQL File

Using the `query_type` from sqlglot plus visual inspection, confirm:

| Type | Signal | Treatment |
|---|---|---|
| `pipeline` | `query_type` is `pipeline_*` OR contains `CREATE TABLE` / `INSERT INTO` | Full deep-dive → table MD file |
| `adhoc` | `query_type = adhoc_or_dashboard` AND `detected_params` is empty | Standard JSONL |
| `dashboard` | `query_type = adhoc_or_dashboard` AND `detected_params` is non-empty | Standard JSONL |

---

### Step 3a — Pipeline Query: Full Deep-Dive

When the query is a `pipeline` (CREATE + INSERT), perform ALL of the following before writing anything.

> **sqlglot pre-populated:** `create_target`, `insert_target`, `storage_format`, `partition_cols`, `source_tables`, `cte_names`, `cte_details`, `cte_dependencies`, `integer_literals`, `joins`, `window_functions` are already known from Step 1.5. Use them directly — do not re-derive visually what sqlglot has already confirmed.

#### 3a-i. Identify the Target Table

Extract:
- Full target table name — use `create_target` or `insert_target` from sqlglot (replace `_id` suffix with `_{cid}` if parameterized)
- Schema owner — apply these rules:

  | Schema seen in SQL | Rule |
  |---|---|
  | `spx_mart.*` | Official DE-maintained source of truth. Use as-is. Ignore any `dev_spx_mart` / `staging_spx_mart` variants — they are not authoritative. |
  | `regops_logistics.*` / `regops_spx.*` | Ops-built pipeline. **Production** environment. |
  | `dev_regops_logistics.*` / `dev_regops_spx.*` | Ops-built pipeline. **Development** environment. This can be the source of truth — Ops pipelines are not always promoted to prod. |
  | `staging_regops_logistics.*` / `staging_regops_spx.*` | Ops-built pipeline. **Staging** environment. Same caveat — may be source of truth. |
  | `${SCHEMA}` (parameterised) | Unknown until resolved. **Must** verify via Data Map before recording schema in the MD file. |
  | Blank / no qualifier | Default assumption: `regops_logistics` (prod). Confirm via Data Map. |

- Whether it is parameterised by `${cid}` (per-market) or regional — check `detected_params`
- Partition columns: use `partition_cols` from sqlglot
- Storage format: use `storage_format` from sqlglot (ORC / Parquet / null)
- Output schema: all columns with data types (manual inspection required — sqlglot does not infer types)

#### 3a-ii. Technical (BI) Logic Deep-Dive

Document every CTE and transformation step. Use `cte_dependencies` from sqlglot to process CTEs in execution order (no-dep CTEs first, then dependent ones):
- What does each CTE compute? (use `cte_details[cte_name]` to confirm output columns)
- What are the source tables and their roles? (use `source_tables`)
- What joins are used and on which keys? (use `joins` — type is ground truth)
- What filters are applied at each stage — and **why** (not just what)?
- What deduplication logic exists? (use `window_functions` to confirm function + partition keys)
- What time-window logic is used (e.g., L1D/L2D rolling windows, COT crossover)?
- What market-specific overrides exist (e.g., PH excludes `OP `/ `MB ` stations; ID timezone correction)?
- What status codes appear? Cross-reference `integer_literals` against `main-kb/domain/parcel_lifecycle.md`
- What are the aggregation keys and measure columns? (use `aggregate_functions` as a checklist)

#### 3a-iii. Business Logic Deep-Dive — Structured NL Question

Answer all of these questions (skip none):
- **What business question does this table answer?** (one sentence)
- **What operational domain does it serve?** (CFR, DSR, HVI, Hub Ops, Smart Sorting, Fleet, etc.)
- **Who likely consumes this table?** (BI dashboards, management app, ad-hoc analysts, downstream pipelines)
- **What is the grain of the output?** (e.g., 1 row per station per date, 1 row per shipment per day)
- **What makes this table pre-aggregated?** — what detail is lost vs. the raw tracking table?
- **What business rules are encoded in the SQL?** (e.g., "only LM-type stations", "only forward-dispatch statuses", "exclude OP/MB stations for PH")
- **Why does this table exist instead of querying raw tables directly?** (performance? standardisation? COT crossover complexity?)
- **What is the refresh cadence likely to be?** (daily, hourly, backfill?)
- **What known caveats or data quality risks exist?**

Decompose the business question into:
```
PRIMARY QUESTION (1 sentence):
  "What is X? / How many Y? / What % of Z?"

SCOPE/DOMAIN:
  - What operational area? (CFR, DSR, HVI, Smart Sorting, etc.)
  - Who consumes? (Management App, BI Dashboard, downstream pipeline, analyst)

OUTPUT GRAIN:
  - One row per [e.g., station per date]
  - Aggregate or detail level

FILTERS/CONSTRAINTS:
  - Date range (L1D? L7D? calendar month? relative to COT?)
  - Market scope (All / ID only / exclude SG?)
  - Status filtering (only delivered? only certain TC codes?)
  - Exclusions (exclude OP/MB stations? exclude NSS parcels?)

TIME LOGIC:
  - Is there a COT crossover? (local calendar date ≠ actual hour window)
  - Rolling window (e.g., L2D from query time?)
  - Backlog included? (yes/no/conditional)
```

This decomposition ensures the NL question is **unambiguous** and **complete enough for forward engineering**.

#### 3a-iv. Alternative SQL Approaches

For the same business question, document **at least 2 valid SQL approaches** if they exist:

```
APPROACH 1: [Description of approach]
  Pros: [advantage 1], [advantage 2]
  Cons: [tradeoff 1], [tradeoff 2]
  Row cost: [estimated volume reduction / complexity]

APPROACH 2: [Alternative approach]
  Pros: [advantage 1], [advantage 2]
  Cons: [tradeoff 1], [tradeoff 2]
  Row cost: [estimated volume reduction / complexity]

CHOSEN APPROACH: [1/2/3] because [trade-off justification]
```

**Why:** The NL question doesn't uniquely determine SQL. This gives future agents multiple valid paths to reach the same answer, with trade-offs explained.

#### 3a-v. Forward Engineering Checkpoints

Before writing the table MD file, answer:

1. **Do I understand the business question?** YES / Needs SMART clarification on: ___
2. **Can I identify all source tables?** YES / Partial (need to research: ___) / NO
3. **Can I sketch every CTE from the description?** YES / Partial (need KB files: ___) / NO
4. **Can I write the final aggregation?** YES / Partial / NO
5. **Do I know all market overrides?** YES / Partial (need clarification on: ___) / NO
6. **Are there status codes I don't recognize?** [list]
7. **Are there time windows I need to clarify?** YES / NO / [specific question]
8. **Can I identify reusable SQL patterns?** [list patterns]
9. **Is the schema confirmed?**
   - If `spx_mart.*` → confirmed, no action needed.
   - If `regops_*` or `dev_regops_*` → verify via Data Map that an Active table exists in the stated schema.
10. **Are all integer literals accounted for?** Compare `integer_literals` from sqlglot against `magic_numbers` in the planned JSONL — every integer must have an entry. Any unknown integers → mandatory SMART call.

If any answer is incomplete → the record is not ready. Invoke SMART or read more KB.

#### 3a-vi. Write the Table MD File

Create `query-kb/tables/{snake_case_table_name}.md`. Use this template:

```markdown
# `schema.table_name_{cid}`

> **Type:** Pre-aggregated pipeline table (CREATE + INSERT)
> **Schema owner:** `schema_name` — for `regops_*` tables, note: "confirmed via Data Map (YYYY-MM-DD); exists in [Dev only / Prod only / Dev + Prod]". For `spx_mart`, just write `spx_mart`.
> **Partition:** PARTITIONED_BY [col1, col2, col3]
> **Format:** ORC / Parquet
> **Grain:** One row per [description]
> **Market scope:** Per-market (`_{cid}`) / Regional (all markets in one table)

---

## Business Purpose

[One paragraph: what question does this table answer, what operational domain, who consumes it]

---

## Why This Table Exists (Pre-aggregation Rationale)

[Why is this pre-computed instead of querying raw? Complexity? Performance? COT crossover?]

---

## Output Schema

| Column | Type | Description |
|---|---|---|
| col_name | BIGINT | ... |
| ... | ... | ... |

---

## Pipeline Logic

### Source Tables
| Table | Role |
|---|---|
| schema.table_name_{cid} | ... |

### CTE Breakdown
**`cte_name`** — [what it does in 1-2 sentences]
- Key filter: `condition`
- Join: `ON col = col`
- Note: [any non-obvious logic]

[one entry per CTE]

### Aggregation / Output Logic
[How the final SELECT aggregates or transforms the CTEs into the output grain]

---

## Business Rules Encoded

- [Rule 1 — e.g., "Only station_type IN (3,12,17) = LM hubs"]
- [Rule 2 — e.g., "COT crossover: inbound_hour >= COT on L2D + inbound_hour < COT on L1D"]
- [Rule 3 — market-specific overrides, exclusions, etc.]

---

## Market-Specific Overrides

| Market | Override |
|---|---|
| PH | Excludes stations matching `^OP `, `^MB `, `MFM` |
| ID | ... |

*(omit table if no overrides exist)*

---

## Status Codes Used

| Status | Meaning |
|---|---|
| 2 | Delivering |
| 4 | Delivered |

*(omit table if no status filtering)*

---

## Refresh Cadence

[daily / hourly / backfill-only / unknown — infer from SQL logic and naming]

---

## Known Caveats / Data Quality Risks

- [Caveat 1]
- [Caveat 2]

---

## Downstream Usages (Ad-hoc Queries Observed)

| Source File | Query Purpose |
|---|---|
| filename.sql | What it uses this table for |

*(populated incrementally as adhoc queries referencing this table are processed)*

---

## Pipeline Source Files

| File | Notes |
|---|---|
| filename.sql | Original CREATE+INSERT definition |

---

## Forward-Engineering Guidance

### Business Question (Structured)
[Use decomposition from Step 3a-iii — PRIMARY QUESTION, SCOPE, GRAIN, FILTERS, TIME LOGIC]

### Alternative SQL Approaches
[From Step 3a-iv — at least 2 valid paths, with trade-offs]

### Difficulty Rating
**Complexity:** 1-5 (1=trivial, 5=expert)
  - Difficulty: [rating]
  - Why: [key complexity drivers]

### Knowledge Prerequisites (KB Files to Read)
  - [ ] File 1 (e.g., `domain/parcel_lifecycle.md` — status codes)
  - [ ] File 2 (e.g., `domain/metrics.md` — CFR definition)

### Reusable SQL Components
**Pattern Name:**
```sql
-- SQL code snippet
```
Used in: [list of queries that could/do reuse this]
```

---

### Step 3b — Adhoc / Dashboard Query: Full Processing

Adhoc and dashboard queries receive the **same forward-engineering depth** in their JSONL records as pipeline queries. No "light" treatment — the training dataset quality standard applies equally.

> **sqlglot pre-populated:** `source_tables`, `cte_names`, `cte_details`, `cte_dependencies`, `integer_literals`, `joins`, `window_functions`, `detected_params` are already known from Step 1.5.

#### 3b-i. Apply Business Question Decomposition (same as 3a-iii)

Fill in PRIMARY QUESTION, SCOPE/DOMAIN, OUTPUT GRAIN, FILTERS/CONSTRAINTS, TIME LOGIC.
Use `detected_params` to populate FILTERS/CONSTRAINTS with the parameterized variables.

#### 3b-ii. Apply Forward Engineering Checkpoints (same as 3a-v, 10 checkpoints)

Answer all 10 checkpoints. For adhoc queries, difficulty is usually lower (1-2), but status codes, market overrides, and time windows still need explicit documentation. Integer literal check (checkpoint 10) applies equally.

#### 3b-iii. Check Pipeline Table Dependency

Check whether any table in `tables_used` has a corresponding MD file in `query-kb/tables/`. If yes:
1. Set `depends_on_pipeline_table` in the JSONL record
2. Add a row to that table's **Downstream Usages** section
3. Reference the pipeline table's MD file in `knowledge_prerequisites`

#### 3b-iv. Alternative Approaches

Even for adhoc queries, document whether the same question could be answered via a pre-aggregated pipeline table vs. raw tables.

---

### Step 4 — Write the JSONL Record (ALL query types, full forward-engineering fields)

> All forward-engineering fields apply to **every query type** — pipeline, adhoc, and dashboard equally.
> The difference is depth: pipeline queries tend to have more CTEs, more market logic, more magic numbers.
> Adhoc/dashboard queries may have simpler breakdowns but must still answer: "Can an agent recreate this from the record alone?"

```python
import json

JSONL = 'query-kb/training_dataset.jsonl'

# ⚠️ DO NOT read-modify-write. Use APPEND ONLY.
# The read-modify-write pattern (open 'r' + open 'w') caused catastrophic data loss
# when an agent failed to read existing records before overwriting.

new_record = {
    # --- IDENTIFICATION ---
    "source_file": "filename.sql",          # str or list[str] for merged
    "query_type": "dashboard|adhoc|pipeline",
    "sqlglot_analysis": {},                 # PASTE full JSON from Step 1.5 here (compact, not pretty)

    # --- CLASSIFICATION ---
    "domain": "CFR|DSR|HVI|Hub Operations|Smart Sorting|...",
    "market": "All|ID|PH|MY|TH|VN|BR|TW",
    "difficulty_rating": 3,                 # 1-5 scale

    # --- NL QUESTION (STRUCTURED FOR FORWARD ENGINEERING) ---
    "nl_question": {                        # structured object
        "primary": "What is X? / How many Y? / What % of Z?",
        "scope_domain": "CFR reporting / Management App / etc.",
        "output_grain": "One row per [granularity]",
        "filters_constraints": [
            "Date range: [L1D/L7D/calendar/relative]",
            "Market: [scope]",
            "Status: [filtering]",
            "Exclusions: [what to exclude]"
        ],
        "time_logic": "[COT crossover? rolling window? backlog?]",
        "expected_output": {
            "granularity": "[dimension1, dimension2]",
            "sample_row": {
                "col1": "value1",
                "col2": "value2"
            }
        }
    },

    # --- TECHNICAL DOCUMENTATION (FORWARD ENGINEERING) ---
    "technical_breakdown": {                # structured technical details
        "source_tables": [
            {
                "name": "schema.table_name_{cid}",
                "role": "[purpose in query]",
                "partition": "[partition column]",
                "key_columns": ["col1", "col2"]
            }
        ],
        "cte_logic": [
            {
                "name": "cte_name",
                "description": "[what it computes in 1-2 sentences]",
                "source_table": "[name]",
                "key_filters": [
                    "filter1: condition + why",
                    "filter2: condition + why"
                ],
                "dedup_method": "[None/ROW_NUMBER/MIN_BY/etc + why]",
                "output_cols": ["col1", "col2"]
            }
        ],
        "alternative_approaches": [
            {
                "name": "Approach 1: [description]",
                "pros": ["pro1", "pro2"],
                "cons": ["con1", "con2"],
                "viability": "[Recommended / Alternative / Not viable + why]"
            }
        ],
        "knowledge_prerequisites": [
            "domain/parcel_lifecycle.md — status codes",
            "domain/metrics.md — CFR definition",
            "tables/table_schema.md — column reference"
        ]
    },

    # --- MARKET-SPECIFIC & MAGIC NUMBERS ---
    "market_overrides": {                   # explicit per-market logic
        "PH": "Exclude OP/MB stations",
        "SG": "Different status codes (400, 417)",
        "ID": "None — standard logic"
    },
    "status_codes_clarified": {             # explicit status mappings
        "1": "LMHub_Received (from parcel_lifecycle.md)",
        "4": "Delivered (from parcel_lifecycle.md)"
    },
    "magic_numbers": {                      # explain hardcoded values
        "24": "Same-day window in hours (SPX SLA definition)",
        "3": "Minimum attempts (SPX policy)"
    },

    # --- REUSABLE PATTERNS ---
    "reusable_sql_components": [            # extract reusable patterns
        {
            "name": "Same-day delivery detection",
            "sql": "[SQL snippet]",
            "usage_examples": ["cfr_queries", "dsr_breakdown", "hub_dashboards"]
        }
    ],

    # --- SMART FINDINGS ---
    "smart_findings": {                     # record domain clarifications
        "questions_asked": ["What is CFR formula?", "What does status 1 mean?"],
        "findings": ["...", "..."],
        "clarifications": ["..."]
    },

    # --- LEGACY FIELDS (for backward compatibility) ---
    "description": "[short description]",
    "expected_output": "[format description]",
    "hidden_logic": ["[non-obvious facts]"],
    "tables_used": ["spx_mart.table_a", "regops_logistics.table_b"],
    "target_table": "schema.table_name_{cid}",   # pipeline only
    "depends_on_pipeline_table": "schema.other_table_{cid}",  # if applicable
    "original_sql": "full SQL text here"
}

# APPEND ONLY — never use 'w' mode on training_dataset.jsonl
with open(JSONL, 'a') as f:
    f.write(json.dumps(new_record, ensure_ascii=False) + '\n')

# Verify: print total record count after append
with open(JSONL, 'r') as f:
    total = sum(1 for line in f if line.strip())
print(f"✓ JSONL append complete. Total records now: {total}")
```

---

### Step 5 — Merge Policy

Near-identical files → single JSONL record with `source_file` as a list.
Merge when files differ only in:
- Target table name (e.g., `lm` vs `lm_temp`)
- Hardcoded hub/station name
- One filter condition (e.g., `delivery = 1` vs `delivery != 1`)
- Market ID in the filename (same logic, different CID)

For pipeline merges: one MD file covers all variants; list all source files in **Pipeline Source Files** table.

---

### Step 5b — Forward-Engineering Verification

For **every record** you add, answer these questions **before looking at `original_sql`:**

**Verification Checklist:**

- [ ] I understand the business question without ambiguity
- [ ] I can identify all source tables and their roles
- [ ] I can sketch every CTE from the technical_breakdown description
- [ ] I can write the final aggregation logic
- [ ] I know all market overrides and when they apply
- [ ] I recognize all status codes (or they're explained in smart_findings)
- [ ] I understand any time windows (COT, rolling, backlog logic)
- [ ] I can identify reusable SQL patterns

**After looking at `original_sql`:**

- [ ] I now understand the logic completely
- [ ] I found a concept I didn't know → record in smart_findings
- [ ] I found a reusable pattern → add to reusable_sql_components
- [ ] I found an alternative approach → add to alternative_approaches
- [ ] **I could write this query fresh with 90%+ confidence** (with KB + this record only)

If any checkbox is unchecked → the JSONL record is **incomplete**.

---

### SMART Agent Invocation

For pipeline queries, SMART calls are **MANDATORY** when any of these appear:
- Status codes not in `main-kb/domain/parcel_lifecycle.md`
- Business terms (e.g., "NSS", "COT", "BAU", "L4", "BL", "SS_BENCHMARK", "fst_disp_cot", "zone_top_driver") that are unclear
- Table names or field names that imply a business concept not documented in `main-kb/`
- Market-specific logic that seems non-obvious
- Any hardcoded magic numbers (thresholds, status codes, type codes) not cross-referenced in KB
- **Unknown acronyms** in SQL file names, column names, table names, or comments

> 🔴 **NEVER expand an acronym by guessing.** A wrong expansion will poison every downstream KB entry.
> Pattern: `bash skills/scripts/ask_smart.sh "What does the acronym EHA mean in SPX last-mile operations?"`
> If SMART has no answer, write `[Acronym: definition unconfirmed — do not guess]` and ask Matheus.

```bash
bash skills/scripts/ask_smart.sh "Question here"
```

Write each finding immediately after receiving it — do not queue.

---

### Quality Gate (before marking a file complete)

```
KB OUTPUT (primary):
[ ] query-kb/domain/{cluster}.md created or updated with substantive content:
      - Business definition(s) of the domain concept
      - Formula variants / denominator inconsistencies documented
      - SQL detection/calculation patterns extracted (reusable snippets)
      - Magic numbers explained in plain English
      - Source tables + their roles in this domain
      - Market-specific logic / overrides
      - Open questions flagged (unresolved acronyms, unclear thresholds)
[ ] Pipeline queries: query-kb/tables/{table_name}.md created with full schema + business purpose
[ ] Definition inconsistencies noted in query-kb/domain/ with credence count

TRAINING DATASET OUTPUT (equally required):
[ ] sqlglot analysis run (Step 1.5) — output held in context
[ ] All integer_literals accounted for in magic_numbers
[ ] All source_tables confirmed via check-data-map or KB
[ ] JSONL record: original_sql populated (full SQL text)
[ ] JSONL record: nl_question — all 6 fields including filters_constraints as LIST
[ ] JSONL record: technical_breakdown — source_tables as LIST of objects, cte_logic as LIST
[ ] JSONL record: market_overrides populated (dict, explicit or {})
[ ] JSONL record: magic_numbers populated (dict, or {})
[ ] JSONL record: domain populated (non-null string)
[ ] Forward-engineering test: agent could write this query fresh with 90%+ confidence

ARCHIVE:
[ ] File moved to archive (Step 7) — LAST action after both KB and JSONL outputs are complete
```

---

### Step 6 — KB Propagation (Mandatory After Each File)

Every piece of knowledge has multiple applicable KB targets. Writing to only one target is incomplete.

> **KB-first mindset:** Before writing the JSONL record, ask: "What would a new analyst on this team need to know about this domain based on what I just read?" Write THAT into the domain MD file first. The JSONL record is then a structured encoding of the same knowledge.

#### Cross-KB Propagation Rule

| KB Target | Write when |
|---|---|
| `query-kb/domain/{concept}.md` | **ALWAYS** — every new business concept goes here first (Tier 2 / unvetted). **Definition inconsistencies MUST be noted here and ONLY here — never in main-kb.** |
| `main-kb/domain/{concept}.md` | ❌ **BLOCKED for this pipeline.** main-kb is read-only during raw-query processing. |
| `main-kb/markets/{cid}.md` | ❌ **BLOCKED for this pipeline.** main-kb is read-only during raw-query processing. |
| `main-kb/PROGRESS.md` | ❌ **BLOCKED for this pipeline.** main-kb is read-only during raw-query processing. |
| Existing `query-kb/domain/` MD (update, don't create) | When the concept **extends** an existing query-kb domain file |

> **Why main-kb is blocked here:** Raw adhoc queries contain unvetted, often inconsistent definitions. Writing conflicting logic directly into Tier 1 KB (main-kb) would pollute authoritative knowledge. All findings from this batch land in `query-kb/domain/` first and are promoted to `main-kb/` only by a separate vetting session with Matheus.

#### Definition Inconsistency Rule

When two or more queries in this batch (or versus existing JSONL records) define the same concept differently (e.g., different DSR denominators, different "active driver" filters, different CFR time windows):

1. **Note the inconsistency in `query-kb/domain/{concept}.md`** — record BOTH definitions with their source files
2. **Do NOT resolve the inconsistency yourself** — document it as unresolved
3. **More mentions of a definition = higher credence** — flag the dominant definition explicitly (e.g., "3 of 4 queries use this form")
4. **Never write the inconsistency to main-kb** under any circumstances

**Examples:**
- DSR formula differs across 3 queries → `query-kb/domain/dsr_definition.md` with all 3 variants noted
- "Active driver" filter uses 60-day in one query, 30-day in another → `query-kb/domain/driver_active_definition.md`
- CFR denominator uses dispatched vs. inbound depending on query author → `query-kb/domain/cfr_definition.md`

**The test:** Ask yourself "Is there a country tag, a domain tag, AND a table tag for this finding?" If yes, all applicable files in `query-kb/` get updated — but nothing goes to `main-kb/`.

#### Write-Immediately Rule (SMART Findings)

After receiving each SMART response: **write findings to the target file BEFORE running the next SMART query.**

```
Correct:   SMART query → write to file → SMART query → write to file
Wrong:     SMART query → SMART query → SMART query → [context ends] → findings lost
```

#### Processing Order Recommendation

1. Process all **pipeline** (CREATE/INSERT) queries first — they establish the table layer
2. Then process **adhoc/dashboard** queries — link them back to pipeline tables where relevant
3. One query at a time — no batching. For each: Step 1 (read) → Step 1.5 (sqlglot) → Step 3a/3b (deep-dive) → Step 4 (JSONL) → Step 6 (KB propagation) → Step 7 (archive)
4. After each batch: run KB Propagation check — domain files, cross-KB targets, PROGRESS.md

---

### Step 7 — Archive the File (LAST — after JSONL write and KB propagation are complete)

```bash
mv {SOURCE_DIR}/{filename} raw-queries/archive/{filename}
```

- If the file was already in `raw-queries/archive/` (interrupted batch resume): no move needed — it is already there.
- Only move files that came from SOURCE_DIR.
- **Do not move the file before Step 4 (JSONL) and Step 6 (KB propagation) are done.** A file in SOURCE_DIR that has not been archived is the canonical signal that it is unprocessed — do not corrupt this signal by archiving prematurely.

---

## JSONL Record Field Guide

### Core Fields
| Field | Required | Notes |
|---|---|---|
| `source_file` | ✅ | str or list[str]; basename only (no path prefix) |
| `query_type` | ✅ | `dashboard` = read-only reporting; `pipeline` = INSERT/writes; `adhoc` = one-off analysis |
| `domain` | ✅ | Short canonical name (CFR, DSR, HVI, Hub Operations, Smart Sorting, etc.) |
| `market` | ✅ | Market code(s) or "All" for parameterized |
| `difficulty_rating` | ✅ | 1-5 scale |
| `tables_used` | ✅ | Full schema.table names, parameterized with {cid} |
| `target_table` | pipeline only | The table being written to |
| `original_sql` | ✅ | Full text of the SQL file |

### Forward-Engineering Fields
| Field | Required | Notes |
|---|---|---|
| `nl_question` | ✅ | Structured object: primary, scope_domain, output_grain, filters_constraints, time_logic, expected_output |
| `technical_breakdown` | ✅ | Structured object: source_tables, cte_logic, alternative_approaches, knowledge_prerequisites |
| `market_overrides` | ✅ | Explicit per-market variations (or empty if none) |
| `status_codes_clarified` | ✅ | Map status codes to meanings (or empty if none) |
| `magic_numbers` | ✅ | Explain all hardcoded values (or empty if none) |
| `reusable_sql_components` | ✅ | List of SQL patterns + usage examples |
| `smart_findings` | ✅ | Record SMART clarifications: questions_asked, findings, clarifications |

### Legacy Fields (backward compatibility)
| Field | Required | Notes |
|---|---|---|
| `description` | ✅ | How: data sources, key logic, output structure |
| `expected_output` | ✅ | Granularity + key output columns |
| `hidden_logic` | ✅ | List of non-obvious facts: status codes, business rules, join quirks |
| `depends_on_pipeline_table` | optional | For adhoc queries that read pipeline tables |

---

## Forward-Engineering Success Criteria

A JSONL record is **forward-engineering ready** if:

1. **NL question is unambiguous** — any agent could interpret it the same way
2. **Technical breakdown is complete** — every CTE can be written from the description alone
3. **Market overrides are explicit** — no hidden logic lurking in the code
4. **Status codes are defined** — all codes linked to KB or SMART findings
5. **Alternative approaches are documented** — agent knows other valid paths
6. **Reusable components are extracted** — agent can reuse SQL patterns
7. **Prerequisites are listed** — agent knows what KB files to read
8. **Knowledge gaps are resolved** — SMART findings recorded; no unknowns remain
9. **Verification checklist passes** — agent can write the query fresh with 90%+ confidence

---

## Return to Parent

```
✅ Processing complete.
Files processed: {N}
JSONL records added: {N}
Table MD files created: [{list}]
Domain MD files created/updated: [{list}] — include key findings per file
Files archived: [{list}]
Unprocessed remaining: {N}
```

---

## How the Parent Invokes This Agent

```
Use the Agent tool with:
  description: "Build KB + training dataset for {cluster name}"
  subagent_type: "general-purpose"
  prompt: |
    You are a dual-function KB builder and training dataset builder for the SPX Express
    analytics project. Follow agents/study-raw-queries/AGENT.md exactly.

    Your TWO equally important outputs per file:
    1. KB: query-kb/domain/{cluster}.md — substantive reference for future analysts.
       Must contain: business definitions, formula variants, SQL patterns, magic numbers,
       table roles, market-specific logic, open questions. A new analyst should understand
       the domain from this file alone without reading the raw SQL.
    2. Training dataset: JSONL record in query-kb/training_dataset.jsonl — all fields
       populated including original_sql, nl_question (all 6 fields), technical_breakdown
       (source_tables + cte_logic as lists), market_overrides, magic_numbers, domain.

    Source directory: raw-queries/regops_spx/adhoc/   ← where unprocessed files currently live
    Archive directory: raw-queries/archive/            ← move files here AFTER processing
    Target: {specific file OR "process next unprocessed file" OR "process up to N files"}
    Project root: /sessions/affectionate-sharp-feynman/mnt/ai-sql-agent/
    Today's date: {YYYY-MM-DD}

    Key rules:
    - Read files from source directory FIRST; move to archive LAST (Step 7), after JSONL + KB propagation
    - Note definition inconsistencies in query-kb/domain/ ONLY — main-kb is strictly read-only
    - ${SCHEMA} resolves to [dev_/staging/null]regops_spx depending on context

    Return a summary of files processed, records added, and files remaining.
```
