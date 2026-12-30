#!/usr/bin/env bash
set -euo pipefail

# Installation et démarrage idempotent pour un pod RunPod (template PyTorch, /workspace).
# Exige PANEL_PASSWORD car le port proxy 8080 de RunPod est accessible publiquement.

PROFILE="${1:-image}"
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMFY_DIR="${COMFY_DIR:-${WORKSPACE_DIR}/ComfyUI}"
LOG_DIR="${WORKSPACE_DIR}/logs"

if [[ -z "${PANEL_PASSWORD:-}" ]]; then
  echo "ERREUR : définissez PANEL_PASSWORD avant de lancer ce script !" >&2
  echo "Exemple : PANEL_PASSWORD='un-mot-de-passe-long' ./scripts/runpod_setup.sh image" >&2
  exit 1
fi

mkdir -p "$WORKSPACE_DIR" "$LOG_DIR"

if [[ ! -d "$COMFY_DIR" ]]; then
  echo "Clonage de ComfyUI dans ${COMFY_DIR}..."
  git clone https://github.com/comfyanonymous/ComfyUI.git "$COMFY_DIR"
else
  echo "ComfyUI déjà présent dans ${COMFY_DIR}."
fi

echo "Installation des dépendances Python de ComfyUI..."
pip install --no-input -r "${COMFY_DIR}/requirements.txt"

echo "Téléchargement des modèles (profil : ${PROFILE})..."
"${REPO_ROOT}/scripts/download_models.sh" --profile "$PROFILE" --comfy-dir "$COMFY_DIR"

echo "Installation des dépendances du panneau..."
pip install --no-input -r "${REPO_ROOT}/panel/requirements.txt"

echo "Démarrage de ComfyUI (127.0.0.1:8188) et du panneau (0.0.0.0:8080)..."
nohup python3 "${COMFY_DIR}/main.py" --listen 127.0.0.1 --port 8188 >"${LOG_DIR}/comfyui.log" 2>&1 &
COMFY_PID=$!

cd "${REPO_ROOT}/panel"
COMFY_URL="http://127.0.0.1:8188" \
PANEL_HOST="0.0.0.0" \
PANEL_PORT="8080" \
PANEL_PASSWORD="${PANEL_PASSWORD}" \
nohup python3 -m uvicorn server:app --host 0.0.0.0 --port 8080 >"${LOG_DIR}/panel.log" 2>&1 &
PANEL_PID=$!

echo "ComfyUI PID : ${COMFY_PID} (log : ${LOG_DIR}/comfyui.log)"
echo "Panneau PID : ${PANEL_PID} (log : ${LOG_DIR}/panel.log)"
echo "Ouvrez le port HTTP 8080 depuis l'interface RunPod (identifiant libre, mot de passe = PANEL_PASSWORD)."
echo "Pensez à ARRÊTER le pod RunPod dès que vous avez fini pour éviter la facturation continue !"
