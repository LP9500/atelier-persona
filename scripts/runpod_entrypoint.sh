#!/usr/bin/env bash
set -euo pipefail

# Point d'entrée Docker pour le template RunPod Atelier Persona v2.
# Variables d'environnement prises en charge :
#   PANEL_PASSWORD : mot de passe HTTP Basic du panneau (généré automatiquement si absent)
#   PROFILES       : profils de modèles à télécharger au démarrage (défaut : "image edit" ; "none" pour ignorer)
#   HF_TOKEN       : optionnel (requis uniquement pour l'entraînement LoRA Krea 2)
#   AUTO_UPDATE_COMFY : "true" pour exécuter git pull sur ComfyUI au démarrage (défaut : "false")

COMFY_DIR="${COMFY_DIR:-/opt/ComfyUI}"
REPO_ROOT="${REPO_ROOT:-/opt/atelier-persona}"
LOG_DIR="${LOG_DIR:-/tmp/atelier-logs}"
PROFILES_RAW="${PROFILES:-image edit}"
AUTO_UPDATE_COMFY="${AUTO_UPDATE_COMFY:-false}"

mkdir -p "$LOG_DIR"

# 1. Configurer SSH si RunPod fournit PUBLIC_KEY (pour le Web Terminal / SSH)
if [[ -n "${PUBLIC_KEY:-}" ]]; then
  mkdir -p /root/.ssh
  chmod 700 /root/.ssh
  if ! grep -qxF "$PUBLIC_KEY" /root/.ssh/authorized_keys 2>/dev/null; then
    echo "$PUBLIC_KEY" >> /root/.ssh/authorized_keys
  fi
  chmod 600 /root/.ssh/authorized_keys
  if [[ -x /usr/sbin/sshd ]]; then
    mkdir -p /run/sshd
    /usr/sbin/sshd || true
  fi
fi

# 2. Sécuriser le mot de passe du panneau (port 8080 exposé publiquement sur RunPod)
if [[ -z "${PANEL_PASSWORD:-}" ]]; then
  PANEL_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(14))')"
  export PANEL_PASSWORD
  echo "=================================================================="
  echo "ATTENTION : PANEL_PASSWORD n'était pas défini."
  echo "Mot de passe généré pour cette session : ${PANEL_PASSWORD}"
  echo "Définissez la variable PANEL_PASSWORD dans votre template RunPod !"
  echo "=================================================================="
fi

# 3. Détection automatique du stockage persistant (Global Volume ou Network Volume)
if [[ -d "/workspace-global" && -w "/workspace-global" ]]; then
  PERSIST_DIR="/workspace-global"
elif [[ -d "/workspace" && -w "/workspace" ]]; then
  PERSIST_DIR="/workspace"
else
  PERSIST_DIR="$COMFY_DIR"
fi

echo "=== Atelier Persona v2 — Démarrage Template RunPod ==="
echo "ComfyUI    : ${COMFY_DIR}"
echo "Persistant : ${PERSIST_DIR}"
echo "Profils    : ${PROFILES_RAW}"
echo "Logs       : ${LOG_DIR}"

# 4. Relier models/ et output/ vers le volume persistant
MODELS_TARGET="$COMFY_DIR"
if [[ "$PERSIST_DIR" != "$COMFY_DIR" ]]; then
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
    if [[ ! ( -L "$dst" && "$(readlink -f "$dst")" == "$(readlink -f "$src")" ) ]]; then
      if [[ -d "$dst" && ! -L "$dst" ]]; then
        cp -rn "${dst}/." "${src}/" 2>/dev/null || true
        rm -rf "$dst"
      elif [[ -e "$dst" || -L "$dst" ]]; then
        rm -rf "$dst"
      fi
      ln -sfn "$src" "$dst"
    fi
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
  fi

  MODELS_TARGET="$PERSIST_DIR"
fi

# 5. Mise à jour optionnelle de ComfyUI
if [[ "$AUTO_UPDATE_COMFY" == "true" ]]; then
  echo "Mise à jour de ComfyUI..."
  git -C "$COMFY_DIR" pull --ff-only || true
fi

# 6. Démarrer le panneau web en premier (port 8080 disponible en quelques secondes)
(
  cd "${REPO_ROOT}/panel"
  exec env \
    COMFY_URL="http://127.0.0.1:8188" \
    PANEL_HOST="0.0.0.0" \
    PANEL_PORT="8080" \
    PANEL_PASSWORD="${PANEL_PASSWORD}" \
    python3 -m uvicorn server:app --host 0.0.0.0 --port 8080
) >"${LOG_DIR}/panel.log" 2>&1 &
PANEL_PID=$!
echo "Panneau web démarré sur :8080 (PID ${PANEL_PID}, log : ${LOG_DIR}/panel.log)"

# 7. Démarrer ComfyUI sur :8188 (accessible localement et via port 8188 RunPod)
python3 "${COMFY_DIR}/main.py" --listen 0.0.0.0 --port 8188 >"${LOG_DIR}/comfyui.log" 2>&1 &
COMFY_PID=$!
echo "ComfyUI démarré sur :8188 (PID ${COMFY_PID}, log : ${LOG_DIR}/comfyui.log)"

# 8. Télécharger les profils demandés en arrière-plan (idempotent : saute les fichiers déjà présents)
PROFILES_CLEAN="${PROFILES_RAW//,/ }"
if [[ -n "${PROFILES_CLEAN// /}" && "${PROFILES_CLEAN,,}" != "none" ]]; then
  (
    for profile in $PROFILES_CLEAN; do
      echo "[$(date -u +%H:%M:%S)] Téléchargement profil '${profile}' -> ${MODELS_TARGET}/models"
      bash "${REPO_ROOT}/scripts/download_models.sh" --profile "$profile" --comfy-dir "$MODELS_TARGET"
    done
    echo "[$(date -u +%H:%M:%S)] Tous les téléchargements sont terminés !"
  ) >"${LOG_DIR}/downloads.log" 2>&1 &
  echo "Téléchargement des modèles lancé en arrière-plan (suivi : tail -f ${LOG_DIR}/downloads.log)"
else
  echo "Téléchargement automatique ignoré (PROFILES=${PROFILES_RAW})."
fi

cleanup() {
  echo "Arrêt des services Atelier Persona..."
  kill "$PANEL_PID" "$COMFY_PID" 2>/dev/null || true
  wait "$PANEL_PID" "$COMFY_PID" 2>/dev/null || true
}
trap cleanup SIGTERM SIGINT

# Maintenir le conteneur actif tant que le panneau et ComfyUI tournent
wait -n "$PANEL_PID" "$COMFY_PID"
