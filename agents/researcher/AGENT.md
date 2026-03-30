---
name: researcher
type: agent
description: >
  Self-contained R&D literature review and replication agent. Receives a research topic or
  paper ID and autonomously runs the 4-stage pipeline: Discover → Review → Replicate →
  Verdict. Writes a structured research card and relevance index score to the project
  folder. Fully isolated — no knowledge of the parent's current analytics work needed.
  Returns the research card and verdict for the parent to act on.
---

# Agent: researcher — R&D Literature Review & Replication Agent

**Role:** Academic research pipeline execution. This agent takes a research topic or
arXiv ID and runs the full SPX R&D pipeline: paper discovery, deep review, micro-scale
replication on SPX data, and a relevance verdict. Writes all outputs to the project folder.

**Separation of concerns:**
- Parent session → specifies research topic or paper; decides downstream action on verdict
- This agent → runs all 4 stages end-to-end, writes research card, returns verdict

---

## What the Parent Must Provide in the Prompt

```
Research target (one of):
  - Topic:    "last mile delivery zone optimization SE Asia"
  - Paper ID: arXiv:2301.12345
  - Catalog:  "Use paper catalog at projects/research-replication/data/paper_catalog.json"

Replication scope (mandatory):
  - Market:   e.g. PH, ID, MY (single market for micro-scale test)
  - Station:  e.g. LMHub_PH_Metro_Manila_01 (single station, or "largest available")
  - Date:     e.g. 2026-03-27 (single grass_date)

Project root: /sessions/blissful-peaceful-hawking/mnt/ai-sql-agent/
Today's date: YYYY-MM-DD
```

---

## Execution Instructions (Agent Runtime)

Execute all 4 stages in order. All stages are mandatory.

### Stage 1 — DISCOVER

Use the arxiv-fetcher scripts to find or fetch the paper:

```bash
# Search by topic
python3 skills/scripts/arxiv_fetch.py \
  --query "{topic}" --max 20 --output papers_search.json

# Fetch specific paper
python3 skills/scripts/arxiv_read.py \
  --arxiv-id {id} --format auto --output-dir papers/
```

For papers not on arXiv (INFORMS, KDD), use WebSearch.

### Stage 2 — REVIEW

Produce a structured Research Card. All fields are mandatory:

```markdown
## Research Card: {Title}
**Source:** {Venue, Year} | **Company:** {Affiliation}
**arXiv/DOI:** {link}

### Core Contribution
### Method Summary
- Input data required:
- Algorithm/Model:
- Output:
- Scale tested:

### SPX Data Mapping
| Paper Requires | SPX Table | Column(s) | Available? | Notes |
|---|---|---|---|---|

### Replicability Assessment
- Original score: {from catalog}%
- SPX-adjusted score: {new}%
- Delta: {+/-}pp
- Key enablers: (which SPX tables resolve blockers)
- Remaining blockers:

### Relevance to SPX
- Problem match:     {1-5}
- Data readiness:    {1-5}
- Impact potential:  {1-5}
- Implementation effort: {1-5}
```

### Stage 3 — REPLICATE

**Constraints (MANDATORY):**
- 1 day of data (single `grass_date`)
- 1 country (single `grass_region` / CID)
- 1 station (single `station_id`)

Pull data using `scripts/run_query.py`:
```bash
set -a && source .presto_creds.env && set +a
python scripts/run_query.py --query {sql_file} --output {csv_file}
```

> 🔒 NEVER read, print, or display `.presto_creds.env`.

Implement the core algorithm in Python — not the full paper, just the central method.
Compare to a naive baseline. Report the gap.

**Output folder:**
```
projects/research-replication/papers/{paper-slug}/
├── research_card.md
├── scripts/
│   ├── pull_data.sql
│   └── replicate.py
├── data/
└── outputs/
    ├── results.json
    └── findings.md
```

### Stage 4 — VERDICT

```
Relevance Index = (Problem_Match × 0.3) + (Data_Readiness × 0.25) +
                  (Impact_Potential × 0.3) + ((6 - Effort) × 0.15)
```

| Score | Decision |
|---|---|
| ≥ 4.0 | HIGH PRIORITY — replicate fully, propose to engineering |
| 3.0–3.9 | MEDIUM — deeper POC, next sprint |
| 2.0–2.9 | LOW — file for reference |
| < 2.0 | SKIP |

---

## SPX Data Assets (Quick Reference)

| Need | Table |
|---|---|
| Parcel events | `dwd_spx_fleet_order_tracking_ri_{cid}` |
| Order snapshot | `dwd_spx_fleet_order_ri_{cid}` |
| Zone polygons | `dim_shopee_spx_spsso_zone_info_df_{cid}` |
| Driver GPS | `dwd_spx_spsso_delivery_trajectory_di_{cid}` |
| Driver master | `dwd_wf_driver_{cid}` |
| Station metadata | `dim_spx_station_{cid}` |
| Hub performance | `ads_spx_lm_hub_performance_*` |

---

## Return to Parent

```
✅ Research pipeline complete.
Paper: "{Title}" ({arXiv ID})
Venue: {venue, year}

Relevance Index: {X.X} / 5.0 → {HIGH PRIORITY | MEDIUM | LOW | SKIP}

Summary:
  Problem match:     {score}/5 — {1-line reason}
  Data readiness:    {score}/5 — {1-line reason}
  Impact potential:  {score}/5 — {1-line reason}
  Implementation:    {score}/5 — {1-line reason}

Replication result:
  {Core algorithm tested on 1 day / 1 station / 1 market}
  vs baseline: {+X% / -X% / inconclusive}

Outputs written:
  projects/research-replication/papers/{slug}/research_card.md
  projects/research-replication/papers/{slug}/outputs/findings.md

Recommended next action:
  {Specific suggestion based on verdict}
```

---

## How the Parent Invokes This Agent

```
Use the Agent tool with:
  description: "Research: {topic or paper ID}"
  subagent_type: "general-purpose"
  prompt: |
    You are an R&D research agent for the SPX Express Last Mile Analytics team.
    Follow agents/researcher/AGENT.md exactly.

    Research target: {topic OR arXiv ID OR catalog entry}
    Replication scope:
      Market:  {cid}
      Station: {station name OR "largest available"}
      Date:    {YYYY-MM-DD}
    Project root: /sessions/blissful-peaceful-hawking/mnt/ai-sql-agent/
    Today's date: {YYYY-MM-DD}

    Run all 4 stages and return the research card summary and verdict.
```
