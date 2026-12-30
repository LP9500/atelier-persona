# 08. Édition d'images (Img2Img multi-référence)

Le module **Édition** utilise **Qwen-Image-Edit 2511** (`qwen_image_edit_2511_fp8mixed.safetensors`) accéléré par le LoRA **Lightning 4 étapes**. Il accepte **1 ou 2 images de référence** (`Picture 1` et `Picture 2` optionnelle) tout en préservant l'identité de votre personnage fictif.

> **Rappel éthique** : modifiez uniquement vos propres créations fictives ou des images de personnes adultes consentantes. Ne réalisez jamais de face swap non consenti ni d'usurpation d'identité.

## Mode 1 image (modification par instruction)

Laissez **Image de référence 2** vide (le moteur retire automatiquement l'entrée optionnelle) :
- **Changer une tenue** :
  `Change the outfit to a tailored navy blazer over a white cotton shirt while keeping the face, identity, pose, and lighting identical.`
- **Changer le décor** :
  `Place the same person in a sunlit Parisian corner cafe terrace, keeping face, hairstyle, and clothing identical.`
- **Ajuster la lumière** :
  `Shift the lighting to warm golden hour sunset coming from the right side, keeping everything else unchanged.`

## Mode 2 images (multi-référence : tenue ou placement produit)

Importez l'image du personnage dans **Picture 1** et la tenue ou l'objet dans **Picture 2**, puis citez-les explicitement :
- **Essayer une tenue** :
  `Dress the adult person from Picture 1 in the outfit shown in Picture 2 while keeping face, identity, pose, and background identical.`
- **Placement produit** :
  `Have the adult person from Picture 1 naturally hold the ceramic bottle shown in Picture 2 with realistic shadows and fingers, keeping face and lighting identical.`

## Réglages conseillés

- **Étapes (steps)** : `4` (grâce au LoRA Lightning 4 étapes intégré).
- **CFG** : `1.0` (valeur recommandée avec Lightning).
- **LoRA personnage** : optionnel. Laissez vide si `Picture 1` suffit à garder l'identité du personnage.
