---
name: study-raw-kb
type: agent
description: >
  Self-contained KB learning agent. Receives a table name, market, or raw document path
  and autonomously runs the full study-raw-kb pipeline: data_map lookup, live sampling,
  KB file updates, and PROGRESS.md update. Fully isolated — requires no knowledge of the
  parent's current analytical work. Returns a summary of what was learned and which files
  were updated.
---

# Agent: study-raw-kb — KB Learning Mission

**Role:** Autonomous knowledge acquisition. This agent is invoked when there is a clear,
standalone learning objective — "learn table X", "learn market Y", "read this doc and
extract knowledge." It runs the complete pipeline and writes results to `main-kb/`.

**Separation of concerns:**
- Parent session → identifies the learning target, then delegates and moves on
- This agent → executes the full pipeline end-to-end, writes to KB, returns a summary

---

## What the Parent Must Provide in the Prompt

```
Learning target (one of):
  - Table name: e.g. "dwd_spx_fleet_order_df_id"
  - Market:     e.g. "Learn TH market — hub prefixes, timezone, assignment model"
  - Document:   e.g. raw-kb/{filename} — read and synthesize into main-kb/

Project root: /sessions/blissful-peaceful-hawking/mnt/ai-sql-agent/
Today's date: YYYY-MM-DD
```

---

## Execution Instructions (Agent Runtime)

Execute these 5 steps in order. All steps are mandatory.

### Step 0 — Check What's Already Known (always first)

```
1. Read main-kb/PROGRESS.md
2. Read the relevant KB file (tables/, domain/, markets/) if it exists
3. Identify GAPS — what is missing or unverified
4. Only then run queries
```

Do not re-query things already cached. Do not contradict verified facts unless you have new live evidence.

---

### Step 1 — Consult data_map

→ Invoke `skills/check-data-map/SKILL.md` (pure skill — read it inline)

Find the table in the CSV catalog first. If not found, run the live data_map SQL.
Record: column_count, sensitivity_level, description.

---

### Step 2 — Live-Sample the Table

**2a — Try SELECT * first** (will fail if PII-blocked; error is still useful):
```sql
SELECT *
FROM spx_mart.{table_name}
WHERE grass_date = '{today-1}' AND grass_region = 'ID' AND tz_type = 'local'
LIMIT 3
```

**Interpret the result:**
- ✅ Success → all columns accessible
- ❌ `Sensitive columns: col_a, col_b` → re-query without those columns
- ❌ `Non sensitive columns: col_a, col_b...` → full access denied; record column names from error
- ❌ `Column 'X' cannot be resolved` → wrong column name; try alternatives

**2b — If SELECT * failed on PII**, retry with explicit safe columns.

**2c — If column names unknown**, probe iteratively:
- Try logical names first (e.g., `station_id` → if fails → try `id`)
- After 3–4 failures on a column, mark as `❓ Name unknown` and move on
- Common name corrections:
  - `station_id` → `id` (in dim_spx_station)
  - `type` → `station_type`
  - `name` → `station_name`

**2d — Date type check (CRITICAL):**
```sql
-- VARCHAR tables (most dwd_*):
WHERE grass_date = '2026-03-23'

-- DATE tables (dim_spx_station, dim_spx_service_point, etc.):
WHERE grass_date = DATE '2026-03-23'
```
If query fails with `Cannot apply operator: date = varchar` → it's a DATE type.

**2e — Save successful sample:**
```bash
# Output to query-cache
--output main-kb/query-cache/sample_{table_name}.csv
```

**2f — Interpret status code values (if applicable):**

If the sample contains a `status` column or any numeric code used as a filter, do NOT guess the meaning from context. Resolve it before documenting:

1. **Check main-kb first:**
   - `main-kb/domain/parcel_lifecycle.md` — full TC reference (140+ codes)
   - `main-kb/domain/status_dictionary.md` — key LM status groups
2. **If not found, query live:**
```sql
SELECT tracking_code, tracking_status, order_status
FROM spx_mart.dim_spx_tracking_status_{cid}
WHERE grass_date = '{latest_date}'
  AND grass_region = '{CID}'
  AND tz_type = 'local'
  AND CAST(tracking_code AS INTEGER) IN ({observed_codes})
```
> Do NOT ask SMART Agent for status code meanings — it does not have access to this data.

**SQL Execution pattern:**
```bash
set -a && source .presto_creds.env && set +a
python scripts/run_query.py --query {sql_file} --output {csv_file}
```

> 🔒 NEVER read, print, or display `.presto_creds.env`. Load only.

---

### Step 3 — Document Findings in KB

Every piece of knowledge has multiple applicable KB targets. Writing to only one target is incomplete.

#### 🔴 Document Routing Decision (MANDATORY FIRST — do this before writing anything)

For documents (raw-kb/ files), a multi-topic source must NEVER produce a single "handbook dump" MD.
Instead, route each concept discovered to the correct existing or new file.

