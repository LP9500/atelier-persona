# 02. Installation locale (Windows / NVIDIA)

Ce guide explique comment installer **ComfyUI** et le panneau **Atelier Persona** sur un PC équipé d'une carte graphique NVIDIA.

## VRAM recommandée par module

| Module | Modèle principal | VRAM conseillée |
|---|---|---|
| Images / Carrousel | FLUX.1-Krea-dev (fp8) | 12 Go minimum, 16 Go confortable |
| Édition / Dataset | FLUX.1-Kontext-dev (fp8) | 12 Go minimum, 16 Go confortable |
| Vidéo | Wan 2.2 TI2V 5B (fp16) | 16 Go minimum, 24 Go confortable |
| Motion Control (exp.) | Wan 2.1 VACE 1.3B (fp16) | 12 Go minimum |
| Entraînement LoRA | FLUX.1-dev (`ai-toolkit`) | 24 Go recommandés (`low_vram` pour 16 Go) |

> Si vous êtes sur Mac, sans GPU NVIDIA ou avec moins de 12 Go de VRAM, utilisez plutôt le guide **03. Installation sur RunPod**.

## Étape 1 : Installer ComfyUI Portable

1. Téléchargez la dernière version de **ComfyUI Windows Portable (NVIDIA)** depuis la page des *Releases* GitHub officielle de `comfyanonymous/ComfyUI`.
2. Extrayez l'archive dans un dossier court sans accents ni espaces (ex. `C:\ComfyUI_windows_portable`).
3. Vérifiez que le démarrage fonctionne en double-cliquant sur `run_nvidia_gpu.bat`. ComfyUI s'ouvre sur `http://127.0.0.1:8188`.

## Étape 2 : Télécharger les modèles

Placez les fichiers téléchargés (ou utilisez Git Bash avec `./scripts/download_models.sh --profile image --comfy-dir C:/ComfyUI_windows_portable/ComfyUI`) dans :

- `ComfyUI\models\diffusion_models\` :
  - `flux1-krea-dev_fp8_scaled.safetensors`
  - `flux1-dev-kontext_fp8_scaled.safetensors`
  - `wan2.2_ti2v_5B_fp16.safetensors`
  - `wan2.1_vace_1.3B_fp16.safetensors`
- `ComfyUI\models\text_encoders\` :
  - `clip_l.safetensors`
  - `t5xxl_fp8_e4m3fn_scaled.safetensors`
  - `umt5_xxl_fp8_e4m3fn_scaled.safetensors`
- `ComfyUI\models\vae\` :
  - `ae.safetensors`
  - `wan2.2_vae.safetensors`
  - `wan_2.1_vae.safetensors`
- `ComfyUI\models\loras\` : vos futurs fichiers LoRA `.safetensors`.

## Étape 3 : Lancer le panneau Atelier Persona

Ouvrez PowerShell dans le dossier `atelier-persona\panel` (Python 3.11 ou 3.12 requis) :

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\uvicorn server:app --host 127.0.0.1 --port 8080
```

Ouvrez ensuite `http://127.0.0.1:8080` dans votre navigateur.

## Astuce Linux

Sur Linux avec GPU NVIDIA, lancez simplement :

```bash
./scripts/install_local_linux.sh
./scripts/download_models.sh --profile image --comfy-dir ./ComfyUI
```
