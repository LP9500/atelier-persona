#!/usr/bin/env bash
set -euo pipefail

# Installation et démarrage idempotent pour un pod RunPod (template PyTorch).
# - Les programmes (atelier-persona, ComfyUI) et les logs tournent sur le disque local rapide (/opt, /tmp)
#   pour éviter les limitations POSIX d'un Global Volume (souvent monté sur /workspace ou /workspace-global).
# - Les données persistantes (models/, datasets/, output/) sont stockées automatiquement sur
#   /workspace-global (s'il existe) ou /workspace, puis reliées par liens symboliques vers ComfyUI.
# - Le panneau web (port 8080) démarre EN PREMIER afin de répondre en quelques secondes pendant
#   le téléchargement des modèles.
# Exige PANEL_PASSWORD car le port proxy 8080 de RunPod est accessible publiquement.

if [[ $# -eq 0 ]]; then
  PROFILES=("image")
else
  PROFILES=("$@")
fi

APP_DIR="${APP_DIR:-/opt}"
COMFY_DIR="${COMFY_DIR:-${APP_DIR}/ComfyUI}"
LOG_DIR="${LOG_DIR:-/tmp/atelier-logs}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ -z "${PANEL_PASSWORD:-}" ]]; then
  echo "ERREUR : définissez PANEL_PASSWORD avant de lancer ce script !" >&2
  echo "Exemple : PANEL_PASSWORD='un-mot-de-passe-long' ./scripts/runpod_setup.sh image edit" >&2
  exit 1
fi

mkdir -p "$APP_DIR" "$LOG_DIR"

# Détection du stockage persistant (Global Volume monté sur /workspace-global ou /workspace)
if [[ -d "/workspace-global" && -w "/workspace-global" ]]; then
  PERSIST_DIR="/workspace-global"
elif [[ -d "/workspace" && -w "/workspace" ]]; then
  PERSIST_DIR="/workspace"
else
  PERSIST_DIR="$COMFY_DIR"
fi

MODELS_TARGET="$COMFY_DIR"
if [[ "$PERSIST_DIR" != "$COMFY_DIR" ]]; then
  MODELS_TARGET="$PERSIST_DIR"
fi

echo "=== Atelier Persona v2 — démarrage RunPod ==="
echo "Programmes : ${REPO_ROOT} | ComfyUI : ${COMFY_DIR}"
echo "Persistant : ${PERSIST_DIR} | Logs : ${LOG_DIR}"
echo "Profils    : ${PROFILES[*]}"

# 1. Installer et démarrer le panneau web EN PREMIER (répond en ~15 s sur le port 8080)
echo "[1/5] Installation des dépendances du panneau..."
pip install --no-input -q -r "${REPO_ROOT}/panel/requirements.txt"

pkill -f "uvicorn server:app" 2>/dev/null || true
(
  cd "${REPO_ROOT}/panel"
  COMFY_URL="http://127.0.0.1:8188" \
  PANEL_HOST="0.0.0.0" \
  PANEL_PORT="8080" \
  PANEL_PASSWORD="${PANEL_PASSWORD}" \
  AI_TOOLKIT_DIR="/opt/ai-toolkit" \
  ATELIER_DATASETS_DIR="${PERSIST_DIR}/datasets" \
  COMFY_LORAS_DIR="${MODELS_TARGET}/models/loras" \
  ATELIER_LOG_DIR="${LOG_DIR}" \
  nohup python3 -m uvicorn server:app --host 0.0.0.0 --port 8080 >"${LOG_DIR}/panel.log" 2>&1 &
  echo "Panneau démarré sur le port 8080 (PID $!, log : ${LOG_DIR}/panel.log)"
)

# 1b. Installer ai-toolkit en arrière-plan si le profil lora-train est demandé
for profile in "${PROFILES[@]}"; do
  if [[ "$profile" == "lora-train" || "$profile" == "all" || "${INSTALL_AI_TOOLKIT:-false}" == "true" ]]; then
    echo "Installation d'ostris/ai-toolkit lancée en arrière-plan (log : ${LOG_DIR}/ai-toolkit-install.log)..."
    AI_TOOLKIT_DIR="/opt/ai-toolkit" nohup bash "${REPO_ROOT}/scripts/install_ai_toolkit.sh" >"${LOG_DIR}/ai-toolkit-install.log" 2>&1 &
    break
  fi
done

# 2. Cloner (ou mettre à jour) ComfyUI sur le disque local rapide (/opt/ComfyUI)
echo "[2/5] Vérification de ComfyUI..."
if [[ ! -d "$COMFY_DIR" ]]; then
  git clone --depth 1 https://github.com/comfyanonymous/ComfyUI.git "$COMFY_DIR"
else
  echo "ComfyUI déjà présent dans ${COMFY_DIR} — mise à jour pour les nœuds Krea 2 / Qwen3-VL / Wan 2.2..."
  git -C "$COMFY_DIR" pull --ff-only || true
fi

# 3. Relier models/ et output/ vers le stockage persistant (Global Volume)
if [[ "$PERSIST_DIR" != "$COMFY_DIR" ]]; then
  echo "[3/5] Liaison du stockage persistant (${PERSIST_DIR})..."
  mkdir -p \
    "${PERSIST_DIR}/models/diffusion_models" \
    "${PERSIST_DIR}/models/text_encoders" \
    "${PERSIST_DIR}/models/vae" \
    "${PERSIST_DIR}/models/loras" \
    "${PERSIST_DIR}/datasets" \
    "${PERSIST_DIR}/output"

  for sub in diffusion_models text_encoders vae loras; do
    src="${PERSIST_DIR}/models/${sub}"
    dst="${COMFY_DIR}/models/${sub}"
    if [[ -L "$dst" && "$(readlink -f "$dst")" == "$(readlink -f "$src")" ]]; then
      echo "  [Déjà lié] models/${sub} -> ${src}"
      continue
    fi
    if [[ -d "$dst" && ! -L "$dst" ]]; then
      cp -rn "${dst}/." "${src}/" 2>/dev/null || true
      rm -rf "$dst"
    elif [[ -e "$dst" || -L "$dst" ]]; then
      rm -rf "$dst"
    fi
    ln -sfn "$src" "$dst"
    echo "  [Lien créé] models/${sub} -> ${src}"
  done

  out_src="${PERSIST_DIR}/output"
  out_dst="${COMFY_DIR}/output"
  if [[ ! ( -L "$out_dst" && "$(readlink -f "$out_dst")" == "$(readlink -f "$out_src")" ) ]]; then
    if [[ -d "$out_dst" && ! -L "$out_dst" ]]; then
      cp -rn "${out_dst}/." "${out_src}/" 2>/dev/null || true
      rm -rf "$out_dst"
    elif [[ -e "$out_dst" || -L "$out_dst" ]]; then
      rm -rf "$out_dst"
    fi
    ln -sfn "$out_src" "$out_dst"
    echo "  [Lien créé] output -> ${out_src}"
  else
    echo "  [Déjà lié] output -> ${out_src}"
  fi
else
  echo "[3/5] Pas de volume persistant externe détecté — stockage dans ${COMFY_DIR}."
fi

# 4. Installer les dépendances de ComfyUI et télécharger les modèles
echo "[4/5] Installation des dépendances Python de ComfyUI..."
pip install --no-input -q -r "${COMFY_DIR}/requirements.txt"

for profile in "${PROFILES[@]}"; do
  echo "Téléchargement des modèles (profil : ${profile} -> ${MODELS_TARGET}/models)..."
  bash "${REPO_ROOT}/scripts/download_models.sh" --profile "$profile" --comfy-dir "$MODELS_TARGET"
done

# 5. Démarrer ComfyUI et attendre qu'il réponde
echo "[5/5] Démarrage de ComfyUI (127.0.0.1:8188)..."
pkill -f "${COMFY_DIR}/main.py" 2>/dev/null || true
nohup python3 "${COMFY_DIR}/main.py" --listen 127.0.0.1 --port 8188 >"${LOG_DIR}/comfyui.log" 2>&1 &
COMFY_PID=$!
echo "ComfyUI PID : ${COMFY_PID} (log : ${LOG_DIR}/comfyui.log)"

READY=0
for _ in $(seq 1 30); do
  if curl -sf http://127.0.0.1:8188/system_stats >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 2
done

if [[ "$READY" -eq 1 ]]; then
  echo "=== ATELIER PERSONA PRÊT : ComfyUI (8188) + Panneau (8080) ==="
else
  echo "ComfyUI met plus de 60 s à répondre ; consultez ${LOG_DIR}/comfyui.log."
fi
echo "Ouvrez le port HTTP 8080 depuis l'interface RunPod (identifiant libre, mot de passe = PANEL_PASSWORD)."
echo "Pensez à sauvegarder vos LoRA finaux dans ${PERSIST_DIR}/models/loras/ et à ARRÊTER le pod dès que vous avez fini !"
