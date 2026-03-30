# research/ — R&D Pipeline

- Data outputs (CSV, xlsx) may contain PII (lat/lng, driver IDs, order IDs). Never print raw PII values — aggregate or anonymize first.
- Paper PDFs are paywalled. Never commit to git.
- Before saving any new data file type, verify it is covered by `.gitignore`.
- Paper folders follow: `research/papers/{paper-id}/` with `scripts/`, `data/`, `outputs/`.
- RESEARCH_PLAN.md and CLAUDE_CODE_PROMPT.md are coordination documents — do not modify without explicit instruction from Matheus.
