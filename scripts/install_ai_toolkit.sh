#!/usr/bin/env bash
set -euo pipefail

# Installe ou met à jour ostris/ai-toolkit pour l'entraînement LoRA Krea 2 en 1 clic.
# Réutilise PyTorch/CUDA du système (--system-site-packages) pour éviter un double téléchargement.

AI_TOOLKIT_DIR="${AI_TOOLKIT_DIR:-/opt/ai-toolkit}"

echo "=== Installation de ostris/ai-toolkit dans ${AI_TOOLKIT_DIR} ==="
if [[ ! -d "${AI_TOOLKIT_DIR}/.git" ]]; then
  git clone --depth 1 https://github.com/ostris/ai-toolkit.git "${AI_TOOLKIT_DIR}"
else
  echo "ai-toolkit déjà présent — mise à jour..."
  git -C "${AI_TOOLKIT_DIR}" pull --ff-only || true
fi

if [[ ! -d "${AI_TOOLKIT_DIR}/.venv" ]]; then
  python3 -m venv --system-site-packages "${AI_TOOLKIT_DIR}/.venv"
fi

echo "Installation des dépendances Python d'ai-toolkit..."
"${AI_TOOLKIT_DIR}/.venv/bin/pip" install --no-input -q -r "${AI_TOOLKIT_DIR}/requirements.txt"

# Évite le conflit entre transformers (ai-toolkit) et kernels>=0.19 préinstallé dans l'image système RunPod.
for sp in "${AI_TOOLKIT_DIR}/.venv"/lib/python*/site-packages; do
  if [[ -d "$sp" ]]; then
    printf 'import sys; sys.modules.setdefault("kernels", None)\n' > "${sp}/atelier_block_kernels.pth"
  fi
done

echo "=== ai-toolkit prêt dans ${AI_TOOLKIT_DIR} ==="
