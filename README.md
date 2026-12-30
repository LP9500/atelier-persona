# Atelier Persona

**Atelier Persona** est un kit **100 % original et open source** (code sous licence [MIT](./LICENSE)) pour créer, entraîner et animer un **personnage fictif adulte cohérent** avec [ComfyUI](https://github.com/comfyanonymous/ComfyUI) — en local (NVIDIA) ou sur [RunPod](https://www.runpod.io/).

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

### Option B — Cloud (RunPod)

Sur un pod RunPod PyTorch avec ports `8080` (et `8188` optionnel) exposés :

```bash
PANEL_PASSWORD="votre-mot-de-passe-solide" ./scripts/runpod_setup.sh image
```

Pensez à **arrêter le pod** dès que vous avez terminé pour ne pas être facturé inutilement.

## Modules & tutoriels associés

| Module | Workflow | Tutoriel |
|---|---|---|
| Générateur d'images | [`workflows/image_flux_krea.json`](./workflows/image_flux_krea.json) | [07. Générer des images](./docs/07-generer-des-images.md) |
| Générateur de carrousel | [`workflows/image_flux_krea.json`](./workflows/image_flux_krea.json) | [09. Créer des carrousels](./docs/09-carrousels.md) |
| Édition d'images (Img2Img) | [`workflows/edit_flux_kontext.json`](./workflows/edit_flux_kontext.json) | [08. Édition d'images](./docs/08-edition-img2img.md) |
| Générateur de dataset | [`workflows/edit_flux_kontext.json`](./workflows/edit_flux_kontext.json) | [05. Personnage et dataset](./docs/05-creer-son-personnage-dataset.md) |
| Entraînement LoRA (`ai-toolkit`) | [`training/flux_lora_ai_toolkit.yaml`](./training/flux_lora_ai_toolkit.yaml) | [06. Entraîner son LoRA](./docs/06-entrainer-son-lora.md) |
| Générateur vidéo (Wan 2.2 TI2V) | [`workflows/video_wan22_ti2v.json`](./workflows/video_wan22_ti2v.json) | [10. Générer des vidéos](./docs/10-video.md) |
| Motion Control *(expérimental)* | [`workflows/motion_wan21_vace.json`](./workflows/motion_wan21_vace.json) | [11. Motion Control](./docs/11-motion-control.md) |

## Arborescence

```text
atelier-persona/
  workflows/      # Workflows ComfyUI (format API, nœuds natifs) + manifest.json
  training/       # Modèle YAML pour ostris/ai-toolkit + README
  library/        # 44 poses + prompts dataset/scènes/tenues/carrousels/vidéos
  scripts/        # Téléchargement des modèles, installation Linux/RunPod, démarrage
  panel/          # Backend FastAPI, moteur de workflows, UI web FR, mock & tests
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
11. [Motion Control (expérimental)](./docs/11-motion-control.md)
12. [Utiliser le panneau de contrôle](./docs/12-utiliser-le-panneau.md)
13. [Bonnes pratiques, éthique et cadre légal](./docs/13-bonnes-pratiques-ethique-legal.md)

## Cadre éthique

- Personnages **fictifs et adultes uniquement**.
- **Aucun face swap** ni clonage d'une personne réelle sans consentement écrit explicite.
- Signalez vos contenus réalistes générés par IA conformément aux règles des plateformes et au cadre légal applicable.
