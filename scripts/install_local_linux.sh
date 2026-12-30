#!/usr/bin/env bash
set -euo pipefail

# Installation locale (Linux + NVIDIA CUDA) de ComfyUI et du panneau Atelier Persona.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMFY_DIR="${1:-${REPO_ROOT}/ComfyUI}"

if [[ ! -d "$COMFY_DIR" ]]; then
  echo "Clonage de ComfyUI dans ${COMFY_DIR}..."
  git clone https://github.com/comfyanonymous/ComfyUI.git "$COMFY_DIR"
else
  echo "ComfyUI existe déjà dans ${COMFY_DIR}."
fi

if [[ ! -d "${COMFY_DIR}/.venv" ]]; then
  python3 -m venv "${COMFY_DIR}/.venv"
fi

echo "Installation de PyTorch CUDA et des dépendances ComfyUI..."
"${COMFY_DIR}/.venv/bin/pip" install --upgrade pip
"${COMFY_DIR}/.venv/bin/pip" install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
"${COMFY_DIR}/.venv/bin/pip" install -r "${COMFY_DIR}/requirements.txt"

echo "Installation du panneau Atelier Persona..."
if [[ ! -d "${REPO_ROOT}/panel/.venv" ]]; then
  python3 -m venv "${REPO_ROOT}/panel/.venv"
fi
"${REPO_ROOT}/panel/.venv/bin/pip" install --upgrade pip
"${REPO_ROOT}/panel/.venv/bin/pip" install -r "${REPO_ROOT}/panel/requirements.txt"

echo ""
echo "Installation terminée !"
echo "1. Téléchargez les modèles : ./scripts/download_models.sh --profile image --comfy-dir \"${COMFY_DIR}\""
echo "2. Lancez ComfyUI          : \"${COMFY_DIR}/.venv/bin/python\" \"${COMFY_DIR}/main.py\" --listen 127.0.0.1 --port 8188"
echo "3. Lancez le panneau       : ./scripts/start_panel.sh"
