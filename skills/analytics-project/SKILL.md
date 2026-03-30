---
name: analytics-project
description: "DEFAULT catch-all skill for any analytical, investigative, metric, chart-building, dashboard, or SQL-based request. Use this skill whenever the user asks to analyze data, investigate a metric, build a chart or dashboard, pull SQL data for visualization, answer a business question with data, or do anything involving SPX data exploration. Triggers on: analyze, investigate, chart, dashboard, trend, metric, DSR, CFR, fulfillment, on-hold, delivery, volume, hub performance, fleet, driver, why is X low/high, show me, build me, compare, weekly/monthly trend. If in doubt about which skill to use, use this one."
---

# Skill: Analytics Project — Investigate a Metric, Build a Chart or Dashboard

**Triggered by:** "analyze X", "why is DSR low at hub Y", "build a chart of...", "investigate...", "show me..."
**Sub-skills invoked (in order):**
1. `../check-data-map/SKILL.md` — if the table is unfamiliar (Pure Skill)
2. `../smart-agent/SKILL.md` — if business context is unclear (Pure Skill)
3. `../pull-data/SKILL.md` → then `../../agents/pull-data-exec/AGENT.md` — to write SQL and execute it (Skill + Agent split)

**Agents available for delegation:**
- `../../agents/study-raw-kb/AGENT.md` — learn a new table or market (invoke with Agent tool)
- `../../agents/compassllm/AGENT.md` — bulk LLM inference (invoke with Agent tool)
- `../../agents/researcher/AGENT.md` — literature review and replication (invoke with Agent tool)

---

## Project Folder Rule (MANDATORY)

Every analytical request gets its own folder under `projects/`. No exceptions.

```
projects/{kebab-case-description}/
├── README.md         ← GitLab-facing summary (what, why, how, results)
├── PROGRESS.md       ← project-level log (NOT main-kb/PROGRESS.md)
├── scripts/
│   ├── query.sql     ← SQL query (use {placeholders} for params)
│   ├── query_01.sql  ← additional queries if needed
│   └── analysis.py   ← optional post-processing / visualization
├── data/
│   └── *.csv         ← outputs from queries
└── outputs/
    ├── *.png
    ├── *.html
    ├── *.xlsx
    └── *.pptx
```

### README.md Template (required for every project)

```markdown
# {Project Title}

**Date:** YYYY-MM-DD
**Analyst:** Matheus Aaron
**Market / Scope:** {e.g. PH, MY, Regional}
**Status:** ✅ Complete / 🔄 In Progress / ⏸ Paused

## Objective
One sentence: what question does this project answer?

## Methodology
- Data source(s): table name(s), date range
- Aggregation / filters applied
- Key assumptions

## Key Results
Bullet the headline numbers or findings (3–5 max).

## Outputs
| File | Description |
|------|-------------|
| `outputs/chart.png` | ... |
| `outputs/dashboard.xlsx` | ... |

## How to Re-run
```bash
set -a && source ../../.presto_creds.env && set +a
python scripts/run_query.py --query projects/{name}/scripts/query.sql --output projects/{name}/data/result.csv
python projects/{name}/scripts/analysis.py
```

## Notes / Caveats
Any known data limitations, exclusions, or follow-up questions.
```

Examples:
```
projects/kajang-hub-sorting-speed/
projects/id-dsr-weekly-trend/
projects/my-on-hold-root-cause/
projects/ph-fleet-utilisation-mar2026/
```

**Rules:**
1. Create the folder first, before any scripts or files
2. All scripts, data, and deliverables live inside the project folder
3. Never scatter files at root level for analytical work
4. SQL in dedicated `.sql` files — never embedded in Python
5. Run SQL via: `set -a && source .presto_creds.env && set +a && python scripts/run_query.py --query projects/{name}/scripts/query.sql --output projects/{name}/data/result.csv`
6. Always provide `computer://` links to final output files
7. README.md is mandatory — write it as the last step before closing a project (see template above)

---

## Execution Flow

### 1. Orient (before writing any SQL)
```
→ Read main-kb/PROGRESS.md
→ Read the relevant table KB file (main-kb/tables/*.md)
→ If table is unknown: invoke ../check-data-map/SKILL.md
→ If business context unclear: invoke ../smart-agent/SKILL.md
→ If status codes are used as filters: verify via main-kb or live query (see ../pull-data/SKILL.md § Resolving Unknown Status Codes)
```

### 2. Plan the Query
→ Follow the checklist in `../pull-data/SKILL.md` (Steps 1–4)

### 3. Write and Run
→ Write SQL to `projects/{name}/scripts/query.sql`
→ Apply all rules from `../pull-data/SKILL.md` (SQL Hard Rules + Query Planning Checklist)
→ Test with LIMIT 5 first (invoke agent: `../../agents/pull-data-exec/AGENT.md`)
→ Run full query (invoke agent: `../../agents/pull-data-exec/AGENT.md`)
→ If result > threshold: hand off to user (see ../pull-data/SKILL.md § Hand-off Protocol)

### 4. Analyze and Visualize
→ Use pandas for data processing
→ Use matplotlib / plotly / openpyxl for outputs
→ For Excel: invoke `xlsx` skill first
→ For PPTX: invoke `reg-spx-ops-lm-slides` skill first

### 5. Log Project Status
→ Write findings to `projects/{name}/PROGRESS.md`
→ Write / update `projects/{name}/README.md` using the template in the Project Folder Rule section
→ If cross-cutting insight found, add brief note to `main-kb/PROGRESS.md` under "Future Exploratory Research"

---

## Analysis vs. Learning Distinction

| Request type | Skill to use | Output location |
|---|---|---|
| Build a chart / investigate a metric / answer a business question | `./SKILL.md` | `projects/{name}/` |
| Learn a new table / update KB / profile a market | Agent: `../../agents/study-raw-kb/AGENT.md` | `main-kb/` |
| Process peer SQL files | Agent: `../../agents/study-raw-queries/AGENT.md` | `query-kb/` |
| Bulk classify / translate / extract / embed text | Agent: `../../agents/compassllm/AGENT.md` | `projects/{name}/data/` |
| Literature review / paper replication | Agent: `../../agents/researcher/AGENT.md` | `projects/research-replication/` |

---

## KB Update Rule

Analytical projects do NOT pollute `main-kb/PROGRESS.md` with project-specific details.
Only add cross-cutting discoveries:

```markdown
## 🔍 Future Exploratory Research
- **{insight}** (from `{project-name}`): brief note on what's worth investigating further.
```

---

## Output Conventions

- Charts: save as `.png` to `projects/{name}/outputs/`
- Dashboards: `.xlsx` or `.html`
- Slides: `.pptx`
- Always provide `computer://` links so Matheus can open files directly
- For slides: read Cowork skill `reg-spx-ops-lm-slides`
- For Excel: read Cowork skill `xlsx`
