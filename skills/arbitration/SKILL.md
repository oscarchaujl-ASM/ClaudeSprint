# Arbitration Skill — Merge Tier 2/3 Knowledge into Tier 1

## Purpose

Ingest knowledge from `user-kb/` (Tier 3) and `query-kb/` (Tier 2) into `main-kb/` (Tier 1) after vetting. This skill is invoked manually by an authorized arbitrator.

## Access Control

Before executing, this skill MUST:
1. Load `END_USER_EMAIL` from `.compass.env` (programmatically, never print)
2. Derive username: `email.split('@')[0]`
3. Load `config/authorized_roles.json`
4. Check that username is in `roles.arbitrator.members` or `roles.admin.members`
5. If not authorized: **REFUSE** with message "Arbitration requires arbitrator or admin role. Your username '{username}' is not authorized."

## Input Sources

The arbitrator specifies what to arbitrate. Options:

- **All pending**: scan all `user-kb/*/` subfolders + `query-kb/` for non-archived files
- **Specific user**: scan only `user-kb/{username}/`
- **Specific file**: arbitrate a single file by path

## Arbitration Process

For each candidate file:

### Step 1 — Extract Claims
Read the file and extract discrete factual claims (e.g., "table X has column Y", "DSR for MY is calculated as Z").

### Step 2 — Compare Against main-kb/
For each claim, search `main-kb/` for related content:

- Read `main-kb/README.md` to find which file covers the topic
- Read the relevant main-kb file(s)
- Determine: is this claim new, redundant, or conflicting?

### Step 3 — Classify and Act

| Classification | Action |
|---|---|
| **NEW — not conflicting** | Merge into the appropriate `main-kb/` file. Follow main-kb governance: update README.md and PROGRESS.md. Archive the source file. |
| **EXISTING — not conflicting** (redundant) | Archive the source file. No main-kb change. Log as "REDUNDANT". |
| **CONFLICTING** with existing main-kb content | Do NOT merge. Write to conflict report. Log as "FLAGGED". |

### Step 4 — Vetting (for Tier 2 query-kb content)
Before merging query-kb content, the standard vetting checks must pass:
1. Table confirmed to exist via `data_map` query
2. Columns sampled live and verified (invoke pull-data skill + pull-data-exec agent if needed)
3. Business logic cross-checked with SMART agent
4. Inconsistencies with existing `main-kb/` resolved

For Tier 3 user-kb content, vetting is at the arbitrator's discretion — they may trust known contributors or apply the same rigor as Tier 2.

### Step 5 — Archive Source
After merging or marking as redundant:
- `user-kb/{username}/{path}/{file}` → `user-kb/{username}/archive/{file}`
- `query-kb/{path}/{file}` → `query-kb/archive/{file}`

## Output: Arbitration Report

Create a report at `projects/arbitration-runs/{YYYY-MM-DD}/REPORT.md`:

```markdown
# Arbitration Report — {YYYY-MM-DD}

**Arbitrator:** {username}
**Sources scanned:** {list of user-kb subfolders and/or query-kb}

## Summary
- Merged: {N} claims into main-kb
- Redundant: {N} claims archived (no main-kb change)
- Flagged: {N} conflicts requiring manual review

## Merged
| Source file | Target main-kb file | Claims merged |
|---|---|---|
| ... | ... | ... |

## Redundant
| Source file | Reason |
|---|---|
| ... | Already covered in main-kb/{file} |

## Flagged Conflicts
| Source file | Conflicting main-kb file | Source says | main-kb says | Recommended action |
|---|---|---|---|---|
| ... | ... | ... | ... | ... |
```

If there are flagged conflicts, also write them to `projects/arbitration-runs/{YYYY-MM-DD}/conflicts.md` for human review.

## Project Folder

Arbitration runs use the standard project folder structure:
```
projects/arbitration-runs/
├── PROGRESS.md          ← running log of all arbitration runs
├── {YYYY-MM-DD}/
│   ├── REPORT.md        ← full report for this run
│   └── conflicts.md     ← only if conflicts exist
└── {YYYY-MM-DD}/
    └── ...
```

## Post-Arbitration

After arbitration completes:
1. Update `main-kb/README.md` if new files were added
2. Update `main-kb/PROGRESS.md` with facts learned
3. Commit all changes
4. The arbitrator merges into `main` branch
