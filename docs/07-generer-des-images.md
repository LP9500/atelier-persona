# 07. Générer des images

Le module **Générateur d'images** utilise `flux1-krea-dev_fp8_scaled.safetensors` pour produire des photos réalistes avec une texture de peau naturelle.

## Conseils pour un bon prompt

Rédigez vos prompts **en anglais** (le modèle comprend beaucoup mieux l'anglais). Structure simple :

1. **Sujet + trigger LoRA** : `ohwx_maya, adult woman in her late twenties`
2. **Pose / action** : piochez dans la **Bibliothèque → Poses** (ex. `seated comfortably at a small round cafe table`).
3. **Tenue** : `wearing a cream ribbed knit sweater`
4. **Décor** : `in a sunlit Parisian corner cafe`
5. **Lumière et style photo** : `soft morning window light, 35mm candid photography, natural skin texture, shallow depth of field`

## Réglages recommandés

- **Dimensions** : `896×1152` (vertical 4:5 pour Instagram/TikTok) ou `1024×1024`.
- **Étapes (steps)** : `28` est un bon équilibre qualité/vitesse.
- **Guidage Flux** : `3.5` à `4.5` pour un rendu naturel (trop haut = contraste artificiel).
- **Force du LoRA** : `0.8` à `1.0`. Si le LoRA est laissé sur **Aucun**, le nœud est automatiquement retiré du workflow.
- **Seed** : `-1` pour un tirage aléatoire différent à chaque clic ; figez le nombre pour comparer deux légères variations de prompt.
