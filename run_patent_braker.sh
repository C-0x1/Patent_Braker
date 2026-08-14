#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
export PATENT_BRAKER_ROOT="$ROOT"
export PYTHONUNBUFFERED=1
export PYTHONDONTWRITEBYTECODE=1

APP_NAME="Patent Braker"
APP_VERSION="5.2.0"
TOTAL_STAGES=6
CURRENT_STAGE=0
CURRENT_TITLE="startup"
START_EPOCH="$(date +%s)"
MODE="${1:-}"
NO_OPEN=0
TEMP_APT_SOURCE=""
APT_SOURCE_MODE="configured Ubuntu sources"

cleanup() {
  [[ -z "$TEMP_APT_SOURCE" ]] || rm -f "$TEMP_APT_SOURCE"
}
trap cleanup EXIT

elapsed_seconds() { printf '%s' "$(( $(date +%s) - START_EPOCH ))"; }
human_duration() {
  local total="${1:-0}" minutes seconds
  (( total < 0 )) && total=0
  minutes=$((total / 60)); seconds=$((total % 60))
  if (( minutes > 0 )); then printf '%dm %02ds' "$minutes" "$seconds"; else printf '%ds' "$seconds"; fi
}
clock_after() { date -d "+${1:-0} seconds" '+%I:%M:%S %p %Z' 2>/dev/null || printf 'unknown'; }
log() { printf '\n[%s] %s\n' "$APP_NAME" "$*"; }
verbose() { printf '[%s]   %s\n' "$APP_NAME" "$*"; }
fail() {
  trap - ERR
  local message="$*"
  printf '\n[%s] ERROR during stage %s/%s — %s\n' "$APP_NAME" "$CURRENT_STAGE" "$TOTAL_STAGES" "$CURRENT_TITLE" >&2
  printf '[%s] %s\n' "$APP_NAME" "$message" >&2
  printf '[%s] Elapsed: %s. Nothing continues in the background.\n' "$APP_NAME" "$(human_duration "$(elapsed_seconds)")" >&2
  printf '[%s] Recovery: correct the message above, then run ./run_patent_braker.sh --repair.\n' "$APP_NAME" >&2
  exit 1
}
trap 'status=$?; if (( status != 0 )); then fail "A command exited with status $status. Review the visible output immediately above this message."; fi' ERR

stage() {
  CURRENT_STAGE=$((CURRENT_STAGE + 1)); CURRENT_TITLE="$1"
  local typical="$2" purpose="$3"
  printf '\n[%s] ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n' "$APP_NAME"
  printf '[%s] Stage %s/%s — %s\n' "$APP_NAME" "$CURRENT_STAGE" "$TOTAL_STAGES" "$CURRENT_TITLE"
  printf '[%s] Typical stage time: %s\n' "$APP_NAME" "$typical"
  printf '[%s] Purpose: %s\n' "$APP_NAME" "$purpose"
  printf '[%s] Total elapsed: %s\n' "$APP_NAME" "$(human_duration "$(elapsed_seconds)")"
}
stage_done() { verbose "Completed $CURRENT_TITLE. Total elapsed: $(human_duration "$(elapsed_seconds)")."; }

usage() {
  cat <<'EOF'
Patent Braker launcher

Usage:
  ./run_patent_braker.sh                 Install/verify prerequisites, start the private local service, and open the default browser
  ./run_patent_braker.sh --no-open       Start without opening a browser; print the private local URL
  ./run_patent_braker.sh --repair        Rebuild only the private .venv, then start normally
  ./run_patent_braker.sh --prepare-only  Install and verify without starting the application
  ./run_patent_braker.sh --verify        Run deterministic release, parser, privacy, and local-service checks
  ./run_patent_braker.sh --verify-ui     Also run JavaScript/UI contract checks
  ./run_patent_braker.sh --verify-api    Run local checks plus one small live OpenAI request
  ./run_patent_braker.sh --verify-all    Run local, UI, and live OpenAI checks
  ./run_patent_braker.sh --diagnostics   Run local checks and write a privacy-safe diagnostics report
  ./run_patent_braker.sh --clear-projects  Remove only owner-local saved recent projects, then exit
  ./run_patent_braker.sh --version       Print the version
  ./run_patent_braker.sh --help          Show this help

The application uses your normal web browser and a private service bound only to 127.0.0.1.
It does not use Qt, Qt WebEngine, an embedded Chromium process, GPU acceleration, EGL, or Vulkan.
Keep the launching Terminal open while using the application. Ctrl+C stops it safely.
EOF
}

