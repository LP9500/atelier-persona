# 04. Modèles et licences

Atelier Persona est un assemblage de code open source (licence **MIT**). Les **modèles IA** que vous téléchargez restent soumis à leurs propres licences. Lisez-les avant toute utilisation commerciale.

| Modèle | Utilisation dans le kit | Licence | Accès Hugging Face |
|---|---|---|---|
| `krea2_turbo_fp8_scaled.safetensors` | Images & Carrousels (8 étapes, 1K–2K) | **Krea 2 Community License** | Public (`Comfy-Org/Krea-2`) |
| `qwen3vl_4b_fp8_scaled.safetensors` | Encodeur texte Krea 2, enrichissement LLM & `img2prompt` | **Apache-2.0** | Public (`Comfy-Org/Krea-2`) |
| `qwen_image_vae.safetensors` | VAE partagé (Krea 2 & Qwen-Image-Edit 2511) | **Apache-2.0** | Public (`Comfy-Org/Krea-2`) |
| `qwen_image_edit_2511_fp8mixed.safetensors` | Édition multi-référence & Dataset 24 vues | **Apache-2.0** | Public (`Comfy-Org/Qwen-Image-Edit_ComfyUI`) |
| `qwen_2.5_vl_7b_fp8_scaled.safetensors` | Encodeur vision-texte Qwen-Image-Edit | **Apache-2.0** | Public (`Comfy-Org/HunyuanVideo_1.5_repackaged`) |
| `Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors` | Accélération édition 4 étapes | **Apache-2.0** | Public (`lightx2v/Qwen-Image-Edit-2511-Lightning`) |
| `wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors` & `low_noise` | Vidéo I2V / T2V MoE 14B | **Apache-2.0** | Public (`Comfy-Org/Wan_2.2_ComfyUI_Repackaged`) |
| `wan2.2_fun_control_high_noise_14B_fp8_scaled.safetensors` & `low_noise` | Motion Control 14B Canny | **Apache-2.0** | Public (`Comfy-Org/Wan_2.2_ComfyUI_Repackaged`) |
| `wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise` & `low_noise` | Accélération vidéo & motion 4 étapes | **Apache-2.0** | Public (`Comfy-Org/Wan_2.2_ComfyUI_Repackaged`) |
| `umt5_xxl_fp8_e4m3fn_scaled.safetensors` & `wan_2.1_vae.safetensors` | Encodeur texte & VAE Wan 2.2 | **Apache-2.0** | Public (`Comfy-Org`) |
| `krea/Krea-2-Turbo` & `krea/Krea-2-Raw` | Entraînement LoRA (`ai-toolkit`) | **Krea 2 Community License** | **Restreint** (`HF_TOKEN` + acceptation) |

## Points essentiels

- **Krea 2 (Turbo & Raw)** : publiés sous la **Krea 2 Community License**. Krea ne revendique aucun droit sur les images générées ; les utilisateurs doivent respecter la politique d'usage acceptable (aucun contenu illégal, CSAM, NCII, harcèlement ou usurpation). Pour l'entraînement LoRA avec `ai-toolkit`, acceptez la licence sur Hugging Face et exportez `HF_TOKEN`.
- **Qwen3-VL / Qwen-Image-Edit 2511 / Wan 2.2 14B / LightX2V** : publiés sous licence **Apache-2.0**, très permissive pour un usage personnel comme commercial.
- **Tailles approximatives de téléchargement** :
  - Profil `image` (couvre Images, Carrousel & `img2prompt`) : ~18 Go.
  - Profil `edit` (couvre Édition & Dataset) : ~28 Go.
  - Profil `video` (Wan 2.2 14B I2V + LightX2V) : ~37 Go.
  - Profil `motion` (Wan 2.2 14B Fun Control + LightX2V) : ~37 Go (partage les LoRAs, VAE et UMT5 avec `video`).
