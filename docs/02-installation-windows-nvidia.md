# 02. Installation locale (Windows / NVIDIA)

Ce guide explique comment exécuter Atelier Persona v2 sur un PC Windows équipé d'une carte graphique **NVIDIA RTX**.

## Matériel recommandé

- **Images, Carrousel & `img2prompt` (Krea 2 Turbo FP8 + Qwen3-VL-4B)** : 12 Go VRAM minimum (avec ≥ 32 Go RAM), **16 Go VRAM recommandés** pour une génération fluide en 1K–2K.
- **Édition & Dataset (Qwen-Image-Edit 2511 FP8)** : 16 Go VRAM minimum, **24 Go VRAM recommandés**.
- **Vidéo & Motion Control (Wan 2.2 14B MoE FP8)** : 16 Go VRAM minimum avec offload RAM, **24 Go VRAM recommandés**.
- **Entraînement LoRA Krea 2** : 16 à 24 Go VRAM (ou utilisez RunPod pour plus de vitesse).
- **Espace disque libre** : ~18 Go pour le profil `image` seul, ~46 Go avec `edit`, ~112 Go pour l'ensemble des workflows v2.

Utilisez le **Vérificateur de compatibilité PC / GPU** intégré sur la page d'accueil du panneau pour savoir immédiatement quels modules conviennent à votre configuration.

## Étapes d'installation

1. **Téléchargez ComfyUI Portable (NVIDIA)** depuis la page des *Releases* officielles de ComfyUI et décompressez-le dans un dossier court, par exemple `C:\ComfyUI_windows_portable`.
2. **Mettez ComfyUI à jour** (`update\update_comfyui.bat`) pour disposer des nœuds natifs **Krea 2**, **Qwen3-VL (`TextGenerate` / `TextGenerateV2`)**, **Qwen-Image-Edit 2511** et **Wan 2.2 14B**.
3. **Téléchargez les modèles** : ouvrez Git Bash dans le dossier `atelier-persona` et lancez :
   ```bash
   ./scripts/download_models.sh --profile image --comfy-dir /c/ComfyUI_windows_portable/ComfyUI
   ```
   Remplacez `image` par `edit`, `video`, `motion` ou `all` selon vos besoins.
4. **Démarrez ComfyUI** en double-cliquant sur `run_nvidia_gpu.bat` (accessible sur `http://127.0.0.1:8188`).
5. **Installez et lancez le panneau Atelier Persona** (PowerShell dans `atelier-persona\panel`) :
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\pip install -r requirements.txt
   .\.venv\Scripts\uvicorn server:app --host 127.0.0.1 --port 8080
   ```
6. Ouvrez `http://127.0.0.1:8080` dans votre navigateur.

> **Astuce Mac (Apple Silicon)** : pour les workflows vidéo 14B et l'entraînement LoRA, passez par [03. Installation sur RunPod](./03-installation-runpod.md).
