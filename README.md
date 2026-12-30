# Atelier Persona v2

**Atelier Persona v2** est un kit **100 % original et open source** (code sous licence [MIT](./LICENSE)) pour créer, entraîner et animer un **personnage fictif adulte cohérent** avec [ComfyUI](https://github.com/comfyanonymous/ComfyUI) — en local (NVIDIA) ou sur [RunPod](https://www.runpod.io/).

Propulsé exclusivement par des nœuds natifs ComfyUI (zéro custom node à compiler) et des modèles nouvelle génération : **Krea 2 Turbo**, **Qwen-Image-Edit 2511**, **Wan 2.2 14B MoE (LightX2V 4 étapes)** et **img2prompt (Qwen3-VL-4B)**.

> Aucun fichier, texte ou visuel propriétaire n'a été copié depuis un produit payant tiers. Les poids des modèles IA restent soumis aux licences de leurs éditeurs respectifs (voir [04. Modèles et licences](./docs/04-modeles-et-licences.md)).

## Démarrage rapide

### Option A — Local (Linux + GPU NVIDIA)

```bash
./scripts/install_local_linux.sh
./scripts/download_models.sh --profile image --comfy-dir ./ComfyUI
# Terminal 1 : ComfyUI
./ComfyUI/.venv/bin/python ./ComfyUI/main.py --listen 127.0.0.1 --port 8188
# Terminal 2 : Panneau Atelier Persona
./scripts/start_panel.sh
```

Ouvrez ensuite `http://127.0.0.1:8080`. Pour Windows, voir [docs/02-installation-windows-nvidia.md](./docs/02-installation-windows-nvidia.md).

### Option B — Cloud (RunPod — Template 1-clic)

Un **template RunPod prêt à l'emploi** est fourni via [`Dockerfile`](./Dockerfile) et publié automatiquement sur `ghcr.io/lp9500/atelier-persona:latest` :
- **Container Image** : `ghcr.io/lp9500/atelier-persona:latest`
- **Ports HTTP** : `8080,8188`
- **Variables** : `PANEL_PASSWORD="votre-mot-de-passe"` et `PROFILES="image edit"`

Ou depuis un pod RunPod PyTorch standard :

```bash
git clone https://github.com/LP9500/atelier-persona.git /opt/atelier-persona
cd /opt/atelier-persona
PANEL_PASSWORD="votre-mot-de-passe-solide" ./scripts/runpod_setup.sh image edit
```

Suivez le guide complet pas à pas : [03. Installation et Template RunPod](./docs/03-installation-runpod.md). Pensez à **arrêter le pod** dès que vous avez terminé.

## Modules & tutoriels associés

| Module | Modèle / Workflow | Tutoriel |
|---|---|---|
| Générateur d'images | Krea 2 Turbo 8 étapes · [`workflows/image_krea2_turbo.json`](./workflows/image_krea2_turbo.json) | [07. Générer des images](./docs/07-generer-des-images.md) |
| Générateur de carrousel | Krea 2 Turbo lot (2–12 slides) · [`workflows/image_krea2_turbo.json`](./workflows/image_krea2_turbo.json) | [09. Créer des carrousels](./docs/09-carrousels.md) |
| Analyse Image → Prompt (`img2prompt`) | Qwen3-VL-4B natif · [`workflows/img2prompt_qwen3vl.json`](./workflows/img2prompt_qwen3vl.json) | [07. Générer des images](./docs/07-generer-des-images.md) |
| Édition d'images (Img2Img multi-ref) | Qwen-Image-Edit 2511 + Lightning 4 étapes · [`workflows/edit_qwen2511.json`](./workflows/edit_qwen2511.json) | [08. Édition d'images](./docs/08-edition-img2img.md) |
| Générateur de dataset (24 vues) | Qwen-Image-Edit 2511 lot · [`workflows/edit_qwen2511.json`](./workflows/edit_qwen2511.json) | [05. Personnage et dataset](./docs/05-creer-son-personnage-dataset.md) |
| Entraînement LoRA (`ai-toolkit`) | Krea 2 Turbo / Raw · [`training/krea2_turbo_lora_ai_toolkit.yaml`](./training/krea2_turbo_lora_ai_toolkit.yaml) | [06. Entraîner son LoRA](./docs/06-entrainer-son-lora.md) |
| Générateur vidéo (I2V / T2V) | Wan 2.2 14B MoE + LightX2V 4 étapes · [`workflows/video_wan22_i2v_14b.json`](./workflows/video_wan22_i2v_14b.json) | [10. Générer des vidéos](./docs/10-video.md) |
| Motion Control | Wan 2.2 14B Fun Control + Canny 4 étapes · [`workflows/motion_wan22_fun_control.json`](./workflows/motion_wan22_fun_control.json) | [11. Motion Control](./docs/11-motion-control.md) |

## Arborescence

```text
atelier-persona/
  workflows/      # 5 workflows ComfyUI v2 (format API, nœuds natifs) + manifest.json (7 modules)
  training/       # Modèles YAML Krea 2 Turbo & Raw pour ostris/ai-toolkit + README
  library/        # 44 poses + 24 prompts dataset + scènes/tenues/carrousels/vidéos
  scripts/        # Téléchargement des modèles v2, installation Linux/RunPod, démarrage
  panel/          # Backend FastAPI, moteur de workflows, UI web FR (+ img2prompt & check GPU), mock & tests
  tools/          # Validateur de workflows contre un serveur ComfyUI réel
  docs/           # 13 guides complets en français
```

## Tous les guides

1. [Présentation du kit](./docs/01-presentation.md)
2. [Installation locale (Windows / NVIDIA)](./docs/02-installation-windows-nvidia.md)
3. [Installation sur RunPod (Cloud)](./docs/03-installation-runpod.md)
4. [Modèles et licences](./docs/04-modeles-et-licences.md)
5. [Créer son personnage et son dataset](./docs/05-creer-son-personnage-dataset.md)
6. [Entraîner son LoRA](./docs/06-entrainer-son-lora.md)
7. [Générer des images](./docs/07-generer-des-images.md)
8. [Édition d'images (Img2Img)](./docs/08-edition-img2img.md)
9. [Créer des carrousels](./docs/09-carrousels.md)
10. [Générer des vidéos](./docs/10-video.md)
11. [Motion Control](./docs/11-motion-control.md)
12. [Utiliser le panneau de contrôle](./docs/12-utiliser-le-panneau.md)
13. [Bonnes pratiques, éthique et cadre légal](./docs/13-bonnes-pratiques-ethique-legal.md)

## Cadre éthique

- Personnages **fictifs et adultes uniquement**.
- **Aucun face swap** ni clonage d'une personne réelle sans consentement écrit explicite.
- Signalez vos contenus réalistes générés par IA conformément aux règles des plateformes et au cadre légal applicable.
