# user-kb/ — Per-User Knowledge Contributions

Each user has a subfolder named after their email prefix (e.g., `matheus.aaron@shopee.com` → `matheus.aaron/`).

## Rules

1. **Own subfolder only.** Users may only write to `user-kb/{own username}/`. Writing to another user's subfolder is forbidden.
2. **Mirror main-kb structure.** Use `domain/`, `tables/`, `markets/` subdirectories matching `main-kb/`.
3. **No duplicates.** Only write knowledge that is NEW or CORRECTS something in `main-kb/`. Do not copy existing main-kb content here.
4. **Archive, never delete.** Move obsolete files to `user-kb/{username}/archive/`.
5. **Unvetted until arbitrated.** Content here is Tier 3 (unvetted user contribution). It becomes Tier 1 only after an arbitrator merges it into `main-kb/`.
6. **Subfolder auto-creation.** If `user-kb/{username}/` does not exist at session start, create it with `domain/`, `tables/`, `markets/`, and `archive/` subdirectories.

## Username Derivation

```python
import os
email = os.environ.get("END_USER_EMAIL", "unknown")
username = email.split("@")[0]  # matheus.aaron@shopee.com → matheus.aaron
```