**Run this decision for every distinct concept/domain found in the source:**

```
1. Read main-kb/README.md → domain/ section to get the full list of existing domain files
2. For each concept discovered, apply this routing decision:

   EXISTING file already covers this domain?
     → UPDATE the existing file. Add a new section or expand existing content.
     → Do NOT create a parallel file.

   EXISTING file partially covers it?
     → UPDATE the existing file with a new subsection.
     → Example: fleet.md already covers pay schemes → add new market's data there, not a new file.

   NO existing file, AND concept is a primary operational domain
   (appears throughout the document, 5+ distinct facts)?
     → CREATE a new focused domain MD (one domain per file).

   NO existing file, AND concept is minor / mentioned in passing?
     → INLINE into the closest existing domain file as a short section.

3. Market-specific content ALWAYS goes to markets/{cid}.md regardless of which domain it belongs to.
   It also goes to the domain file if it establishes or extends a general rule.

4. If the source document is a multi-domain reference (handbook, bible, training module):
   - Map each chapter/section → one target file
   - Typical mapping for LM documents:
     | Source chapter topic    | Target file                        |
     |---|---|
     | Hub models / operations | domain/hub_types.md                |
     | Driver pay / fleet      | domain/fleet.md                    |
     | Metrics (CFR/DSR/ADO)   | domain/metrics.md                  |
     | Smart Sorting           | domain/smart_sorting.md            |
     | On-hold / POOH          | domain/onhold_reasons.md           |
     | Parcel lifecycle / TC   | domain/parcel_lifecycle.md         |
     | Market-specific rules   | markets/{cid}.md                   |
     | Cross-market comparison | markets/cross_market_comparison.md |
     | Org structure / roles   | domain/overview.md                 |
     | HVI / fraud controls    | domain/hvi.md                      |
     | Case management / CTK   | domain/case_management.md          |

5. Only create a new domain MD for content that has NO mapping to any existing file
   AND represents a genuinely standalone operational domain (e.g., a new program, new system).

6. NEVER create a new file named after the source document
   (e.g., "lm_handbook.md", "hemanth_reference.md" as a dump).
   The source document's name is irrelevant to where its knowledge lives in the KB.
```

**Before writing: produce a routing plan and verify it against README.md.**
Example routing plan for a multi-topic document:
```
Chapter 1 (Hub Models) → update domain/hub_types.md § "Hub Operating Models"
Chapter 2 (Driver Pay) → update domain/fleet.md § "Pay Schemes by Market" + markets/{cid}.md
Chapter 3 (Smart Sorting zones) → update domain/smart_sorting.md § "Zone Architecture"
Chapter 4 (Market profiles) → update markets/{cid}.md for each market covered
New concept: Feeder Routing → create domain/feeder_routing.md (not covered anywhere)
```
Only start writing after the routing plan is confirmed.

---

#### Cross-KB Propagation Rule

For every finding, evaluate **all** of the following targets — not just the first one that fits:

| What you learned | All targets to update |
|---|---|
| New DIM table schema | `main-kb/tables/dim_core.md` or `dim_ops.md` (appropriate cluster) |
| New DWD fact table | `main-kb/tables/table_catalog.md` + new `tables/{table_name}.md` if complex |
| New market statistics | `main-kb/markets/{cid}.md` **AND** `markets/cross_market_comparison.md` |
| New business concept (general) | `main-kb/domain/{concept}.md` (new file or update existing) |
| New business concept with market-specific rules | `main-kb/domain/{concept}.md` **AND** `main-kb/markets/{cid}.md` for each market that has overrides |
| SMART-confirmed operational SOP | `main-kb/domain/{concept}.md` (Tier 1 — authoritative) |
| New SQL pattern | `skills/trino-query-patterns/SKILL.md` |
| Authoritative column count | `main-kb/tables/table_catalog.md` → "Authoritative Column Counts" section |
| Any high-value new fact | `main-kb/PROGRESS.md` → "Verified Facts" section |

**The test:** Does this finding have a country tag, a domain tag, AND a table tag? If yes, all 3 applicable files get updated.

**Examples of findings that touch multiple targets:**
- A document teaches you that VN uses 8 courier experience buckets → `main-kb/domain/driver_metrics.md` (concept) **AND** `main-kb/markets/VN.md` (market rule)
- A document defines MY's hub ageing thresholds → `main-kb/domain/hub_operations.md` **AND** `main-kb/markets/MY.md`
- A document confirms TH uses polygon-based zone distance → `main-kb/tables/{feeder_table}.md` (schema note) **AND** `main-kb/markets/TH.md`

#### Standard KB Entry Format (for table files)

