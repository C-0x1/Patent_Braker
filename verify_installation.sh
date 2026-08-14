#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
case "${1:-}" in
  "") exec "$ROOT/run_patent_braker.sh" --verify ;;
  --ui|--browser) exec "$ROOT/run_patent_braker.sh" --verify-ui ;;
  --api) exec "$ROOT/run_patent_braker.sh" --verify-api ;;
  --all) exec "$ROOT/run_patent_braker.sh" --verify-all ;;
  --diagnostics) exec "$ROOT/run_patent_braker.sh" --diagnostics ;;
  *) printf 'Usage: %s [--ui|--browser|--api|--all|--diagnostics]\n' "$0" >&2; exit 2 ;;
esac
