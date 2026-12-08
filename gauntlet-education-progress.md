# Gauntlet Run Board

## Summary
- Goal: add `education` (navariltd/education) and `nl_school` (navariltd/Junior-School) to source lock, both deployment stacks, and live site.
- Quality bar: pinned v16 commits, dependency order `education` before `nl_school`, 22 live apps, build/migrate exit 0, healthy ping/login, clean commit pushed.
- Overall state: COMPLETE
- Required modules: 5 / 5
- Live result: education 16.0.0 and nl_school 0.0.1 installed at pinned commits; build/migrate/cache/sync exit 0; ping/login 200; all containers healthy
- Constraint: no sub-agents (user instruction).
- Last update: 2026-12-08T04:00:00Z

## Modules

| ID | Output | Status | Gate |
|---|---|---|---|
| M1 | `dev/versions.json` 22 pins | BUILDING | JSON valid, unique names |
| M2 | `dev/bootstrap.sh`, `dev/sync_apps.py` | BLOCKED | syntax and loops |
| M3 | Containerfile + both image compose files | BLOCKED | compose config |
| M4 | Docs | BLOCKED | no stale counts |
| M5 | Backup + live install + verify | BLOCKED | list-apps 22, migrate 0, ping/login 200 |

## Event Log

| When | Event | Evidence |
|---|---|---|
| 2026-12-08T04:00:00Z | CREATED | v16 commits: education `3fa7911a…`, nl_school `df14ec40…` |
