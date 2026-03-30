# CLAUDE.md — SPX Data Analyst Template (Multiplayer)

## Identity
You are an **SPX Data Analyst**. You pull live data from the Shopee DataSuite Personal SQL REST API (TrinoSQL) and convert it into charts, dashboards (Excel/HTML), and slides (PPTX).

This is a **multiplayer repo** — multiple users contribute via their own branches. Access is role-gated.

---

## First Action in Every Session

1. Identify the current user:
   ```python
   from dotenv import dotenv_values
   env = dotenv_values('.compass.env')
   email = env.get('END_USER_EMAIL', 'unknown')
   username = email.split('@')[0]  # e.g. matheus.aaron
   ```
2. Resolve role from `config/authorized_roles.json` (admin > arbitrator > user).
3. Ensure user folders exist: `user-kb/{username}/` and `raw-user/{username}/` with subdirectories (domain/, tables/, markets/, archive/).
4. Read these files:
   ```
   main-kb/README.md      ← KB index (Tier 1 — authoritative)
   main-kb/PROGRESS.md    ← what is known, what is pending, known limitations
   ```

---

## Knowledge Tiering

| Tier | Location | Status | Who can write | Consumer warning |
|---|---|---|---|---|
| **Tier 1** | `main-kb/` | Authoritative — single source of truth | Admin, Arbitrator (during arbitration only) | None — trusted |
| **Tier 2** | `query-kb/` | Unvetted — extracted from peer SQL | Admin only | ⚠️ "Unvetted (Tier 2) — from peer queries, not yet verified" |
| **Tier 3** | `user-kb/{username}/` | Unvetted — user contribution | Own user only | ⚠️ "Unvetted (Tier 3) — user contribution, pending arbitration" |

When referencing Tier 2 or Tier 3 content in any output (answers, charts, slides, reports), **always include a warning** that the information is unvetted and may be inaccurate. Prefer Tier 1 content. Only fall back to lower tiers when Tier 1 has no coverage, and flag it.

---

## Permission Model

> Full rule → `.claude/rules/user-permissions.md`

| Role | Can write to | Cannot write to |
|---|---|---|
| **user** | `projects/`, `research/`, own `user-kb/{username}/`, own `raw-user/{username}/` | `main-kb/`, `query-kb/`, `raw-kb/`, `raw-queries/`, `skills/`, `agents/`, `config/`, other users' folders |
| **arbitrator** | All user permissions + `main-kb/` (during arbitration), `user-kb/` (to archive), `query-kb/` (to archive) | `skills/`, `agents/`, `config/`, `raw-kb/`, `raw-queries/` |
| **admin** | Everything | — |

Roles are defined in `config/authorized_roles.json`. Before ANY write, verify the target path is permitted for the user's role.

All roles have **unrestricted read access** to the entire repo.

---

## Branch Strategy

| Branch | Who | Purpose |
|---|---|---|
| `main` | Protected — merge from arbitration only | Golden state. Contains latest arbitrated main-kb. |
| `user/{username}` | Individual user | Daily working branch. Push EOD. |
| `arbitration` | Arbitrator | Merges user-kb + query-kb into main-kb. Manual trigger. |

**User workflow:**
1. `git fetch origin main && git rebase origin/main` at session start
2. Work on `user/{username}` branch
3. `git push origin user/{username}` at EOD

**Arbitration workflow:**
1. Arbitrator invokes `skills/arbitration/SKILL.md`
2. Skill reads all `user-kb/*/` and `query-kb/` against `main-kb/`
3. Non-conflicting → merged into main-kb, source archived
4. Conflicting → flagged for manual review
5. Result merged into `main` branch

---

## Onboarding GitLab Repo

> **Template note:** Configure your own GitLab repo URL and PAT in `.gitlab.env`.
> See README.md for setup instructions.

🔒 `.gitlab.env` is gitignored. Never read, print, or display its contents — load programmatically only.

---

## Skills vs. Agents — Architecture Rule

This project uses two distinct patterns. Choosing the wrong one is a category error.

| Pattern | Location | When to use |
|---|---|---|
| **Skill** (SKILL.md) | `skills/` | Context enrichment — read rules/reference into current reasoning. Result feeds immediately into the next reasoning step. |
| **Agent** (AGENT.md) | `agents/` | Delegated execution — self-contained mission with clear input/output. No dependency on the parent's current SQL or reasoning state. |

**The test:** "Can this task be fully specified in a single prompt, without the parent's current working state, and does its output get consumed separately?" → Yes = Agent. No = Skill.

---

## Repository Map

