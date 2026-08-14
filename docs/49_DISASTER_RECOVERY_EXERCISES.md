# Disaster-Recovery Exercises

Run these exercises with non-confidential demo data before relying on restoration procedures.

## Exercise 1 — Project backup and restore

1. Create offline demo and a manual project.
2. Exit application.
3. Back up sessions directory.
4. Record checksum.
5. Clear recent projects.
6. Confirm empty list.
7. Restore trusted JSON files.
8. Launch and verify both projects/history/exports.

## Exercise 2 — Corrupt one project

1. Back up all data.
2. Copy a demo project JSON and truncate the copy.
3. Confirm application ignores/rejects the corrupt file without losing other projects.
4. Restore from backup.

## Exercise 3 — Runtime rebuild

1. Back up key/settings/projects.
2. Remove or rename `.venv`.
3. Run `--repair` or normal launcher.
4. Run `--all`.
5. Confirm projects and settings remain.

## Exercise 4 — Fresh release migration

1. Keep owner-local data.
2. Extract a fresh application folder.
3. Copy only API-key text.
4. Run version/verification.
5. Confirm recent projects appear/migrate.
6. Confirm old candidate/filing histories are unchanged.

## Exercise 5 — Provider outage

1. Simulate no network or invalid key in a test environment.
2. Confirm offline demo and saved project browsing still work.
3. Confirm errors are safe/actionable.
4. Restore connection/key and verify recovery.

Record date, operator, versions, data set, outcome, recovery time, defects, and corrective actions.
