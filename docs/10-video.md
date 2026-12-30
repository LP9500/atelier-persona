# 10. Générer des vidéos (Wan 2.2 14B MoE)

Le module **Vidéo** utilise **Wan 2.2 14B MoE** (architecture double expert **High Noise / Low Noise**, licence **Apache-2.0**) accéléré en **4 étapes** grâce aux LoRAs **LightX2V**. La qualité de mouvement et la cohérence faciale sont nettement supérieures au modèle 5B.

Il fonctionne dans deux modes :
- **Image → Vidéo (I2V)** : importez une image de départ (générée par exemple avec Krea 2 Turbo). Le modèle l'anime de manière fluide.
- **Texte → Vidéo (T2V)** : laissez le champ **Image de départ** vide. Le moteur retire automatiquement l'entrée `start_image` et le nœud de chargement.

## Réglages conseillés

- **Résolution** : `640×960` (vertical) ou `960×640` (horizontal) par défaut. Montez à `704×1280` ou `1280×704` si vous disposez de 24 Go+ VRAM.
- **Durée (`length`)** : `81` images à `16 fps` ≈ **5 secondes**. Utilisez de préférence une valeur de la forme `4n + 1` (`49`, `65`, `81`, `121`).
- **Étapes totales MoE (`steps`)** : `4` (réparties automatiquement en 2 étapes High Noise + 2 étapes Low Noise). Vous pouvez monter à `6` ou `8` pour un peu plus de finesse.
- **CFG** : `1.0` (valeur recommandée avec les LoRAs LightX2V).

## Écrire un bon prompt vidéo

Décrivez **le mouvement**, pas seulement le décor :
- Mouvement du sujet (`gently turns head toward camera and smiles`).
- Mouvements secondaires (`natural breeze moving hair and linen shirt`).
- Mouvement de caméra (`subtle handheld push-in` ou `smooth side-tracking shot`).
- Piochez des idées prêtes à l'emploi dans **Bibliothèque → Mouvements vidéo**.
