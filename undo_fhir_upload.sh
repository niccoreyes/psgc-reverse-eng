#!/usr/bin/env bash
# Thin wrapper; see psgc_upload.py --help. Example:
#   ./undo_fhir_upload.sh --target staging
set -euo pipefail
cd "$(dirname "$0")"
[ -f .venv/bin/activate ] && source .venv/bin/activate
exec python3 psgc_upload.py undo "$@"
