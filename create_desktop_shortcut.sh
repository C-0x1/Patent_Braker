#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DESKTOP_FILE="$HOME/.local/share/applications/patent-braker.desktop"
mkdir -p "$(dirname "$DESKTOP_FILE")"
cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Type=Application
Name=Patent Braker
Comment=Patent Claim Design-Around Workbench
Exec="$ROOT/run_patent_braker.sh"
TryExec="$ROOT/run_patent_braker.sh"
Path=$ROOT
Terminal=true
Icon=$ROOT/assets/patent_braker.svg
Categories=Development;Office;Engineering;
StartupNotify=true
EOF
chmod +x "$DESKTOP_FILE"
printf 'Desktop launcher created at %s\n' "$DESKTOP_FILE"
printf 'Patent Braker should now appear in the Ubuntu application menu.\n'