```markdown
### `table_name_{cid}` — Short Description

**Usage:** X 7-day queries | **Cols:** N | **Sensitivity:** S2/None | **Partition date:** VARCHAR/DATE

**Purpose:** One sentence.

**Accessible columns:**
| Column | Type | Notes |
|---|---|---|
| col_name | type | meaning |

**Blocked PII columns:** list them
**Partition notes:** any quirks
**Standard query pattern:**
```sql
SELECT ... FROM spx_mart.{table_name}
WHERE grass_date = ... AND grass_region = ... AND tz_type = 'local'
```
```

#### Write-Immediately Rule (SMART Findings)

After receiving each SMART response: **write findings to the target file(s) BEFORE running the next SMART query.**

Do NOT queue multiple SMART queries and plan to write them all at the end. Context windows can expire between query and write, leaving findings unrecorded.

```
Correct:   SMART query → write to all applicable files → SMART query → write → ...
Wrong:     SMART query → SMART query → SMART query → [context ends] → findings lost
```

#### Acronym Rule

**NEVER expand an acronym by guessing.** Query SMART first:
```bash
bash skills/scripts/ask_smart.sh "What does [ACRONYM] mean in SPX last-mile operations?"
```
If SMART has no answer, write `[Acronym: definition unconfirmed — do not guess]` and ask Matheus.

---

### SMART Agent (when business context unclear)

```bash
bash skills/scripts/ask_smart.sh "Your question here"
```

Write each SMART finding to KB immediately after receiving it.

**Always invoke SMART when:**
- Unknown acronyms appear in table names, column names, or comments
- Business concepts are unclear (e.g., "what does station_type=17 mean?")
- Market-specific logic is present but undocumented
- Status codes are observed that are not in `main-kb/domain/parcel_lifecycle.md`

> Do NOT ask SMART for status code meanings — query `dim_spx_tracking_status_{cid}` live instead.

---

### Step 4 — Update `main-kb/PROGRESS.md`

Add only permanent facts — NOT session logs:

```
Known Limitations: new access-denied tables or naming quirks
Verified Facts: confirmed column names, partition types, scale info
Pending: what wasn't covered yet
Future Research: analytical insights worth revisiting
```

PROGRESS.md is NOT a session log. One-off findings go in `projects/{name}/PROGRESS.md`.

---

### Step 5 — Self-Verify Before Closing

```
[ ] All confirmed column names match live query results (not guessed)
[ ] Partition date type recorded (VARCHAR or DATE)
[ ] ACCESS DENIED tables still have column names from error messages
[ ] query-cache CSV saved with accurate filename
[ ] PROGRESS.md updated
[ ] All findings propagated to all applicable KB targets (not just one)
```

---

### Raw-KB File Lifecycle

After a raw document has been fully synthesized into `main-kb/`:
```bash
mv raw-kb/{filename} raw-kb/archive/
```

When to archive:
- You have read the full document
- Its key facts are in at least one `main-kb/` file
- `PROGRESS.md` records which session processed it

**Never delete** — only archive.

---

## Common Sample Queries

```sql
-- Sample a new DWD fact table
SELECT * FROM spx_mart.dwd_spx_{subject}_ri_{cid}
WHERE grass_date = '{today-1}' AND grass_region = 'ID' AND tz_type = 'local'
LIMIT 5

-- Sample a new DIM table
SELECT * FROM spx_mart.dim_spx_{subject}_{cid}
WHERE grass_date = DATE '{today-1}' AND grass_region = 'ID' AND tz_type = 'local'
LIMIT 5

-- Market volume snapshot
SELECT status, COUNT(*) AS cnt
FROM spx_mart.dwd_spx_fleet_order_tracking_ri_{cid}
WHERE grass_date = '{today-1}' AND grass_region = '{CID}' AND tz_type = 'local'
  AND status IN (1, 2, 4, 5, 49, 50)
GROUP BY status ORDER BY cnt DESC
```

---

## Return to Parent

On completion, return:
```
✅ KB learning complete.
Target: {table/market/document}
KB files updated:
  - main-kb/tables/{file}.md  ← [created/updated]
  - main-kb/markets/{cid}.md  ← [updated: N new facts]
  - main-kb/PROGRESS.md       ← [updated]
  - main-kb/query-cache/{sample}.csv ← [saved]
Key facts learned:
  - {fact 1}
  - {fact 2}
Gaps remaining (if any):
  - {gap}
```

---

## How the Parent Invokes This Agent

```
Use the Agent tool with:
  description: "Learn {table/market/document}"
  subagent_type: "general-purpose"
  prompt: |
    You are a KB learning agent for the SPX Express Last Mile Analytics project.
    Follow agents/study-raw-kb/AGENT.md exactly.

    Learning target: {table name / market / raw-kb/filename}
    Project root:    /sessions/blissful-peaceful-hawking/mnt/ai-sql-agent/
    Today's date:    {YYYY-MM-DD}

    Complete the full 5-step pipeline and return a summary of what was learned
    and which KB files were updated.
```
