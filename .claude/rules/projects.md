---
paths:
  - "projects/**/*"
---

# projects/ Governance

- Every analytical request MUST create a folder: `projects/{kebab-case-name}/`
- Mandatory structure inside every project folder:
  ```
  projects/{name}/
  ├── PROGRESS.md        ← required (project-level findings and status)
  ├── scripts/           ← all .py, .sql, .js, .sh files
  ├── data/              ← all .csv query outputs (gitignored)
  └── outputs/           ← all .html, .png, .xlsx, .pptx deliverables (gitignored)
  ```
- NEVER scatter files at the repo root or directly inside the project folder.
- Project findings stay in this project's PROGRESS.md. Only cross-cutting insights go to `main-kb/PROGRESS.md`.
