# Backup, Migration, and Data Recovery

## 1. Default data paths

```text
Configuration: ~/.config/Patent_Braker/settings.json
Projects:      ~/.local/share/Patent_Braker/sessions/*.json
Logs:          ~/.local/share/Patent_Braker/logs/
Runtime:       ~/.local/share/Patent_Braker/runtime.json
Lock:          ~/.local/share/Patent_Braker/patent_braker.lock
```

XDG environment variables can change the bases. The API key remains in the application folder and should be backed up only through an approved secret manager.

## 2. Backup scope

Back up sessions, optionally settings, explicit JSON/Markdown exports, exact release archive/hash, and separately managed evidence/review records. Do not put the API key in the ordinary project backup.

## 3. Example backup

Stop the app first:

```bash
stamp=$(date -u +%Y%m%dT%H%M%SZ)
base="${XDG_DATA_HOME:-$HOME/.local/share}/Patent_Braker"
mkdir -p "$HOME/Patent_Braker_Backups"
tar -C "$(dirname "$base")" -czf "$HOME/Patent_Braker_Backups/Patent_Braker_projects_${stamp}.tar.gz" "$(basename "$base")/sessions"
chmod 600 "$HOME/Patent_Braker_Backups/Patent_Braker_projects_${stamp}.tar.gz"
```

Use approved encrypted storage.

## 4. Export versus exact restore

JSON/Markdown exports are review records but may omit internal/transient persistence fields. For exact restoration, back up session JSON files.

## 5. Restore

Stop app, back up current sessions, verify restore archive, copy only expected regular JSON files, set private ownership/modes, launch and inspect, retain pre-restore backup until acceptance.

## 6. New machine/account migration

Install same/newer compatible release cleanly; verify; stop; transfer backup securely; copy project JSON into new account’s sessions directory; correct owner/mode; configure a new scoped key separately; launch/review/export and compare expected records.

## 7. Version migration

Use strict supported migration. Do not hand-edit version fields to bypass incompatibility. Back up sessions and retain the old release before upgrading; install in a new folder and never merge source or `.venv`.

## 8. Clear Recent projects

```bash
./clear_recent_projects.sh --dry-run
./clear_recent_projects.sh --yes
```

Cleanup is destructive and does not automatically back up. Stop the app first because an in-memory project can autosave again.

## 9. Corruption recovery

Do not overwrite the affected file. Quarantine it, record size/hash, validate JSON, compare with version/schemas/demo, restore a known-good backup, and use exports to reconstruct review information if necessary. Never use unsafe code deserialization.

## 10. Atomic-write limitation

Atomic replacement reduces partial-write risk but cannot prevent device loss, malware, deletion, filesystem/hardware failure, or bad backups.

## 11. Recovery acceptance

Confirm permissions, correct version, expected recent projects, all claim/workstream/candidate/assembly/strategy/evidence/filing records, successful exports, no stale active jobs, and a disposable new-generation test.
