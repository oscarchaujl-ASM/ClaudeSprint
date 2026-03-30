---
paths:
  - "research/**/*"
---

# research/ Governance

- Data outputs (CSV, xlsx) may contain PII (lat/lng, driver IDs, order IDs). Never print raw PII values to screen — aggregate or anonymize first.
- Paper PDFs are paywalled — never commit to git.
- Before saving any new data file type, verify it is covered by `.gitignore`.
- Research papers follow the folder structure: `research/papers/{paper-id}/` with `scripts/`, `data/`, `outputs/` subdirectories.
- RESEARCH_PLAN.md and CLAUDE_CODE_PROMPT.md at the research root are coordination documents — do not modify without explicit instruction.
