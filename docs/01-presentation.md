# 01. Présentation du kit Atelier Persona

**Atelier Persona** est une boîte à outils **100 % originale et open source** (code sous licence MIT) conçue pour créer et animer un **personnage fictif adulte cohérent** avec ComfyUI, sans abonnement mensuel.

## Ce que contient le kit

- **4 workflows ComfyUI natifs** (sans nœuds personnalisés à compiler) :
  - `workflows/image_flux_krea.json` : génération d'images et de carrousels (FLUX.1-Krea-dev).
  - `workflows/edit_flux_kontext.json` : édition d'images et création de dataset (FLUX.1-Kontext-dev).
  - `workflows/video_wan22_ti2v.json` : génération vidéo texte→vidéo et image→vidéo (Wan 2.2 TI2V 5B).
  - `workflows/motion_wan21_vace.json` : transfert de mouvement expérimental (Wan 2.1 VACE 1.3B).
- **Entraînement LoRA** : modèle YAML prêt pour `ostris/ai-toolkit` (`training/flux_lora_ai_toolkit.yaml`).
- **Bibliothèque originale** : 44 poses classées par catégories, 20 instructions de dataset, scènes, tenues, éclairages, cadrages, expressions, modèles de carrousel et mouvements vidéo.
- **Panneau de contrôle web** (FastAPI + interface HTML/CSS/JS en français) : lancement guidé, suivi de progression, galerie avec lecteur vidéo, export zip du dataset, générateur YAML et tutoriels intégrés.
- **Scripts d'installation et de téléchargement** pour Linux local et RunPod.

## Ce qui n'est pas inclus

- Aucun fichier, texte ou visuel provenant de produits payants tiers.
- Les poids des modèles IA ne sont pas embarqués dans le dépôt : ils se téléchargent depuis Hugging Face selon les licences de leurs auteurs respectifs.
- Les modules de discussion commerciale ou d'usurpation d'identité sont volontairement exclus.
