---
paths:
  - "query-kb/**/*"
---

# query-kb/ Governance

- **Tier 2 = UNVETTED.** Never treat as confirmed facts. Always warn consumers of this.
- **Admin/arbitrator-only writes.** Regular users may NOT edit query-kb/. Only admins and arbitrators (see `config/authorized_roles.json`) may add or modify files here.
- Never copy content directly to `main-kb/`. Treat as leads to investigate.
- Before promoting any finding to `main-kb/`, ALL vetting checks must pass:
  1. Table confirmed to exist via `data_map` query
  2. Columns sampled live and verified
  3. Business logic cross-checked with SMART agent or admin
  4. Inconsistencies with existing `main-kb/` resolved
- Promotion to `main-kb/` happens ONLY during arbitration (see `skills/arbitration/SKILL.md`).
- Never delete files. Archive: `mv query-kb/{path}/{file} query-kb/archive/`
