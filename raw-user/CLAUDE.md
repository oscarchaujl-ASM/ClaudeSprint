# raw-user/ — Per-User Raw Source Documents

Each user has a subfolder named after their email prefix (e.g., `matheus.aaron@shopee.com` → `matheus.aaron/`).

## Rules

1. **Own subfolder only.** Users may only write to `raw-user/{own username}/`.
2. **Archive after synthesis.** Once a raw document has been fully read and key facts written to `user-kb/{username}/`, move it to `raw-user/{username}/archive/`.
3. **Never re-process archived files.** Files in `archive/` are done.
4. **Never delete files.** Only move to `archive/`.
5. **Subfolder auto-creation.** If `raw-user/{username}/` does not exist at session start, create it with an `archive/` subdirectory.
