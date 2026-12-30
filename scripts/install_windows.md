# Installation sous Windows (NVIDIA)

Suivez le guide détaillé en français : [02-installation-windows-nvidia.md](../docs/02-installation-windows-nvidia.md).

Résumé rapide :
1. Téléchargez la version **ComfyUI Portable (NVIDIA)** et décompressez-la (ex. `C:\ComfyUI_windows_portable`).
2. Lancez `run_nvidia_gpu.bat` pour démarrer ComfyUI sur `http://127.0.0.1:8188`.
3. Téléchargez les modèles nécessaires dans `ComfyUI\models\` (avec Git Bash et `./scripts/download_models.sh`, ou manuellement selon le guide `02`).
4. Installez et lancez le panneau :
   ```powershell
   cd panel
   python -m venv .venv
   .\.venv\Scripts\pip install -r requirements.txt
   .\.venv\Scripts\uvicorn server:app --host 127.0.0.1 --port 8080
   ```
5. Ouvrez `http://127.0.0.1:8080` dans votre navigateur.
