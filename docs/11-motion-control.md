# 11. Motion Control (Wan 2.2 14B Fun Control)

Le module **Motion Control** utilise **Wan 2.2 14B Fun Control** (architecture double expert High/Low Noise, licence **Apache-2.0**) avec extraction de contours **Canny** et accélération **LightX2V 4 étapes** pour transférer la gestuelle d'une vidéo de référence vers votre personnage fictif.

> **Rappel éthique** : utilisez uniquement des personnages fictifs adultes et des vidéos dont vous détenez les droits (ou de personnes consentantes).

## Comment procéder

1. Préparez une **courte vidéo de référence** (`.mp4`, 3 à 5 secondes, plan fixe si possible, sujet bien découpé sur un fond simple).
2. Importez la vidéo dans **Vidéo de mouvement de référence**.
3. Importez le **portrait / photo de votre personnage fictif** dans **Image de référence**.
4. Conservez la longueur autour de `81` images (≈ 5 s à 16 fps) et la résolution `576×832` pour un bon compromis vitesse/détail.
5. Ajustez les **seuils Canny** (`0.1` bas / `0.6` haut par défaut) si la silhouette est trop chargée ou trop faible.
6. Choisissez `4` étapes MoE (2 High + 2 Low) avec `CFG = 1.0`, ou `6` / `8` étapes pour affiner les détails.

## Bonnes pratiques

- Privilégiez un éclairage homogène et une silhouette lisible dans la vidéo source (danse douce, geste face caméra, mouvement de cheveux).
- Évitez les coupes rapides ou les foules en arrière-plan qui brouillent les contours Canny.
