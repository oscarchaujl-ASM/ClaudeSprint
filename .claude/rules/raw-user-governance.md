---
paths:
  - "raw-user/**/*"
---

# raw-user/ Governance

- Each user writes to their own subfolder only: `raw-user/{username}/`
- Archive after synthesis: `mv raw-user/{username}/{filename} raw-user/{username}/archive/`
- "After synthesis" means: full document read + key facts written to `user-kb/{username}/`.
- NEVER re-process files already in `archive/`. They are done.
- NEVER delete files. Only move to `archive/`.