case "$MODE" in
  --help|-h) usage; exit 0 ;;
  --version) printf '%s %s\n' "$APP_NAME" "$APP_VERSION"; exit 0 ;;
  --clear-projects) exec "$ROOT/clear_recent_projects.sh" --yes ;;
  --no-open) NO_OPEN=1 ;;
  ""|--repair|--prepare-only|--verify|--verify-ui|--verify-api|--verify-all|--diagnostics) ;;
  *) usage >&2; exit 2 ;;
esac

VENV="$ROOT/.venv"
REQ_HASH="$(sha256sum requirements.txt pyproject.toml | sha256sum | awk '{print $1}')"
PYTHON_MARKER="$VENV/.requirements_${REQ_HASH}"
if [[ -x "$VENV/bin/python" && -f "$PYTHON_MARKER" && "$MODE" != "--repair" ]]; then
  ESTIMATE_MIN=5; ESTIMATE_MAX=30; ESTIMATE_KIND="repeat launch"
else
  ESTIMATE_MIN=60; ESTIMATE_MAX=720; ESTIMATE_KIND="first install or repair"
fi
if [[ "$MODE" == --verify-api || "$MODE" == --verify-all ]]; then ESTIMATE_MAX=$((ESTIMATE_MAX + 180)); fi

log "Starting $APP_NAME $APP_VERSION."
verbose "Architecture: normal-browser UI + private localhost service; no embedded browser or graphics probe."
verbose "Estimated total for this $ESTIMATE_KIND: $(human_duration "$ESTIMATE_MIN")–$(human_duration "$ESTIMATE_MAX")."
verbose "Estimated finish window: $(clock_after "$ESTIMATE_MIN") to $(clock_after "$ESTIMATE_MAX")."
verbose "Package and verification output remains visible. Every noninteractive internal check has a timeout or an explicit failure message."

stage "System compatibility" "1–5 seconds" "Confirming Ubuntu, processor architecture, writable project files, and a supported Python baseline."
[[ -f /etc/os-release ]] || fail "This automatic launcher requires Ubuntu; /etc/os-release was not found."
# shellcheck disable=SC1091
source /etc/os-release
if [[ "${ID:-}" != "ubuntu" && "${ID_LIKE:-}" != *"ubuntu"* ]]; then
  fail "The automatic package installer targets Ubuntu. Detected: ${PRETTY_NAME:-unknown Linux}."
fi
ARCH="$(dpkg --print-architecture 2>/dev/null || uname -m)"
verbose "Detected ${PRETTY_NAME:-Ubuntu}; architecture $ARCH."
if [[ "${EUID:-$(id -u)}" -eq 0 && "$MODE" != "--prepare-only" && "$MODE" != "--verify" && "$MODE" != "--verify-ui" && "$MODE" != "--diagnostics" ]]; then
  fail "Run Patent Braker as your normal desktop user, not root. The launcher requests sudo only for missing Ubuntu packages."
fi
[[ -w "$ROOT" ]] || fail "The project folder is not writable by the current user: $ROOT"
chmod 600 "$ROOT/OpenAI_API_Key" 2>/dev/null || true
stage_done

run_as_root() {
  if [[ "${EUID:-$(id -u)}" -eq 0 ]]; then "$@"; else
    command -v sudo >/dev/null 2>&1 || fail "sudo is required to install missing Ubuntu packages."
    sudo "$@"
  fi
}

APT_OPTS=(
  -o Acquire::Retries=4
  -o Acquire::http::Timeout=20
  -o Acquire::https::Timeout=20
  -o Acquire::ForceIPv4=true
  -o Dpkg::Use-Pty=0
)
ACTIVE_APT_OPTS=()

