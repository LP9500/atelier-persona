# 05. Créer son personnage et son dataset

Pour obtenir un personnage cohérent sur des centaines de photos, il faut commencer par un **portrait de référence très propre**, puis générer une vingtaine de variations pour entraîner un LoRA.

## Étape 1 : Générer le portrait de référence (fictif et adulte)

Ouvrez le module **Générateur d'images** sans LoRA et décrivez précisément votre personnage fictif :
- Âge adulte clair (ex. *woman in her late twenties*, *man in his early thirties*).
- Traits distinctifs stables : forme du visage, couleur et coupe de cheveux, couleur des yeux, petites imperfections naturelles (taches de rousseur, grain de peau).
- Fond simple et lumière uniforme (ex. *plain light grey studio backdrop, soft diffused daylight*).

Générez plusieurs essais et choisissez **1 image** où le visage est parfaitement net, bien éclairé et sans défaut.

## Étape 2 : Produire le dataset avec Flux Kontext

1. Ouvrez le module **Générateur de dataset**.
2. Importez votre portrait de référence.
3. Donnez un nom court au personnage (ex. `maya_v1`).
4. Laissez **20 variations** et cliquez sur **Lancer la génération**.

Le module envoie automatiquement 20 instructions de la bibliothèque (`library/prompts.json`) couvrant : face neutre, sourires, 3/4 gauche et droit, profils gauche et droit, gros plan, plan taille, plein pied, rire, surprise, et différentes lumières.

## Étape 3 : Trier et exporter au format `ai-toolkit`

1. Ouvrez la **Galerie** et filtrez sur **Dataset**.
2. Cochez uniquement les meilleures images (entre **14 et 20**) : écartez celles dont le visage change trop ou dont les mains/yeux sont déformés.
3. Saisissez votre mot déclencheur (*trigger word*), par exemple `ohwx_maya`.
4. Cliquez sur **Exporter en zip dataset**.

Le fichier `.zip` téléchargé contient des paires numérotées (`001.png` + `001.txt`, `002.png` + `002.txt`…) prêtes pour l'entraînement.
