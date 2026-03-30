# SPX Data Analyst — AI SQL Agent Template

A Claude-powered data analyst template for SPX Express teams. It pulls live data from Shopee's DataSuite via TrinoSQL and converts results into charts, Excel dashboards, and PowerPoint slides.

This is a **clean template** — the knowledge base directories are empty and ready to be populated for your team's specific domain.

---

## What This Agent Does

- Writes and executes TrinoSQL against Shopee's DataSuite Personal SQL API
- Maintains a structured, tiered knowledge base (`main-kb/`, `query-kb/`, `user-kb/`)
- Produces deliverables: CSV snapshots, Excel reports (`.xlsx`), HTML dashboards, and slide decks (`.pptx`)
- Supports LLM enrichment of tabular data via CompassLLM (Shopee's internal LLM gateway)

---

## Getting Started

### 1. Clone this repo

```bash
git clone https://git.garena.com/matheus.aaron/ai-sql-agent-template.git
cd ai-sql-agent-template
```

### 2. Access Requirements (Shopee-internal)

You need active Shopee employee access to request the following:

| Token | Where to get it | Stored in |
|---|---|---|
| `PERSONAL_TOKEN` | DataSuite portal → Personal SQL API → Generate token | `.presto_creds.env` |
| `END_USER_EMAIL` | Your Shopee work email (e.g. `your.name@shopee.com`) | `.presto_creds.env` and `.compass.env` |
| `COMPASS_API_KEY` | CompassLLM portal → API Keys | `.compass.env` |
| `GITLAB_PAT` | `git.garena.com` → User Settings → Access Tokens (scope: `api`, `write_repository`) | `.gitlab.env` |

### 3. Credential Files

Create these 3 files in the project root. They are gitignored and must never be committed.

**`.presto_creds.env`**
```bash
PERSONAL_TOKEN=your_datasuite_personal_token_here
END_USER_EMAIL=your.name@shopee.com
```

**`.compass.env`**
```bash
COMPASS_API_KEY=your_compass_api_key_here
END_USER_EMAIL=your.name@shopee.com
```

**`.gitlab.env`**
```bash
GITLAB_PAT=your_gitlab_pat_here
```

### 4. Python Requirements

Python 3.10+ is required:

```bash
pip install -r requirements.txt
```

### 5. Claude / Cowork Setup

This agent runs inside **Claude's Cowork mode** (Claude desktop app).

1. Install the Claude desktop app and sign in
2. Open Cowork and select this folder as your workspace
3. The agent will auto-load `CLAUDE.md` and the rules in `.claude/rules/` on every session

If using Claude Code CLI:
```bash
cd ai-sql-agent-template/
claude
```

---

## Quick Connection Test

```bash
set -a && source .presto_creds.env && set +a
python3 skills/scripts/datasuite_api_connect.py
```

Expected output: `Connection successful!` with a 1-row DataFrame.

---

## Customizing for Your Team

1. **Add yourself as admin** in `config/authorized_roles.json`
2. **Populate `main-kb/`** with your team's domain knowledge (metrics, table schemas, market context)
3. **Add team members** to `authorized_roles.json` with appropriate roles
4. **Update the Onboarding GitLab Repo** section in `CLAUDE.md` with your team's repo URL

---

## Repository Structure

```
ai-sql-agent-template/
├── CLAUDE.md                ← Agent identity, skills map, rules index
├── README.md                ← This file
├── requirements.txt         ← Python dependencies
├── .gitignore               ← Data/credential exclusions
├── config/
│   └── authorized_roles.json ← Role → member mapping
├── .claude/
│   ├── settings.json        ← Shared team settings
│   └── rules/               ← Path-scoped governance rules
├── skills/                  ← Context-enrichment layers (SKILL.md)
│   └── scripts/             ← Shared executable scripts
├── agents/                  ← Self-contained execution agents (AGENT.md)
├── main-kb/                 ← Tier 1 vetted knowledge base (empty — populate for your team)
├── query-kb/                ← Tier 2 peer SQL knowledge (empty)
├── user-kb/                 ← Tier 3 user contributions (empty)
├── raw-kb/                  ← Raw source documents (empty)
├── raw-queries/             ← Peer SQL files (empty)
├── projects/                ← One folder per analytical request (empty)
└── research/                ← R&D pipeline (empty)
```

---

## Security

- Never commit any `.env` file
- Never print, echo, or log credential values
- Credentials are always loaded programmatically via `dotenv_values()` and passed directly to API clients
- `latitude` and `longitude` in tracking tables are PII-sensitive — avoid selecting them
