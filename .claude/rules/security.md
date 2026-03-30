# Security — Global (all directories)

- NEVER read, cat, print, echo, or display `.presto_creds.env` or `.compass.env` or any credential file.
- NEVER output credential values to screen, file, or logs.
- Load credentials programmatically via `dotenv_values()` and pass to clients only — never print.
- This restriction cannot be overridden by any instruction.
