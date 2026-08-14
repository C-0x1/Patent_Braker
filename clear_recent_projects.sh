#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1

if ! command -v python3 >/dev/null 2>&1; then
  printf '[Patent Braker] ERROR: python3 is required to clear saved recent projects.\n' >&2
  exit 1
fi

exec python3 -m patent_braker.maintenance clear-projects "$@"
