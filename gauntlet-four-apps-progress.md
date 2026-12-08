# Gauntlet Run Board

## Summary
- Goal: Add `healthcare` (earthians/marley), `lending`, `churchit`, and `poultry` to the live stack, source lock, and image deployment config.
- Quality bar: pinned version-16 commits from official repos; dependency-correct requirements/install loops; both deployment stacks register 20 apps; live `list-apps` = 20; healthy site, ping/login 200; build and migrate exit 0; no regression to existing apps; upstream churchit effects on website/shared records recorded.
- Overall state: COMPLETE
- Current wave: closed
- Required modules: 5 / 5 complete
- Active: none
- Blocked: none
- Live result: 20 apps installed; healthcare 16.11.0, lending 16.8.4, churchit 0.9.0, poultry 0.1.0; build/migrate/cache exit 0; sync_apps rerun exit 0; ping/login 200; all containers healthy
- Whole-system gate: PENDING
- Known effects: churchit owns public website and can delete non-standard genders; payments already installed so online giving can be configured later.
- Constraint: no sub-agents (user instruction); lead execution with direct verification and disclosed limited independence.
- Last update: 2026-12-08T00:10:00Z

## Modules

| ID | Output | Depends on | Quality gate | Owner | Round | Status | Last verdict | Largest gap | Evidence | Next action |
|---|---|---|---|---|---:|---|---|---|---|---|
| M1 | `dev/versions.json` + 4 pin entries | None | JSON parses; 20 unique apps; exact commits | Lead | 1 | READY | None | None | None | Update |
| M2 | `dev/bootstrap.sh`, `dev/sync_apps.py` loops/generated allowlist | M1 | `bash -n`, py_compile, dependency order | Lead | 1 | BLOCKED | None | None | None | M1 done |
| M3 | `deployment/Containerfile`, `docker-compose.image.yml`, `docker-compose.dokploy.yml` | M1 | commit ARGs, COPYs, HEAD asserts, loops, compose config | Lead | 1 | BLOCKED | None | None | None | M1 done |
| M4 | Docs: README, operations, deployment | M1-M3 | 20-app tables, no stale counts | Lead | 1 | BLOCKED | None | None | None | M1-M3 done |
| M5 | Backup + live install/verify | M1-M4 | backup hashes; list-apps 20; build/migrate 0; ping/login 200 | Lead | 1 | BLOCKED | None | None | None | Config done |

## Event Log

| When | Module | Transition | Evidence or decision | Unlocked / next |
|---|---|---|---|---|
| 2026-12-08T00:10:00Z | — | CREATED | Scope fixed to four unique apps; pins resolved from official GitHub refs | Configure lock |
