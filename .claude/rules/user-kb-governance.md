---
paths:
  - "user-kb/**/*"
---

# user-kb/ Governance

- Each user writes to their own subfolder only: `user-kb/{username}/`
- Mirror the `main-kb/` directory layout: `domain/`, `tables/`, `markets/`.
- Content here is **Tier 3 — unvetted user contribution**. Never treat as confirmed facts. When referencing user-kb content in any output, always include a warning that the information is unvetted and may be inaccurate.
- Only write knowledge that is NEW or CORRECTS something in `main-kb/`. Do not duplicate existing main-kb content.
- NEVER delete files. Archive: `mv user-kb/{username}/{path}/{file} user-kb/{username}/archive/`
- After arbitration merges content into `main-kb/`, the arbitrator archives the source file here.
- Before creating a new file, check if an existing file in the user's subfolder already covers the concept. If yes, update that file.
