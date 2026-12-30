# Entraînement LoRA Krea 2 avec `ostris/ai-toolkit`

Ce dossier fournit deux modèles de configuration prêts à l'emploi pour entraîner un **LoRA personnage Krea 2** compatible avec le générateur d'images et le générateur de carrousels **Krea 2 Turbo** d'Atelier Persona :

- **`krea2_turbo_lora_ai_toolkit.yaml`** *(recommandé)* : entraîne directement sur `krea/Krea-2-Turbo` avec l'adaptateur officiel `ostris/krea2_turbo_training_adapter/krea2_turbo_training_adapter_v1.safetensors` (`1500` steps par défaut, résultat natif Turbo).
- **`krea2_raw_lora_ai_toolkit.yaml`** : entraîne sur la base non distillée `krea/Krea-2-Raw` (`2000` steps par défaut). Les LoRA entraînés sur Raw s'appliquent également directement sur Krea 2 Turbo.

## Prérequis

- Un GPU NVIDIA avec **16 à 24 Go de VRAM** (24 Go recommandés pour un entraînement rapide et confortable).
- Un compte **Hugging Face** ayant accepté la **Krea 2 Community License** sur :
  - `https://huggingface.co/krea/Krea-2-Turbo` (pour la variante Turbo)
  - `https://huggingface.co/krea/Krea-2-Raw` (pour la variante Raw)
- Votre jeton exporté dans la variable d'environnement `HF_TOKEN`.

## Installation rapide d'`ai-toolkit`

```bash
git clone https://github.com/ostris/ai-toolkit.git
cd ai-toolkit
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Lancer l'entraînement

1. Générez votre archive dataset `.zip` (jusqu'à **24 variations** cohérentes) depuis le module **Dataset** et la **Galerie** du panneau Atelier Persona.
2. Décompressez-la dans `/workspace/datasets/persona_v1`.
3. Téléchargez le fichier YAML généré depuis l'onglet **Entraînement LoRA** du panneau (`krea2_lora_config.yaml` ou `krea2_raw_lora_config.yaml`).
4. Exportez votre jeton Hugging Face et lancez :

```bash
export HF_TOKEN="hf_VOTRE_TOKEN"
python run.py /chemin/vers/krea2_lora_config.yaml
```

## Réglages recommandés selon la taille du dataset

| Images dans le dataset | Étapes recommandées (`steps`) |
|---|---|
| 15 images nettes | `1200` |
| 20 images (standard) | `1500` |
| 24 images (dataset complet Atelier Persona) | `1800` |

## Utiliser le LoRA entraîné

Copiez le fichier `.safetensors` final (ou le meilleur checkpoint intermédiaire généré dans `sample/`) dans `ComfyUI/models/loras/`, puis cliquez sur **Actualiser** dans le panneau web Atelier Persona.
