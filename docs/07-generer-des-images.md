# 07. Générer des images (Krea 2 Turbo + `img2prompt`)

Le module **Générateur d'images** utilise **Krea 2 Turbo** (`krea2_turbo_fp8_scaled.safetensors`) pour produire des photos réalistes haute résolution (**1K à 2K**) en seulement **8 étapes**.

## Conseils pour un bon prompt

Rédigez vos prompts **en anglais**. Structure efficace :

1. **Sujet + trigger LoRA** : `ohwx_maya, adult woman in her late twenties`
2. **Pose / action** : piochez dans la **Bibliothèque → Poses** (ex. `seated comfortably at a small round cafe table`).
3. **Tenue** : `wearing a cream ribbed knit sweater`
4. **Décor** : `in a sunlit Parisian corner cafe`
5. **Lumière et style photo** : `soft morning window light, 35mm candid photography, natural skin texture, shallow depth of field`

> **Enrichissement automatique (optionnel)** : cochez **Enrichir automatiquement le prompt (Qwen3-VL local)** pour transformer une idée courte en un paragraphe photographique détaillé avant la génération. Lorsqu'il est décoché, le nœud LLM est ignoré (évaluation paresseuse) pour ne rien ralentir.

## Réglages recommandés

- **Dimensions** : Krea 2 Turbo donne ses meilleurs résultats entre `1024` et `2048` px par côté (`1024×1280` vertical 4:5, `1024×1024` carré, `1280×1024` paysage).
- **Étapes (steps)** : `8` (valeur native distillée pour Krea 2 Turbo).
- **CFG** : `1.0` (ne pas monter trop haut sur un modèle Turbo distillé).
- **Force du LoRA** : `0.8` à `1.0`. Laissez sur **Aucun** pour désactiver automatiquement le nœud LoRA.
- **Seed** : `-1` pour un tirage aléatoire ; figez le nombre pour comparer de légères variations.

## Utiliser le module `img2prompt` (gratuit & local)

Le module **Analyse Image → Prompt (`img2prompt`)** réutilise directement l'encodeur **Qwen3-VL-4B** déjà téléchargé avec Krea 2 (zéro téléchargement supplémentaire) :

1. Importez une photo d'inspiration ou de référence.
2. Lancez l'analyse pour obtenir une description photographique détaillée en anglais.
3. Cliquez sur **Copier le prompt**, **Utiliser dans Images (Krea 2)** ou **Utiliser dans Carrousel** pour enchaîner immédiatement la génération.