create_temporary_official_source() {
  local codename="${VERSION_CODENAME:-${UBUNTU_CODENAME:-}}" mirror security
  [[ -n "$codename" ]] || fail "Could not determine the Ubuntu release codename for package-mirror fallback."
  TEMP_APT_SOURCE="$(mktemp /tmp/patent-braker-apt.XXXXXX.list)"
  case "$ARCH" in
    arm64|armhf|ppc64el|s390x|riscv64)
      mirror="https://ports.ubuntu.com/ubuntu-ports"; security="$mirror" ;;
    *)
      mirror="https://archive.ubuntu.com/ubuntu"; security="https://security.ubuntu.com/ubuntu" ;;
  esac
  cat > "$TEMP_APT_SOURCE" <<SOURCE
deb $mirror $codename main restricted universe multiverse
deb $mirror ${codename}-updates main restricted universe multiverse
deb $mirror ${codename}-backports main restricted universe multiverse
deb $security ${codename}-security main restricted universe multiverse
SOURCE
  ACTIVE_APT_OPTS=(
    -o "Dir::Etc::sourcelist=$TEMP_APT_SOURCE"
    -o "Dir::Etc::sourceparts=-"
    -o APT::Get::List-Cleanup=0
  )
  APT_SOURCE_MODE="temporary official HTTPS source ($mirror); existing system source files were not changed"
  verbose "Using $APT_SOURCE_MODE."
}

apt_update_checked() {
  local output status=0
  output="$(mktemp)"
  set +e
  run_as_root apt-get "${APT_OPTS[@]}" "${ACTIVE_APT_OPTS[@]}" update 2>&1 | tee "$output"
  status=${PIPESTATUS[0]}
  set -e
  if (( status != 0 )) || grep -Eq '^(W: Failed to fetch|E: Failed to fetch)|Unable to connect|connection timed out|Could not connect' "$output"; then
    if [[ -z "$TEMP_APT_SOURCE" ]]; then
      verbose "The configured mirror was incomplete or unreachable. Retrying through an official HTTPS source without modifying /etc/apt."
      create_temporary_official_source
      run_as_root apt-get "${APT_OPTS[@]}" "${ACTIVE_APT_OPTS[@]}" update || { rm -f "$output"; fail "Ubuntu mirrors remain unreachable. Check internet, VPN, proxy, firewall, and DNS settings."; }
    else
      rm -f "$output"; fail "Ubuntu mirrors remain unreachable. Check internet, VPN, proxy, firewall, and DNS settings."
    fi
  fi
  rm -f "$output"
}

stage "Ubuntu prerequisites" "repeat: under 3 seconds · first run: 30 seconds–5 minutes" "Installing only Python, virtual-environment support, certificates, and the browser-opening helper when they are missing."
PREREQUISITES=(python3 python3-venv python3-pip ca-certificates xdg-utils)
MISSING=()
for package in "${PREREQUISITES[@]}"; do
  if ! dpkg-query -W -f='${Status}' "$package" 2>/dev/null | grep -q 'install ok installed'; then MISSING+=("$package"); fi
