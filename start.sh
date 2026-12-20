#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ -z "${AXXX_PASSWORD:-}" ]]; then read -rsp "Workspace password (12+ characters): " AXXX_PASSWORD; echo; export AXXX_PASSWORD; fi
exec .venv/bin/python app.py
