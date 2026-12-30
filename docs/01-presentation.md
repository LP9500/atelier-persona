# 01. Présentation du kit Atelier Persona v2

**Atelier Persona v2** est une boîte à outils **100 % originale et open source** (code sous licence MIT) conçue pour créer et animer un **personnage fictif adulte cohérent** avec ComfyUI, sans abonnement mensuel.

## Ce que contient le kit

- **5 workflows ComfyUI natifs** (zéro nœud personnalisé à compiler) pilotant **7 modules** :
  - `workflows/image_krea2_turbo.json` : génération d'images haute résolution (1K–2K, 8 étapes) et carrousels avec **Krea 2 Turbo** et enrichissement de prompt LLM optionnel (Qwen3-VL-4B).
  - `workflows/img2prompt_qwen3vl.json` : analyse **Image → Prompt** (`img2prompt`) native via Qwen3-VL-4B (zéro téléchargement supplémentaire).
  - `workflows/edit_qwen2511.json` : édition d'images multi-référence (changement de tenue, décor, placement produit) et création de dataset (24 vues) avec **Qwen-Image-Edit 2511** + LoRA **Lightning 4 étapes**.
  - `workflows/video_wan22_i2v_14b.json` : génération vidéo texte→vidéo et image→vidéo avec **Wan 2.2 14B MoE** (High/Low Noise) accéléré en **4 étapes** via LightX2V.
  - `workflows/motion_wan22_fun_control.json` : transfert de mouvement avec **Wan 2.2 14B Fun Control** (contours Canny + LightX2V 4 étapes).
- **Entraînement LoRA Krea 2** : deux modèles YAML prêts pour `ostris/ai-toolkit` (`training/krea2_turbo_lora_ai_toolkit.yaml` avec adaptateur d'entraînement et `training/krea2_raw_lora_ai_toolkit.yaml`).
- **Bibliothèque originale** : 44 poses classées par catégories, **24 instructions de dataset structurées** (Visage & Angles, Corps & Poses, Expressions & Éclairages), scènes, tenues, éclairages, cadrages, expressions, modèles de carrousel et mouvements vidéo.
- **Panneau de contrôle web** (FastAPI + interface HTML/CSS/JS en français) : lancement guidé, `img2prompt` avec envoi direct vers Krea 2/Carrousel, vérificateur de compatibilité PC/GPU, suivi de progression, galerie avec lecteur vidéo, export zip du dataset, générateur YAML et tutoriels intégrés.
- **Scripts d'installation et de téléchargement** pour Linux local et RunPod (avec stockage persistant automatique sur Global Volume).

## Ce qui n'est pas inclus

- Aucun fichier, texte ou visuel provenant de produits payants tiers.
- Les poids des modèles IA ne sont pas embarqués dans le dépôt : ils se téléchargent depuis Hugging Face selon les licences de leurs auteurs respectifs.
- Les modules de discussion commerciale ou d'usurpation d'identité sont volontairement exclus.
