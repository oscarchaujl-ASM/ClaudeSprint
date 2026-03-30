# projects/ — Analytical Work

- Every analytical request creates a folder: `projects/{kebab-case-name}/`
- Mandatory structure:
  ```
  projects/{name}/
  ├── PROGRESS.md   ← required
  ├── scripts/      ← .py, .sql, .js, .sh
  ├── data/         ← .csv query outputs (gitignored)
  └── outputs/      ← .html, .png, .xlsx, .pptx (gitignored)
  ```
- Never scatter files at the repo root or directly inside a project folder.
- Project findings stay in the project's own PROGRESS.md.
- Only cross-cutting insights go to `main-kb/PROGRESS.md`.
