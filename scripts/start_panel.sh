#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PANEL_DIR="${REPO_ROOT}/panel"

export COMFY_URL="${COMFY_URL:-http://127.0.0.1:8188}"
export PANEL_HOST="${PANEL_HOST:-127.0.0.1}"
export PANEL_PORT="${PANEL_PORT:-8080}"

if [[ -x "${PANEL_DIR}/.venv/bin/uvicorn" ]]; then
  UVICORN="${PANEL_DIR}/.venv/bin/uvicorn"
else
  UVICORN="uvicorn"
fi

echo "Démarrage d'Atelier Persona sur http://${PANEL_HOST}:${PANEL_PORT} (ComfyUI : ${COMFY_URL})"
exec "$UVICORN" server:app --app-dir "$PANEL_DIR" --host "$PANEL_HOST" --port "$PANEL_PORT"
