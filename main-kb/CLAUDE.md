# main-kb/ — Tier 1 Knowledge (Vetted, Authoritative)

- NEVER delete files. Archive: `mv main-kb/{path}/{file} main-kb/archive/`
- After ANY change: update README.md (index) and PROGRESS.md (facts).
- PROGRESS.md = facts only (limitations, verified facts, pending work). NOT session logs.
- Project-specific findings stay in `projects/{name}/PROGRESS.md`, not here.
- Start every session by reading README.md and PROGRESS.md in this folder.
- query-cache/ contains ephemeral CSV snapshots — gitignored, may be stale.

## Domain File Governance (1 MD = 1 Domain)

- domain/ follows a strict 1-file-per-domain rule. Each file owns one operational concept.
- Before creating a new domain MD: check README.md domain/ section. If an existing file
  already covers the concept — update that file. Do NOT create a parallel file.
- NEVER create a file named after the source document (e.g., "lm_handbook.md",
  "hemanth_reference.md" as a dump). Route by concept, not by source.
- Multi-topic source documents must be DISTRIBUTED across existing domain files.
  Only create a new MD for concepts with no existing coverage AND 5+ distinct facts.
- Market-specific content always goes to markets/{cid}.md in addition to any domain file.
