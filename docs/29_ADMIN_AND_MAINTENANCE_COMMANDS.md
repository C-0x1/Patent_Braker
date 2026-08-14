# Administrator and Maintenance Command Reference

Run commands from the extracted `Patent_Braker` folder unless noted otherwise.

## Standard launch

```bash
chmod +x *.sh
chmod 600 OpenAI_API_Key
./run_patent_braker.sh
```

Keep the terminal open. Press `Ctrl+C` to stop if the in-app Exit action is unavailable.

## Version and help

```bash
./run_patent_braker.sh --version
./run_patent_braker.sh --help
```

Expected version for this documentation: `Patent Braker 5.2.0`.

## Optional clean Recent-project start

```bash
# Preview only
./clear_recent_projects.sh --dry-run

# Interactive typed confirmation
./clear_recent_projects.sh

# Noninteractive confirmed deletion
./clear_recent_projects.sh --yes

# Equivalent launcher action
./run_patent_braker.sh --clear-projects
```

Stop Patent Braker first. The cleanup is limited to regular direct-child JSON files in the dedicated sessions directory.

## Repair private Python environment

```bash
./run_patent_braker.sh --repair
```

This rebuilds/revalidates `.venv`; it should not delete the API key, settings, or project sessions.

## Verification

```bash
# Local deterministic installation/package/runtime checks
./verify_installation.sh

# Expanded UI/source contract checks
./verify_installation.sh --ui

# Small live OpenAI account/network/model check
./verify_installation.sh --api

# Local + UI + API sequence
./verify_installation.sh --all

# Privacy-filtered diagnostics
./verify_installation.sh --diagnostics
```

The API check sends a small provider request. Normal local/UI checks should not send a patent claim.

## Desktop shortcut

```bash
./create_desktop_shortcut.sh
```

Review the generated shortcut path and desktop-environment trust prompt.

## API-key maintenance

```bash
nano OpenAI_API_Key
chmod 600 OpenAI_API_Key
```

The file must contain only one value beginning with `sk-`; no label, equals sign, spaces, or extra line. Do not email or include it in diagnostics.

## Inspect local data paths

```bash
printf 'Config: %s\n' "${XDG_CONFIG_HOME:-$HOME/.config}/Patent_Braker"
printf 'Data:   %s\n' "${XDG_DATA_HOME:-$HOME/.local/share}/Patent_Braker"
printf 'Cases:  %s\n' "${XDG_DATA_HOME:-$HOME/.local/share}/Patent_Braker/sessions"
```

## Back up owner-local projects

```bash
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
tar -C "$DATA_HOME" -czf "$HOME/Patent_Braker_projects_$STAMP.tar.gz" Patent_Braker/sessions
chmod 600 "$HOME/Patent_Braker_projects_$STAMP.tar.gz"
```

Verify the archive:

```bash
tar -tzf "$HOME/Patent_Braker_projects_$STAMP.tar.gz"
sha256sum "$HOME/Patent_Braker_projects_$STAMP.tar.gz"
```

## Restore projects

Stop the application, back up the current sessions directory, and then restore only trusted JSON project files. A conservative method:

```bash
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
mkdir -p "$DATA_HOME/Patent_Braker/sessions"
chmod 700 "$DATA_HOME/Patent_Braker" "$DATA_HOME/Patent_Braker/sessions"
tar -xzf /path/to/trusted-backup.tar.gz -C "$DATA_HOME"
find "$DATA_HOME/Patent_Braker/sessions" -maxdepth 1 -type f -name '*.json' -exec chmod 600 {} +
```

## Inspect process and listening socket

```bash
ps -ef | grep '[p]atent_braker'
ss -ltnp | grep '127.0.0.1'
```

The service should bind only to loopback, not `0.0.0.0` or a LAN address.

## Stop a stale process

Prefer `Ctrl+C` in the original terminal. If unavailable, identify the exact process first:

```bash
ps -ef | grep '[p]atent_braker'
```

Then send a normal termination signal to the confirmed PID:

```bash
kill <PID>
```

Do not use broad `pkill -9` commands as a first response.

## Clean rebuild from a fresh release archive

1. Stop the old service.
2. Rename the old extracted application folder.
3. Extract the new release into a new `Patent_Braker` folder.
4. Copy only the API-key text.
5. Do not copy `.venv` or source files.
6. Run `--version`, then `--all`.
7. Existing Recent projects will still appear because they are stored in the XDG data directory; clear them only if desired.

## Log and diagnostic handling

Logs and diagnostics can contain paths, error categories, and environment metadata. They are designed not to contain claims or API keys, but review before sharing. Never attach `OpenAI_API_Key` or an unredacted full home-directory listing.
