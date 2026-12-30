#!/usr/bin/env bash
set -euo pipefail

# Télécharge les modèles open source requis par Atelier Persona v2 depuis Hugging Face.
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
      echo "Variables optionnelles : HF_TOKEN (requis pour l'entraînement LoRA sur krea/Krea-2-Turbo ou krea/Krea-2-Raw)"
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
  image)      echo "  - ~18 Go (Krea 2 Turbo FP8 + Qwen3-VL 4B FP8 + Qwen Image VAE — couvre Images, Carrousel et img2prompt)" ;;
  edit)       echo "  - ~28 Go (Qwen-Image-Edit 2511 FP8 + Qwen2.5-VL 7B FP8 + Qwen Image VAE + LoRA Lightning 4 étapes)" ;;
  video)      echo "  - ~37 Go (Wan 2.2 14B I2V High/Low FP8 + LoRAs LightX2V 4 étapes + UMT5 FP8 + Wan VAE)" ;;
  motion)     echo "  - ~37 Go (Wan 2.2 14B Fun Control High/Low FP8 + LoRAs LightX2V 4 étapes + UMT5 FP8 + Wan VAE)" ;;
  lora-train) echo "  - Aucun téléchargement ComfyUI requis ici (Krea-2-Turbo / Raw est téléchargé par ai-toolkit avec HF_TOKEN)." ;;
  all)        echo "  - ~112 Go au total pour tous les workflows ComfyUI v2 (modèles partagés : Qwen VAE, UMT5, LightX2V LoRAs)." ;;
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

download_wan22_common() {
  download_file "Comfy-Org/Wan_2.2_ComfyUI_Repackaged" "split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors" "loras"
  download_file "Comfy-Org/Wan_2.2_ComfyUI_Repackaged" "split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors" "loras"
  download_file "Comfy-Org/Wan_2.2_ComfyUI_Repackaged" "split_files/vae/wan_2.1_vae.safetensors" "vae"
  download_file "Comfy-Org/Wan_2.1_ComfyUI_repackaged" "split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors" "text_encoders"
}

if [[ "$PROFILE" == "image" || "$PROFILE" == "all" ]]; then
  download_file "Comfy-Org/Krea-2" "diffusion_models/krea2_turbo_fp8_scaled.safetensors" "diffusion_models"
  download_file "Comfy-Org/Krea-2" "text_encoders/qwen3vl_4b_fp8_scaled.safetensors" "text_encoders"
  download_file "Comfy-Org/Krea-2" "vae/qwen_image_vae.safetensors" "vae"
fi

if [[ "$PROFILE" == "edit" || "$PROFILE" == "all" ]]; then
  download_file "Comfy-Org/Qwen-Image-Edit_ComfyUI" "split_files/diffusion_models/qwen_image_edit_2511_fp8mixed.safetensors" "diffusion_models"
  download_file "Comfy-Org/HunyuanVideo_1.5_repackaged" "split_files/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors" "text_encoders"
  download_file "Comfy-Org/Krea-2" "vae/qwen_image_vae.safetensors" "vae"
  download_file "lightx2v/Qwen-Image-Edit-2511-Lightning" "Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors" "loras"
fi

if [[ "$PROFILE" == "video" || "$PROFILE" == "all" ]]; then
  download_file "Comfy-Org/Wan_2.2_ComfyUI_Repackaged" "split_files/diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors" "diffusion_models"
  download_file "Comfy-Org/Wan_2.2_ComfyUI_Repackaged" "split_files/diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors" "diffusion_models"
  download_wan22_common
fi

if [[ "$PROFILE" == "motion" || "$PROFILE" == "all" ]]; then
  download_file "Comfy-Org/Wan_2.2_ComfyUI_Repackaged" "split_files/diffusion_models/wan2.2_fun_control_high_noise_14B_fp8_scaled.safetensors" "diffusion_models"
  download_file "Comfy-Org/Wan_2.2_ComfyUI_Repackaged" "split_files/diffusion_models/wan2.2_fun_control_low_noise_14B_fp8_scaled.safetensors" "diffusion_models"
  download_wan22_common
fi

if [[ "$PROFILE" == "lora-train" ]]; then
  echo "Pour entraîner un LoRA Krea 2, exportez HF_TOKEN (après acceptation de la Krea 2 Community License sur"
  echo "https://huggingface.co/krea/Krea-2-Turbo ou https://huggingface.co/krea/Krea-2-Raw) et suivez training/README.md."
fi

echo "Terminé."
