# 06. Entraîner son LoRA Krea 2

Ce guide explique comment transformer votre archive dataset `.zip` en un **LoRA personnage Krea 2** (`.safetensors`) compatible avec les modules **Images** et **Carrousel** d'Atelier Persona v2.

## Choisir sa variante

- **Krea 2 Turbo + Training Adapter *(recommandé)*** : entraîne directement sur `krea/Krea-2-Turbo` avec l'adaptateur officiel `ostris/krea2_turbo_training_adapter/krea2_turbo_training_adapter_v1.safetensors`. Résultat natif Turbo en `1200–1800` steps.
- **Krea 2 Raw *(base non distillée)*** : entraîne sur `krea/Krea-2-Raw` (`2000` steps par défaut). Les LoRA Raw fonctionnent également directement sur Krea 2 Turbo.

## Prérequis

- Un GPU NVIDIA avec **16 à 24 Go de VRAM** (24 Go recommandés, ex. RTX 4090 / A100 sur RunPod).
- Un compte Hugging Face ayant accepté la **Krea 2 Community License** sur `krea/Krea-2-Turbo` (ou `krea/Krea-2-Raw`).
- Un jeton d'accès exporté dans `HF_TOKEN`.

## Procédure 1-clic (dans le panneau web sur RunPod)

Si votre pod RunPod a été démarré avec le profil `lora-train` (`ATELIER_PROFILES="image edit lora-train"`) et votre `HF_TOKEN` :

1. Générez vos **24 variations** dans le module **Dataset**.
2. Ouvrez la **Galerie**, filtrez sur **Dataset**, cochez les meilleures images (15 à 24), saisissez votre **mot déclencheur** (ex. `ohwx_maya`) et cliquez sur **Enregistrer sur le pod (LoRA)**.
3. Vous êtes redirigé vers **Entraînement LoRA** : les champs sont pré-remplis automatiquement. Vérifiez les badges verts (`ai-toolkit prêt`, `HF_TOKEN détecté`) et le nombre de steps (`1200` pour 15 images, `1500` pour 20, `1800` pour 24).
4. Cliquez sur **Lancer l'entraînement LoRA** : ComfyUI libère automatiquement la VRAM, les logs s'affichent en direct, et à la fin le fichier `.safetensors` est copié automatiquement dans `models/loras/`.
5. Cliquez sur **Actualiser** dans le panneau puis sélectionnez votre LoRA dans **Images (Krea 2)** ou **Carrousel**.

## Procédure manuelle (en ligne de commande)

1. Décompressez votre `atelier_dataset.zip` dans un dossier accessible (ex. `/workspace/datasets/maya`).
2. Dans le panneau web Atelier Persona, ouvrez **Entraînement LoRA**.
3. Choisissez la variante (**Krea 2 Turbo + Training Adapter** recommandé), renseignez le nom du projet, le **mot déclencheur** identique à celui de vos légendes `.txt`, les chemins et le nombre de steps :
   - 15 images nettes → `1200` steps
   - 20 images → `1500` steps
   - 24 images → `1800` steps
4. Cliquez sur **Télécharger le YAML** (`krea2_lora_config.yaml`).
5. Installez `ostris/ai-toolkit` (avec `./scripts/install_ai_toolkit.sh` ou voir [`training/README.md`](../training/README.md)) puis lancez :
   ```bash
   export HF_TOKEN="hf_VOTRE_TOKEN"
   python run.py /chemin/vers/krea2_lora_config.yaml
   ```
6. Vérifiez les images d'aperçu générées tous les `250` steps dans le dossier `sample/`.
7. Copiez le meilleur fichier `.safetensors` dans `ComfyUI/models/loras/` puis cliquez sur **Actualiser** dans le panneau web.
