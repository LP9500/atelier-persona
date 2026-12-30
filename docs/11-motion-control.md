# 11. Motion Control (expérimental)

> **Statut : expérimental.** Ce workflow utilise **Wan 2.1 VACE 1.3B** (Apache-2.0) avec extraction de contours **Canny**. La fidélité du visage et des mains peut varier selon la qualité de la vidéo de référence.

> **Rappel éthique** : utilisez uniquement des personnages fictifs adultes et des vidéos dont vous détenez les droits (ou de personnes consentantes).

## Comment procéder

1. Préparez une **courte vidéo de référence** (`.mp4`, 3 à 5 secondes, plan fixe si possible, sujet bien découpé sur un fond simple).
2. Importez la vidéo dans **Vidéo de mouvement de référence**.
3. Importez le **portrait / photo de votre personnage fictif** dans **Image de référence**.
4. Gardez la longueur autour de `81` images (≈ 5 s à 16 fps) et la résolution native `480×832` pour limiter la VRAM et les artefacts.
5. Ajustez **Force du contrôle** (`0.8` à `1.0`) : plus elle est élevée, plus la silhouette suit les contours Canny de la vidéo source.

## Limites connues

- Les mouvements très rapides ou les plans avec plusieurs personnes donnent rarement de bons résultats.
- Le modèle 1.3B est léger et rapide, mais moins détaillé qu'un pipeline vidéo complet haute résolution.
