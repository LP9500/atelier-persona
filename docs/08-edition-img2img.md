# 08. Édition d'images (Img2Img)

Le module **Édition** utilise `flux1-dev-kontext_fp8_scaled.safetensors` pour modifier une photo existante à partir d'une simple instruction en anglais, tout en préservant l'identité du personnage fictif.

> **Rappel éthique** : modifiez uniquement vos propres créations fictives ou des images de personnes adultes consentantes. Ne réalisez jamais de face swap non consenti ni d'usurpation d'identité.

## Exemples d'instructions efficaces

- **Changer une tenue** :
  `Change the outfit to a tailored navy blazer over a white cotton shirt while keeping the face, identity, pose, and lighting identical.`
- **Changer le décor** :
  `Place the same person in a sunlit Parisian corner cafe terrace, keeping face, hairstyle, and clothing identical.`
- **Ajuster la lumière** :
  `Shift the lighting to warm golden hour sunset coming from the right side, keeping everything else unchanged.`
- **Retirer ou ajouter un objet** :
  `Add a simple ceramic coffee mug in her right hand on the table, natural shadows, keep the rest of the image identical.`

## Réglages conseillés

- **Guidage Flux** : `2.5` (valeur par défaut recommandée pour Kontext).
- **Étapes (steps)** : `20` suffisent généralement.
- **LoRA** : optionnel. Laissez vide si l'image source suffit à garder l'identité du personnage.