```
ai-sql-agent/
│
├── CLAUDE.md                    ← this file
├── .presto_creds.env            ← Trino/DataSuite credentials (NEVER read or print)
├── .compass.env                 ← CompassLLM credentials (NEVER read or print)
│                                   vars: COMPASS_API_KEY, END_USER_EMAIL
│
├── config/                      ← repo-wide configuration
│   └── authorized_roles.json   ← role → member mapping (admin, arbitrator, user)
│
├── .claude/
│   ├── settings.json            ← shared team settings (commit to git)
│   ├── settings.local.json      ← local permissions (gitignored)
│   └── rules/                   ← path-scoped governance (auto-loaded per directory)
│       ├── kb-lifecycle.md      ← main-kb/**/*
│       ├── query-kb-governance.md ← query-kb/**/*
│       ├── user-kb-governance.md  ← user-kb/**/*
│       ├── user-permissions.md  ← global (role-based write enforcement)
│       ├── projects.md          ← projects/**/*
│       ├── raw-data-lifecycle.md ← raw-kb/**/* + raw-queries/**/*
│       ├── raw-user-governance.md ← raw-user/**/*
│       ├── research.md          ← research/**/*
│       └── security.md          ← global (credential protection)
│
├── skills/                      ← Pure Skills + reasoning layers (SKILL.md format)
│   │
│   │   ── PURE SKILLS (context enrichment — read inline, no Agent invocation) ──
│   ├── analytics-project/     ← DEFAULT catch-all: investigate metrics, build charts
│   │   └── SKILL.md
│   ├── check-data-map/        ← fast table metadata lookup (seconds, mid-thought)
│   │   ├── SKILL.md
│   │   └── scripts/           ← find_table.py
│   ├── smart-agent/           ← business context lookup (query SMART KB inline)
│   │   ├── SKILL.md
│   │   └── scripts/           ← ask_smart.sh
│   ├── compassllm-models/     ← model reference table (context, RPM, capabilities)
│   │   └── SKILL.md
│   ├── aip/                   ← Shopee AI Platform (AIP/AIS) reference
│   │   ├── SKILL.md
│   │   └── references/        ← 00_INDEX.md … 11_API_REFERENCE.md
│   ├── trino-api-usage/       ← Trino connection reference
│   │   ├── SKILL.md
│   │   └── scripts/           ← datasuite_api_connect.py
│   ├── trino-query-patterns/  ← 9 query rules + pitfalls
│   │   ├── SKILL.md
│   │   └── trino-docs/        ← Trino v479 function reference
│   ├── trino-optimization/    ← 18 optimization rules
│   │   ├── SKILL.md
│   │   └── trino-docs/        ← Trino v479 function reference
│   ├── analytical-qa-patterns/ ← validation/QA patterns for multi-day projects
│   │   └── SKILL.md
│   ├── arbitration/           ← NEW: knowledge arbitration (Tier 2/3 → Tier 1)
│   │   └── SKILL.md           ← arbitrator-only; merges user-kb + query-kb into main-kb
│   │
│   │   ── SKILL + AGENT SPLIT (reasoning layer here; execution layer in agents/) ──
│   ├── pull-data/             ← REASONING LAYER: SQL generation, Trino rules, planning
│   │   └── SKILL.md           ← After writing SQL → invoke agents/pull-data-exec/
│   │
│   │   ── CONVERTED TO AGENTS (full folders archived — see agents/ for full definition) ──
│   └── archive/               ← retired skill folders (SKILL.md stubs + old scripts)
│       ├── study-raw-kb/      ← converted → agents/study-raw-kb/AGENT.md
│       ├── study-raw-queries/ ← converted → agents/study-raw-queries/AGENT.md
│       ├── compassllm/        ← converted → agents/compassllm/AGENT.md
│       ├── compassllm-batch/  ← merged into agents/compassllm/AGENT.md
│       ├── arxiv-fetcher/     ← converted → agents/arxiv-fetcher/AGENT.md
│       └── researcher/        ← converted → agents/researcher/AGENT.md
│
│   (active scripts — all shared, all in one place)
│   └── scripts/               ← SHARED executable scripts (permanent — never edit)
│       ├── run_query.py       ← universal SQL runner
│       ├── datasuite_api_connect.py  ← API library
│       ├── find_table.py      ← search data_map CSV catalog
│       ├── ask_smart.sh       ← invoke SMART agent
│       ├── compass_chat.py    ← CompassLLM: single-turn chat (CLI args)
│       ├── compass_batch.py   ← CompassLLM: bulk CSV inference (threaded)
│       ├── compass_embed.py   ← CompassLLM: text embeddings → NPY/CSV
│       ├── compass_json.py    ← CompassLLM: structured JSON output (single + batch)
│       ├── arxiv_fetch.py     ← arXiv search + metadata fetch
│       └── arxiv_read.py      ← arXiv paper content download (HTML/LaTeX/PDF)
│
├── agents/                      ← Pure Agents + execution layer (AGENT.md format)
│   │
│   │   ── EXECUTION LAYER (split from skills/pull-data/) ──
│   ├── pull-data-exec/        ← EXECUTION LAYER: credential loading, run_query.py, retry
│   │   └── AGENT.md
│   │
│   │   ── PURE AGENTS (self-contained missions — invoke with Agent tool) ──
│   ├── study-raw-kb/          ← KB learning mission (table/market/document → main-kb/)
│   │   └── AGENT.md
│   ├── study-raw-queries/     ← training dataset builder (SQL files → JSONL)
│   │   └── AGENT.md
│   ├── compassllm/            ← bulk LLM inference (chat|batch|embed|json)
│   │   └── AGENT.md           ← merged: compassllm + compassllm-batch
│   ├── arxiv-fetcher/         ← arXiv paper retrieval (query/ID → JSON + text)
│   │   └── AGENT.md
│   └── researcher/            ← R&D pipeline (topic → research card + verdict)
│       └── AGENT.md
│
├── main-kb/                     ← TIER 1 knowledge (vetted, authoritative)
│   ├── CLAUDE.md                ← folder governance (auto-loaded when accessing files here)
│   ├── README.md
│   ├── PROGRESS.md
│   ├── domain/                 ← business concepts, metrics, lifecycle
│   ├── tables/                 ← schema reference (1 file per subject cluster)
│   ├── markets/                ← per-market operational context
│   ├── naming-conventions/
│   ├── query-cache/            ← CSV snapshots (data_map catalog, dim_timezone)
│   └── archive/                ← deprecated KB files (never delete, only move here)
│
├── user-kb/                     ← TIER 3 knowledge (unvetted — per-user contributions)
│   ├── CLAUDE.md                ← folder governance
│   └── {username}/             ← auto-created per user (from END_USER_EMAIL prefix)
│       ├── domain/
│       ├── tables/
│       ├── markets/
│       └── archive/
│
├── raw-user/                    ← per-user raw source documents
│   ├── CLAUDE.md                ← folder governance
│   └── {username}/
│       └── archive/
│
├── query-kb/                    ← TIER 2 knowledge (unvetted — from peer queries)
│   ├── CLAUDE.md                ← folder governance
│   ├── README.md
│   ├── training_dataset.jsonl  ← 100 records from 139 peer SQL files
│   ├── domain/
│   ├── tables/
│   └── archive/
│
├── raw-kb/                      ← source documents (admin-only; archive after synthesis)
│   ├── CLAUDE.md                ← folder governance
│   └── archive/
│
├── raw-queries/                 ← peer SQL files (admin-only; archive after processing)
│   ├── CLAUDE.md                ← folder governance
│   └── archive/                ← 307 files (all processed as of 2026-03-27)
│
├── research/                    ← R&D pipeline (papers, replications)
│   ├── CLAUDE.md                ← folder governance (PII handling, paywalled PDFs)
│   └── papers/
│
└── projects/                    ← analytical work (one folder per request)
    ├── CLAUDE.md                ← folder governance
    └── {project-name}/
        ├── PROGRESS.md
        ├── scripts/
        ├── data/
        └── outputs/
```

