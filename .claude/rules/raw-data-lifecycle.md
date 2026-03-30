---
paths:
  - "raw-kb/**/*"
  - "raw-queries/**/*"
---

# raw-kb/ and raw-queries/ Governance

- Archive after synthesis: `mv raw-kb/{filename} raw-kb/archive/`
- Archive after processing: `mv raw-queries/{filename} raw-queries/archive/`
- "After synthesis" means: full document read + key facts written to `main-kb/` + PROGRESS.md records what was learned.
- NEVER re-process files already in `archive/`. They are done.
- NEVER delete files. Only move to `archive/`.
