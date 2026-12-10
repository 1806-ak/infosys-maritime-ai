#!/bin/sh
set -eu
mkdir -p "${PERSIST_DIR:-/app/data}"
export APP_KIND="${APP_KIND:-Freight}"
export ENABLE_CPU_LLM="${ENABLE_CPU_LLM:-0}"
export COPILOT_GENERAL_PROVIDER="${COPILOT_GENERAL_PROVIDER:-local}"
exec python -m uvicorn integrated_m3_entry:app --host 0.0.0.0 --port 8000 --workers 1