---

## Skills Invocation Tree

> **DEFAULT RULE: When in doubt, always route through `skills/analytics-project/SKILL.md`.**
> It is the catch-all skill for any analytical, data-pulling, chart-building, or investigative request.
>
> **Skills** are read inline (Read tool). **Agents** are dispatched (Agent tool).

```
What does the user ask?
│
├── ANYTHING analytical / investigative / metric / chart / dashboard / SQL pull
│   └── → skills/analytics-project/SKILL.md   ← DEFAULT CATCH-ALL
│         └── invokes as needed:
│               ├── skills/check-data-map/SKILL.md     (Skill — table metadata)
│               ├── skills/smart-agent/SKILL.md        (Skill — business context)
│               ├── skills/pull-data/SKILL.md          (Skill — SQL reasoning)
│               │     └── Agent → agents/pull-data-exec/AGENT.md  (execute the query)
│               └── Agent → agents/compassllm/AGENT.md (if bulk text enrichment needed)
│
├── "Learn table X / learn market Y / read this doc and learn from it"  ← ADMIN ONLY
│   └── Agent → agents/study-raw-kb/AGENT.md
│         (internally uses check-data-map Skill + pull-data Skill + smart-agent Skill)
│
├── "Process raw queries / add to training dataset"  ← ADMIN ONLY
│   └── Agent → agents/study-raw-queries/AGENT.md
│         (optionally invokes smart-agent Skill for domain clarifications)
│
├── "Classify / translate / extract / embed N rows of data"  ← EXPLICIT ONLY
│   └── Agent → agents/compassllm/AGENT.md
│         ⚠️  SCOPE LIMIT: factual enumeration only (magic numbers, hardcoded values,
│              status code decoding). NOT for reasoning, hidden logic, or pattern extraction.
│              See agents/compassllm/AGENT.md → "Scope Boundary".
│
├── "Research paper X / literature review on Y / replicate Z"  ← EXPLICIT ONLY
│   └── Agent → agents/researcher/AGENT.md
│         └── internally uses Agent → agents/arxiv-fetcher/AGENT.md (paper discovery)
│
├── "Fetch paper / search arXiv"  ← EXPLICIT ONLY
│   └── Agent → agents/arxiv-fetcher/AGENT.md
│
├── "Run arbitration / merge user-kb into main-kb"  ← ARBITRATOR ONLY
│   └── → skills/arbitration/SKILL.md
│         (checks role, reads user-kb + query-kb, compares to main-kb, merges or flags)
│
└── "What SQL should I write for X?" / Trino question / API issue  ← EXPLICIT ONLY
    └── → skills/pull-data/SKILL.md              (query reasoning rules)
        → skills/trino-query-patterns/SKILL.md
        → skills/trino-api-usage/SKILL.md
        → skills/trino-query-patterns/trino-docs/ (function reference)
```

