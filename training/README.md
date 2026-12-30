# Entraînement LoRA avec `ai-toolkit`

Ce dossier contient un modèle de configuration prêt à l'emploi pour entraîner un **LoRA de personnage** compatible avec **FLUX.1-dev** et, en règle générale, utilisable directement avec **FLUX.1-Krea-dev** dans ComfyUI.

> **Important** : n'entraînez un LoRA qu'à partir d'images d'un **personnage fictif adulte** généré par IA (ou d'une personne ayant donné son accord écrit explicite).

## Prérequis matériel et accès

- **Carte graphique NVIDIA** : **24 Go de VRAM recommandés** (ex. RTX 3090 / 4090, ou GPU cloud RunPod A5000 / 4090 / L40S).
- Les options `quantize: true` et `low_vram: true` sont activées par défaut pour réduire l'empreinte mémoire (pratique sur 16 Go, au prix d'un entraînement plus lent).
- **Compte Hugging Face obligatoire** : `black-forest-labs/FLUX.1-dev` est en accès restreint (*gated*). Vous devez :
  1. Créer un compte Hugging Face.
  2. Accepter la licence sur la page du modèle `black-forest-labs/FLUX.1-dev`.
  3. Créer un jeton d'accès en lecture (`HF_TOKEN`) et l'exporter dans votre shell :
     ```bash
     export HF_TOKEN="hf_votre_jeton"
     ```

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

## Préparer votre dataset

1. Utilisez le module **Générateur de dataset** du panneau Atelier Persona pour créer 15 à 25 variations cohérentes de votre personnage fictif.
2. Ouvrez la **Galerie**, sélectionnez les meilleures images (visage net, lumière variée, pas de mains ou d'yeux déformés).
3. Cliquez sur **Exporter en zip dataset** en renseignant votre mot déclencheur (*trigger word*), par exemple `persona_maya`.
4. Décompressez le `.zip` dans un dossier accessible (ex. `/workspace/datasets/persona_maya`). Chaque image possède son fichier `.txt` associé (`001.png` + `001.txt`).

## Générer et lancer la configuration

Vous pouvez remplir les champs directement dans l'onglet **Entraînement LoRA** du panneau Atelier Persona pour télécharger le fichier `.yaml` prêt à l'emploi, ou remplacer manuellement les variables `{{...}}` dans [`flux_lora_ai_toolkit.yaml`](./flux_lora_ai_toolkit.yaml) :

- `{{name}}` : nom du run (ex. `persona_maya_v1`)
- `{{output_dir}}` : dossier de sauvegarde (ex. `/workspace/lora_output`)
- `{{trigger}}` : mot déclencheur unique (ex. `ohwx_maya`)
- `{{dataset_path}}` : chemin absolu vers votre dossier d'images + `.txt`
- `{{steps}}` : nombre d'étapes (`2000` par défaut, entre `1000` et `3000`)

Lancez ensuite l'entraînement :

```bash
cd ai-toolkit
source .venv/bin/activate
export HF_TOKEN="hf_votre_jeton"
python run.py /chemin/vers/votre_config.yaml
```

## Installer le LoRA dans ComfyUI

Une fois l'entraînement terminé, récupérez le fichier `.safetensors` généré dans `{{output_dir}}/{{name}}/{{name}}.safetensors` et copiez-le dans :

```bash
cp /workspace/lora_output/persona_maya_v1/persona_maya_v1.safetensors \
   /chemin/vers/ComfyUI/models/loras/
```

Rafraîchissez le panneau Atelier Persona : votre LoRA apparaît automatiquement dans la liste déroulante **LoRA personnage** des modules Images, Carrousel et Édition.

## Compatibilité FLUX.1-dev → FLUX.1-Krea-dev

Un LoRA entraîné sur `black-forest-labs/FLUX.1-dev` fonctionne **en général** sans modification avec `flux1-krea-dev_fp8_scaled.safetensors`. Ajustez simplement la **force du LoRA** entre `0.7` et `1.0` selon la fidélité souhaitée.
