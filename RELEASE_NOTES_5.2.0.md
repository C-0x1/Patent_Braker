# Patent Braker 5.2.0 Release Notes

## Fresh-project controls

Patent Braker 5.2.0 adds an explicit, safe way to begin each release with an empty **Recent projects** list.

Recent projects are owner-local files stored outside the downloaded application folder. A newly downloaded archive therefore cannot delete or include those projects. After closing Patent Braker, use either command:

```bash
./clear_recent_projects.sh --yes
./run_patent_braker.sh --clear-projects
```

The cleanup removes only regular `.json` files directly inside the Patent Braker sessions directory. It does not follow symbolic links and does not delete the API key, settings, logs, diagnostics, exports, application files, or private Python environment. `--dry-run` previews the files; omitting `--yes` requires typing `CLEAR` interactively. `--include-legacy` can additionally clear the former `Patent_Breaker` data-directory spelling.

The same guarded action is available in the home screen’s **Recent projects** heading and in **Settings → Local project history**.

## Cleanup safety and clarity

- Cleanup refuses to run while the Patent Braker instance lock is held.
- The localhost API action remains protected by the existing authenticated cookie, CSRF token, Host-header validation, and loopback-only service.
- The in-application confirmation states exactly what is removed and what is preserved.
- The current in-memory project is not silently destroyed; the interface explains that a later edit can autosave it again.
- Cleanup results report the number of removed files and safely skip symbolic links or non-regular entries.

## Cleaner installation and reliable verification

The launcher now installs only the exact third-party runtime dependencies into `.venv` and runs Patent Braker directly from the extracted folder. It no longer performs an editable self-install, so setuptools cannot add `build` or `patent_braker.egg-info` metadata to the visible release tree. Python bytecode writing is disabled by both the normal launcher and the standalone cleanup helper.

The installed-folder verifier now distinguishes expected deployment artifacts from packaged release content. A normal `.venv` or harmless runtime cache no longer causes `verify_installation.sh` to falsely report archive contamination. Strict pre-publication validation still rejects `.venv`, caches, build folders, egg-info, logs, and bytecode from the downloadable archives.

## Preserved production workflows

The 5.1 design-plan handoff and generation corrections remain intact:

- Selected atomic and broad levers carry into a new design plan.
- High-numbered lever selections are preserved.
- **Save and generate** uses the actual newly created workstream ID.
- Rapid duplicate saves and duplicate generation requests are guarded.
- Immutable candidate history, parallel workstreams, conflict-aware assembly, Strategic Patent Intelligence, prior-art evidence organization, and filing-readiness versioning remain available.

## Validation focus

Release validation adds dedicated coverage for:

- CLI dry-run, interactive/noninteractive behavior, and `--yes` cleanup.
- Refusal while an application instance lock is active.
- Preservation of unrelated files and owner-local settings.
- Symlink and non-regular entry handling.
- Authenticated/CSRF-protected cleanup through the localhost API.
- Home and Settings cleanup controls at narrow and desktop viewport widths.
- Empty-state behavior after clearing the final saved project.

See [`docs/REPOSITORY_VALIDATION_REPORT.md`](docs/REPOSITORY_VALIDATION_REPORT.md) for the current repository validation matrix and target-computer boundaries. `VALIDATION_REPORT.txt` preserves the concise application-release verification summary expected by the 5.2.0 runtime package contract.
