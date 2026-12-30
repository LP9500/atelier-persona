# 05. Créer son personnage et son dataset

Pour obtenir un personnage fictif adulte parfaitement cohérent, la qualité du dataset est déterminante. Atelier Persona v2 génère jusqu'à **24 variations structurées** à partir d'une seule photo de référence grâce à **Qwen-Image-Edit 2511** + **Lightning 4 étapes**.

## Étape 1 : Créer le portrait de référence (100 % fictif)

1. Ouvrez le module **Images** (Krea 2 Turbo).
2. Laissez le **LoRA** sur **Aucun (désactivé)**.
3. Décrivez clairement un personnage fictif adulte (âge, traits, cheveux, tenue neutre, fond gris clair uni, lumière studio douce).
4. Activez éventuellement **Enrichir automatiquement le prompt (Qwen3-VL local)** si votre description est courte.
5. Générez quelques essais en `1024×1280` (8 étapes suffisent) et choisissez un portrait net, de face, sans lunettes de soleil ni ombres dures.

## Étape 2 : Générer les 24 variations du dataset

1. Ouvrez le module **Dataset**.
2. Importez le portrait choisi dans **Portrait de référence**.
3. Donnez un nom court (ex. `maya`) et conservez `count = 24` et `steps = 4` (accéléré par Lightning).
4. Cliquez sur **Lancer la génération** : le moteur soumet automatiquement les **24 instructions** organisées en 3 catégories équilibrées :
   - **Visage & Angles** (8 vues) : face neutre, trois-quarts gauche/droit, profils gauche/droit, gros plan, plongée et contre-plongée.
   - **Corps & Poses** (8 vues) : plan taille, plein pied face/trois-quarts, plan américain, assis, marche, par-dessus l'épaule, appuyé contre un mur.
   - **Expressions & Éclairages** (8 vues) : sourires, rire spontané, surprise, regard pensif, fenêtre latérale, heure dorée, lampe chaude.

## Étape 3 : Trier et exporter le `.zip`

1. Ouvrez la **Galerie** et filtrez sur **Dataset**.
2. Cochez uniquement les meilleures images (15 à 24 photos nettes sans défauts de mains ni dérive faciale).
3. Saisissez votre **mot déclencheur** unique (ex. `ohwx_maya`) puis cliquez sur **Exporter en zip dataset**.
4. L'archive contient chaque image numérotée (`001.png`, `002.png`…) accompagnée de sa légende (`001.txt`, `002.txt`…) préfixée par votre mot déclencheur.