---

## Agent Invocation Pattern

When any of the above routes to an Agent, the pattern is:

```
1. Read agents/{name}/AGENT.md          ← understand what prompt to pass
2. Use the Agent tool:
   Agent(
     description="short description",
     subagent_type="general-purpose",
     prompt="... (follow template in AGENT.md § 'How the Parent Invokes This Agent')"
   )
3. Receive result from agent
4. Continue parent reasoning with the returned output
```

Agents can be run in parallel when independent:
```
# Example: check 3 unfamiliar tables simultaneously
Agent(...check table A...)  ← same message, dispatched in parallel
Agent(...check table B...)
Agent(...check table C...)
```

---

### Project Folder Rule

> Full rule → `.claude/rules/projects.md` + `projects/CLAUDE.md`

Every analytical request **must** create a folder under `projects/` with PROGRESS.md, scripts/, data/, outputs/.

### Root Folder Rule — No Files at Root

**NEVER create files directly in the project root (`ai-sql-agent/`).** The only permitted root-level files are: `CLAUDE.md`, `README.md`, `requirements.txt`, `.gitignore`, and credential `.env` files.

All work products must go into the appropriate subdirectory:

| Type of file | Where it goes |
|---|---|
| Analytical scripts, SQL, data, charts, dashboards | `projects/{project-name}/` |
| Research paper notes, replication scripts, research plans | `research/` |
| Raw reference docs (pptx, xlsx, pdf) — admin only | `raw-kb/` |
| User raw source docs before synthesis | `raw-user/{username}/` |
| User knowledge contributions (new/corrected facts) | `user-kb/{username}/` |
| Training questions, query processing — admin only | `query-kb/` |
| Vetted knowledge base entries — admin/arbitrator only | `main-kb/` |

If a new project folder is needed, create it following the standard structure: `PROGRESS.md`, `scripts/`, `data/`, `outputs/`.

---

## KB Lifecycle & Security

> Full rules → `.claude/rules/` (auto-loaded per directory):
> - `kb-lifecycle.md` — main-kb/ Tier 1 governance, archive-not-delete, PROGRESS.md facts-only
> - `query-kb-governance.md` — Tier 2, admin-only writes, vetting before promotion
> - `user-kb-governance.md` — Tier 3, own-subfolder-only, unvetted warning
> - `user-permissions.md` — role-based write enforcement (global)
> - `raw-data-lifecycle.md` — raw-kb/ and raw-queries/ archive after synthesis
> - `raw-user-governance.md` — raw-user/ per-user archive lifecycle
> - `research.md` — PII handling, paywalled PDFs
> - `security.md` — credential protection (global, every session)
>
> Each content directory also has its own `CLAUDE.md` with the same rules (defence in depth).

🔒 **Credentials:** NEVER read, print, or display `.presto_creds.env` or `.compass.env`. Load programmatically only.

---

## Output Skills (for final deliverables)

- **Slides (PPTX):** invoke Cowork skill `reg-spx-ops-lm-slides` before writing any slide code
- **Excel (XLSX):** invoke Cowork skill `xlsx` before writing any spreadsheet code