done
if (( ${#MISSING[@]} > 0 )); then
  verbose "Missing Ubuntu packages: ${MISSING[*]}. A sudo password may be requested."
  apt_update_checked
  run_as_root env DEBIAN_FRONTEND=noninteractive apt-get "${APT_OPTS[@]}" "${ACTIVE_APT_OPTS[@]}" install -y --fix-missing "${MISSING[@]}"
else
  verbose "All five Ubuntu prerequisites are already installed; apt was not run."
fi
stage_done

stage "Private Python environment" "$([[ -f "$PYTHON_MARKER" && "$MODE" != "--repair" ]] && echo '2–15 seconds' || echo 'first run: 30 seconds–8 minutes')" "Creating or repairing .venv and installing the exact, compact Python dependency set."
command -v python3 >/dev/null 2>&1 || fail "python3 was not installed successfully."
python3 - <<'PY' || fail "Python 3.10 or newer is required."
import sys
raise SystemExit(0 if sys.version_info >= (3, 10) else 1)
PY
if [[ "$MODE" == "--repair" ]]; then
  verbose "Removing only $VENV. API key, settings, sessions, and exports are preserved."
  rm -rf "$VENV"
fi
if [[ ! -x "$VENV/bin/python" ]]; then
  verbose "Creating the isolated virtual environment."
  python3 -m venv "$VENV"
fi
if [[ ! -f "$PYTHON_MARKER" ]]; then
  verbose "Installing pinned installer tools and runtime packages. Download output remains visible."
  if ! "$VENV/bin/python" -m pip install --disable-pip-version-check --upgrade "pip==26.2" "setuptools==83.0.0" "wheel==0.47.0"; then
    verbose "The preferred installer-tool versions were unavailable from the configured Python index. Retrying with a compatible bounded toolchain; runtime application versions remain exactly pinned."
    "$VENV/bin/python" -m pip install --disable-pip-version-check --upgrade "pip>=25.1,<27" "setuptools>=78,<84" "wheel>=0.45,<0.48"
  fi
  "$VENV/bin/python" -m pip install --disable-pip-version-check --requirement "$ROOT/requirements.txt"
  # Patent Braker runs directly from this immutable release folder. Avoiding an
  # editable self-install prevents setuptools from writing egg-info/build
  # metadata into the customer-visible application tree.
  "$VENV/bin/python" -m pip check
  rm -f "$VENV"/.requirements_*
  touch "$PYTHON_MARKER"
else
  verbose "The installed dependency fingerprint matches this release; no Python downloads were needed."
fi
stage_done

stage "Runtime preflight" "2–20 seconds" "Importing every runtime dependency and starting a bounded private localhost service smoke test—without Qt, WebEngine, GPU, or display access."
if ! timeout 30s "$VENV/bin/python" - <<'PY'
import json
import threading
import urllib.request

import bs4, httpx, openai, pydantic  # noqa: F401
from patent_braker.constants import APP_VERSION
from patent_braker.web_server import create_server

server, url = create_server()
thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
thread.start()
try:
    port = server.server_address[1]
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=5) as response:
        payload = json.loads(response.read().decode("utf-8"))
    assert payload == {"ok": True, "version": APP_VERSION}
finally:
    server.shutdown(); server.server_close(); server.context.jobs.shutdown(); thread.join(timeout=3)
print("[Patent Braker]   Runtime imports and private localhost service passed.")
PY
then
  fail "The runtime preflight did not complete within 30 seconds or returned an error."
fi
stage_done

stage "Requested verification" "local: 3–25 seconds · live API: usually 5–45 seconds" "Running the selected manifest, parser, security, UI, diagnostics, or OpenAI connectivity checks."
case "$MODE" in
  --verify)
    "$VENV/bin/python" -m patent_braker.verify ;;
  --verify-ui)
    "$VENV/bin/python" -m patent_braker.verify --ui ;;
  --verify-api)
    "$VENV/bin/python" -m patent_braker.verify --api ;;
  --verify-all)
    "$VENV/bin/python" -m patent_braker.verify --ui --api ;;
  --diagnostics)
    "$VENV/bin/python" -m patent_braker.verify --ui --diagnostics ;;
  *)
    verbose "No extended verification mode was requested. Use ./verify_installation.sh --all for the complete local/UI/API sequence." ;;
esac
stage_done

stage "Opening Patent Braker" "1–5 seconds" "Starting the 127.0.0.1-only service and opening its authenticated URL in your normal Ubuntu browser."
if [[ "$MODE" == "--prepare-only" || "$MODE" == "--verify" || "$MODE" == "--verify-ui" || "$MODE" == "--verify-api" || "$MODE" == "--verify-all" || "$MODE" == "--diagnostics" ]]; then
  verbose "Requested command completed; the application was not started."
  stage_done
  log "Completed successfully in $(human_duration "$(elapsed_seconds)")."
  exit 0
fi
if [[ -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" ]]; then
  NO_OPEN=1
  verbose "No desktop display variable was detected. The service will start and print a URL instead of attempting to open a browser."
fi
stage_done
log "Starting $APP_NAME $APP_VERSION after $(human_duration "$(elapsed_seconds)"). Keep this Terminal open."
verbose "Expected page-open time: 1–5 seconds. If the browser does not open, copy the private URL printed below."
verbose "Press Ctrl+C here, or use Exit in the application, to stop the local service."
if (( NO_OPEN )); then
  exec "$VENV/bin/python" -m patent_braker --no-open --print-url
else
  exec "$VENV/bin/python" -m patent_braker
fi
