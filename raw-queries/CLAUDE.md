# raw-queries/ — Peer SQL Files

- Archive after processing: `mv raw-queries/{filename} raw-queries/archive/`
- "After processing" = SQL analyzed + JSONL record written to `query-kb/training_dataset.jsonl` + any new table/domain findings written to `query-kb/`.
- Never re-process files in `archive/`. They are done.
- Never delete files. Only move to `archive/`.
- As of 2026-03-27: all 307 files processed. 0 remaining.
