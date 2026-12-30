#!/usr/bin/env bash
set -euo pipefail

# Installation et démarrage idempotent pour un pod RunPod (template PyTorch, /workspace).
# Détecte automatiquement un Global Volume RunPod monté sur /workspace-global (100 Go gratuits)
# pour stocker les modèles/datasets/LoRA tout en gardant ComfyUI et les logs sur /workspace.
# Exige PANEL_PASSWORD car le port proxy 8080 de RunPod est accessible publiquement.

if [[ $# -eq 0 ]]; then
  PROFILES=("image")
else
  PROFILES=("$@")
fi

WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
GLOBAL_VOLUME_DIR="${GLOBAL_VOLUME_DIR:-/workspace-global}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMFY_DIR="${COMFY_DIR:-${WORKSPACE_DIR}/ComfyUI}"
LOG_DIR="${WORKSPACE_DIR}/logs"

if [[ -z "${PANEL_PASSWORD:-}" ]]; then
  echo "ERREUR : définissez PANEL_PASSWORD avant de lancer ce script !" >&2
  echo "Exemple : PANEL_PASSWORD='un-mot-de-passe-long' ./scripts/runpod_setup.sh image edit" >&2
  exit 1
fi

mkdir -p "$WORKSPACE_DIR" "$LOG_DIR"

if [[ ! -d "$COMFY_DIR" ]]; then
  echo "Clonage de ComfyUI dans ${COMFY_DIR}..."
  git clone https://github.com/comfyanonymous/ComfyUI.git "$COMFY_DIR"
else
  echo "ComfyUI déjà présent dans ${COMFY_DIR}."
fi

MODELS_TARGET="$COMFY_DIR"
if [[ -d "$GLOBAL_VOLUME_DIR" && -w "$GLOBAL_VOLUME_DIR" ]]; then
  echo "Global Volume détecté dans ${GLOBAL_VOLUME_DIR} — stockage persistant des modèles activé."
  mkdir -p \
    "${GLOBAL_VOLUME_DIR}/models/diffusion_models" \
    "${GLOBAL_VOLUME_DIR}/models/text_encoders" \
    "${GLOBAL_VOLUME_DIR}/models/vae" \
    "${GLOBAL_VOLUME_DIR}/models/loras" \
    "${GLOBAL_VOLUME_DIR}/datasets"

  for sub in diffusion_models text_encoders vae loras; do
    src="${GLOBAL_VOLUME_DIR}/models/${sub}"
    dst="${COMFY_DIR}/models/${sub}"
    if [[ -L "$dst" && "$(readlink -f "$dst")" == "$(readlink -f "$src")" ]]; then
      echo "  [Déjà lié] models/${sub} -> ${src}"
      continue
    fi
    if [[ -d "$dst" && ! -L "$dst" ]]; then
      # Préserve d'éventuels fichiers déjà présents dans ComfyUI avant le lien symbolique
      cp -rn "${dst}/." "${src}/" 2>/dev/null || true
      rm -rf "$dst"
    elif [[ -e "$dst" || -L "$dst" ]]; then
      rm -rf "$dst"
    fi
    ln -sfn "$src" "$dst"
    echo "  [Lien créé] models/${sub} -> ${src}"
  done

  MODELS_TARGET="$GLOBAL_VOLUME_DIR"
else
  echo "Aucun Global Volume détecté sur ${GLOBAL_VOLUME_DIR} — modèles stockés dans ${COMFY_DIR}."
fi

echo "Installation des dépendances Python de ComfyUI..."
pip install --no-input -r "${COMFY_DIR}/requirements.txt"

for profile in "${PROFILES[@]}"; do
  echo "Téléchargement des modèles (profil : ${profile} -> ${MODELS_TARGET}/models)..."
  "${REPO_ROOT}/scripts/download_models.sh" --profile "$profile" --comfy-dir "$MODELS_TARGET"
done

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
if [[ "$MODELS_TARGET" == "$GLOBAL_VOLUME_DIR" ]]; then
  echo "Stockage modèles : Global Volume (${GLOBAL_VOLUME_DIR}/models) lié à ${COMFY_DIR}/models"
  echo "Pensez à sauvegarder vos LoRA finaux dans ${GLOBAL_VOLUME_DIR}/models/loras/ et vos datasets dans ${GLOBAL_VOLUME_DIR}/datasets/"
fi
echo "Ouvrez le port HTTP 8080 depuis l'interface RunPod (identifiant libre, mot de passe = PANEL_PASSWORD)."
echo "Pensez à ARRÊTER le pod RunPod dès que vous avez fini pour éviter la facturation continue !"
