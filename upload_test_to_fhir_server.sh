#!/usr/bin/env bash
# Thin wrapper; see psgc_upload.py --help. Example:
#   ./upload_test_to_fhir_server.sh --release dist/3Q-2026
set -euo pipefail
cd "$(dirname "$0")"
[ -f .venv/bin/activate ] && source .venv/bin/activate
exec python3 psgc_upload.py upload --target staging "$@"
