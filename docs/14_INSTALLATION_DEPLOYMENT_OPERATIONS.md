# Installation, Deployment, and Operations

## 1. Supported deployment

Patent Braker 5.2.0 is designed for one Ubuntu desktop user. It is a folder-based release launched by shell script, creates an isolated `.venv`, runs a Python service on `127.0.0.1`, and opens the existing browser. It is not currently a hosted multi-user service, snap, deb, Windows executable, or macOS bundle.

## 2. Clean installation

```bash
cd ~/Downloads/Patent_Braker
chmod +x *.sh
chmod 600 OpenAI_API_Key
nano OpenAI_API_Key
./clear_recent_projects.sh --yes   # optional, local-account-specific
./run_patent_braker.sh
```

The key file contains exactly one key, with no assignment label. Never merge a release into an old folder or copy `.venv`; copy only API-key text.

## 3. Launcher commands

| Command | Effect |
|---|---|
| `./run_patent_braker.sh` | Prepare/reuse environment and start UI. |
| `--version` | Print version. |
| `--help` | Show supported flags. |
| `--prepare-only` | Install/verify without starting. |
| `--repair` | Rebuild `.venv`. |
| `--verify` | Prepare and run normal verification. |
| `--api-test` | Prepare and run live provider check. |
| `--diagnostics` | Create privacy-filtered diagnostics. |
| `--no-open` | Start without opening browser. |
| `--clear-projects` | Clear owner-local saved project JSON and exit. |
| `./clear_recent_projects.sh --dry-run` | Preview cleanup. |
| `./clear_recent_projects.sh --yes` | Confirmed noninteractive cleanup. |
| `./create_desktop_shortcut.sh` | Create/update desktop shortcut. |

Always confirm the exact packaged help output.

## 4. Six startup stages

1. System compatibility: OS, architecture, Python, browser context.
2. Ubuntu prerequisites: apt metadata and missing packages.
3. Private Python environment: `.venv`, exact pins, fingerprint.
4. Runtime preflight: imports, dependency consistency, local-service smoke.
5. Requested verification: optional verifier mode.
6. Opening Patent Braker: lock, server, runtime URL, browser open.

Terminal output includes elapsed time, typical duration, and an estimated completion window. Package downloads remain visible.

## 5. Ubuntu package behavior

The launcher installs only missing prerequisites. If configured mirrors fail, it can use a temporary official HTTPS source appropriate to architecture, including Ubuntu Ports for ARM64. It avoids permanently rewriting `/etc/apt` source configuration. Run as a normal user and let the script request sudo only when needed.

## 6. Python environment

- location: `<release>/.venv`;
- Python minimum: 3.10;
- exact runtime pins: `requirements.txt`;
- developer/test pins: `requirements-dev.txt`;
- application runs directly from packaged source, not an editable install;
- launcher/helper paths set `PYTHONDONTWRITEBYTECODE=1`;
- environment fingerprint allows fast repeat launch.

## 7. Owner-local files

Default paths:

```text
~/.config/Patent_Braker/settings.json
~/.local/share/Patent_Braker/sessions/*.json
~/.local/share/Patent_Braker/logs/
~/.local/share/Patent_Braker/runtime.json
~/.local/share/Patent_Braker/patent_braker.lock
```

XDG variables can change the bases.

## 8. Lifecycle and single instance

Startup acquires an exclusive lock. A second launch validates and opens the existing instance instead of starting a conflicting server. Stop via in-app Exit or `Ctrl+C`; closing the tab alone does not stop the process. Normal shutdown closes server/jobs, removes runtime metadata, and releases the lock.

## 9. Browser opening

The launcher tries standard Ubuntu open mechanisms. If no browser opens, copy the complete printed localhost bootstrap URL into a browser on the same machine. The initial URL exchanges its token for a cookie and redirects to a clean URL; do not share it.

## 10. Verification

```bash
./verify_installation.sh
./verify_installation.sh --ui
./verify_installation.sh --api
./verify_installation.sh --all
./verify_installation.sh --diagnostics
```

Only `--api` sends a small live OpenAI request. Local/UI checks should not transmit patent claims.

## 11. Repair

Use `--repair` after import/package corruption, Python changes, stale fingerprint, or failed `pip check`. It rebuilds `.venv` while preserving key, sessions, settings, and exports.

## 12. Recent-project cleanup

Stop the app first for a guaranteed empty next launch:

```bash
./clear_recent_projects.sh --dry-run
./clear_recent_projects.sh --yes
```

Projects live outside the release folder, so a new download cannot remove them automatically.

## 13. Desktop shortcut

Run the helper only after placing the folder at its final path. If the folder moves, rerun the helper.

## 14. Customer-pilot deployment

1. Provision approved Ubuntu user/device or VM.
2. Confirm disk encryption and patches.
3. Verify archive checksum.
4. Extract cleanly.
5. Configure scoped API key.
6. Run `--all`.
7. Run offline demo acceptance.
8. Run synthetic live-claim acceptance.
9. Run one approved public patent.
10. Confirm backup, retention, support, and incident contacts.
11. Train users on boundaries.
12. Record version and acceptance evidence.

## 15. Unsupported exposure

Do not expose the localhost service through reverse proxy, port forwarding, tunnel, or 0.0.0.0 container binding without a separate security architecture. Do not run the whole application as root or place it in a world-writable shared directory.
