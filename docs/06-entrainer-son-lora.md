# 06. Entraîner son LoRA

Un **LoRA** est un petit fichier (`.safetensors`, quelques dizaines à centaines de Mo) qui apprend les traits de votre personnage fictif au modèle Flux.

## Prérequis

- Le `.zip` exporté depuis la **Galerie** (décompressé dans `/workspace/datasets/maya_v1`).
- Un GPU NVIDIA avec **24 Go de VRAM recommandés** (`low_vram` permet parfois 16 Go, mais plus lentement).
- Un jeton Hugging Face (`HF_TOKEN`) ayant accès à `black-forest-labs/FLUX.1-dev`.

## Installation d'`ai-toolkit`

```bash
git clone https://github.com/ostris/ai-toolkit.git
cd ai-toolkit
git submodule update --init --recursive
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements.txt
```

## Générer votre fichier de configuration

1. Ouvrez l'onglet **Entraînement LoRA** du panneau Atelier Persona.
2. Renseignez :
   - **Nom du projet** : `maya_v1`
   - **Mot déclencheur** : `ohwx_maya` (le même que lors de l'export du dataset)
   - **Chemin du dataset** : `/workspace/datasets/maya_v1`
   - **Dossier de sortie** : `/workspace/lora_output`
   - **Étapes** : `2000` (bon point de départ pour 15–20 images)
3. Cliquez sur **Télécharger le YAML**.

## Lancer l'entraînement

```bash
cd ai-toolkit
source .venv/bin/activate
export HF_TOKEN="hf_votre_jeton"
python run.py /chemin/vers/maya_v1_config.yaml
```

Des images d'aperçu sont générées toutes les 250 étapes : vérifiez que le visage ressemble de mieux en mieux à votre personnage sans devenir figé ou brûlé (*overfitting*).

## Charger le LoRA dans ComfyUI

Copiez le fichier `.safetensors` obtenu dans `ComfyUI/models/loras/` puis cliquez sur **Actualiser** dans le panneau Atelier Persona. Il apparaîtra dans le menu déroulant **LoRA personnage**.
