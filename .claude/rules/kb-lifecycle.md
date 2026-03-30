---
paths:
  - "main-kb/**/*"
---

# main-kb/ Governance

- **Tier 1 = AUTHORITATIVE.** This is the single source of truth. All other KBs (query-kb, user-kb) are secondary and unvetted.
- **Admin/arbitrator-only writes.** Regular users may NOT edit main-kb/. Only admins and arbitrators (see `config/authorized_roles.json`) may modify files here, and arbitrators only during arbitration runs.
- NEVER delete files. Always archive: `mv main-kb/{path}/{file} main-kb/archive/`
- After ANY change: update `main-kb/README.md` (index) and `main-kb/PROGRESS.md` (facts).
- PROGRESS.md contains facts only — new limitations, verified facts, pending work. NOT session logs.
- Project-specific findings stay in `projects/{name}/PROGRESS.md`, not here.
- query-cache/ contains live CSV snapshots — these are gitignored and ephemeral.

## Domain File Governance

- domain/ = 1 file per operational domain. Before creating a new domain MD, read README.md
  and check if an existing file already covers the concept. If yes, update that file.
- NEVER name a domain file after its source document. Route by concept, not by source.
- Multi-topic source documents must be distributed across multiple target files.
  A single source → single new MD is almost always wrong for handbook-type documents.
- Only create a new domain MD when: no existing file covers the concept AND there are
  5+ distinct facts that warrant standalone documentation.
