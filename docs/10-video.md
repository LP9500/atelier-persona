# 10. Générer des vidéos

Le module **Vidéo** utilise **Wan 2.2 TI2V 5B** (`wan2.2_ti2v_5B_fp16.safetensors`, licence **Apache-2.0**). Il fonctionne dans deux modes :

- **Image → Vidéo (I2V)** : importez une image de départ (générée par exemple avec Flux Krea). Le modèle l'anime de manière fluide.
- **Texte → Vidéo (T2V)** : laissez le champ **Image de départ** vide. Le moteur retire automatiquement l'entrée `start_image` et le nœud de chargement.

## Réglages conseillés

- **Résolution** : `704×1280` (format vertical) ou `1280×704` (horizontal). Sur un GPU plus modeste, commencez par `480×832` pour tester rapidement.
- **Durée (`length`)** : `121` images à `24 fps` ≈ **5 secondes**. Doit idéalement suivre la formule `4n + 1` (ex. `49`, `81`, `121`).
- **Étapes (steps)** : `20`.
- **CFG** : `5.0`.

## Écrire un bon prompt vidéo

Décrivez **le mouvement**, pas seulement le décor :
- Mouvement du sujet (`gently turns head toward camera and smiles`).
- Mouvements secondaires (`natural breeze moving hair and linen shirt`).
- Mouvement de caméra (`subtle handheld push-in` ou `smooth side-tracking shot`).
- Piochez des idées prêtes à l'emploi dans **Bibliothèque → Mouvements vidéo**.
