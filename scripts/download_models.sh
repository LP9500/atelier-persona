#!/usr/bin/env bash
set -euo pipefail

# Télécharge les modèles open source requis par Atelier Persona depuis Hugging Face.
# Utilisation : ./scripts/download_models.sh --profile image|edit|video|motion|lora-train|all [--comfy-dir ./ComfyUI]

PROFILE="all"
COMFY_DIR="./ComfyUI"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --profile)
      PROFILE="${2:-}"
      shift 2
      ;;
    --comfy-dir)
      COMFY_DIR="${2:-}"
      shift 2
      ;;
    -h|--help)
      echo "Usage : $0 --profile image|edit|video|motion|lora-train|all [--comfy-dir ./ComfyUI]"
      echo "Variables optionnelles : HF_TOKEN (requis pour les modèles en accès restreint comme FLUX.1-dev)"
      exit 0
      ;;
    *)
      echo "Option inconnue : $1" >&2
      exit 1
      ;;
  esac
done

case "$PROFILE" in
  image|edit|video|motion|lora-train|all) ;;
  *)
    echo "Profil invalide : $PROFILE (attendu : image|edit|video|motion|lora-train|all)" >&2
    exit 1
    ;;
esac

MODELS_DIR="${COMFY_DIR}/models"
mkdir -p "${MODELS_DIR}/diffusion_models" "${MODELS_DIR}/text_encoders" "${MODELS_DIR}/vae" "${MODELS_DIR}/loras"

echo "Profil sélectionné : ${PROFILE}"
echo "Dossier ComfyUI    : ${COMFY_DIR}"
echo "Tailles approximatives :"
case "$PROFILE" in
  image)      echo "  - ~17 Go (Flux Krea dev fp8 + CLIP/T5 fp8 + VAE)" ;;
  edit)       echo "  - ~17 Go (Flux Kontext dev fp8 + CLIP/T5 fp8 + VAE)" ;;
  video)      echo "  - ~18 Go (Wan 2.2 TI2V 5B fp16 + UMT5 fp8 + Wan 2.2 VAE)" ;;
  motion)     echo "  - ~9 Go (Wan 2.1 VACE 1.3B fp16 + UMT5 fp8 + Wan 2.1 VAE)" ;;
  lora-train) echo "  - Aucun téléchargement ComfyUI requis ici (FLUX.1-dev est téléchargé par ai-toolkit avec HF_TOKEN)." ;;
  all)        echo "  - ~46 Go au total pour tous les workflows ComfyUI (partage des encodeurs texte et VAE)." ;;
esac
echo ""

download_file() {
  local repo="$1"
  local remote_path="$2"
  local dest_subdir="$3"
  local filename
  filename="$(basename "$remote_path")"
  local dest="${MODELS_DIR}/${dest_subdir}/${filename}"
  local url="https://huggingface.co/${repo}/resolve/main/${remote_path}"

  if [[ -f "$dest" && -s "$dest" ]]; then
    echo "[Déjà présent] ${dest_subdir}/${filename}"
    return 0
  fi

  echo "[Téléchargement] ${filename} <- ${repo}"
  if command -v wget >/dev/null 2>&1; then
    if [[ -n "${HF_TOKEN:-}" ]]; then
      wget -nv -c --header="Authorization: Bearer ${HF_TOKEN}" -O "$dest" "$url"
    else
      wget -nv -c -O "$dest" "$url"
    fi
  elif command -v curl >/dev/null 2>&1; then
    local curl_resume=()
    if [[ -f "$dest" ]]; then
      curl_resume=(-C -)
    fi
    if [[ -n "${HF_TOKEN:-}" ]]; then
      curl -fL --retry 3 "${curl_resume[@]}" -H "Authorization: Bearer ${HF_TOKEN}" -o "$dest" "$url"
    else
      curl -fL --retry 3 "${curl_resume[@]}" -o "$dest" "$url"
    fi
  else
    echo "Erreur : installez wget ou curl." >&2
    exit 1
  fi
}

download_flux_common() {
  download_file "comfyanonymous/flux_text_encoders" "clip_l.safetensors" "text_encoders"
  download_file "comfyanonymous/flux_text_encoders" "t5xxl_fp8_e4m3fn_scaled.safetensors" "text_encoders"
  download_file "Comfy-Org/Lumina_Image_2.0_Repackaged" "split_files/vae/ae.safetensors" "vae"
}

download_wan_common() {
  download_file "Comfy-Org/Wan_2.1_ComfyUI_repackaged" "split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors" "text_encoders"
}

if [[ "$PROFILE" == "image" || "$PROFILE" == "all" ]]; then
  download_file "Comfy-Org/FLUX.1-Krea-dev_ComfyUI" "split_files/diffusion_models/flux1-krea-dev_fp8_scaled.safetensors" "diffusion_models"
  download_flux_common
fi

if [[ "$PROFILE" == "edit" || "$PROFILE" == "all" ]]; then
  download_file "Comfy-Org/flux1-kontext-dev_ComfyUI" "split_files/diffusion_models/flux1-dev-kontext_fp8_scaled.safetensors" "diffusion_models"
  download_flux_common
fi

if [[ "$PROFILE" == "video" || "$PROFILE" == "all" ]]; then
  download_file "Comfy-Org/Wan_2.2_ComfyUI_Repackaged" "split_files/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors" "diffusion_models"
  download_file "Comfy-Org/Wan_2.2_ComfyUI_Repackaged" "split_files/vae/wan2.2_vae.safetensors" "vae"
  download_wan_common
fi

if [[ "$PROFILE" == "motion" || "$PROFILE" == "all" ]]; then
  download_file "Comfy-Org/Wan_2.1_ComfyUI_repackaged" "split_files/diffusion_models/wan2.1_vace_1.3B_fp16.safetensors" "diffusion_models"
  download_file "Comfy-Org/Wan_2.1_ComfyUI_repackaged" "split_files/vae/wan_2.1_vae.safetensors" "vae"
  download_wan_common
fi

if [[ "$PROFILE" == "lora-train" ]]; then
  echo "Pour entraîner un LoRA, exportez HF_TOKEN (après acceptation de la licence sur black-forest-labs/FLUX.1-dev)"
  echo "et suivez training/README.md."
fi

echo "Terminé."
