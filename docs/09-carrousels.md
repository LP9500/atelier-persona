# 09. Créer des carrousels

Un carrousel cohérent raconte une petite scène en **4 à 6 photos** (même personnage, même tenue, même lieu, même lumière, mais une attitude différente sur chaque image).

## Comment utiliser le module Carrousel

1. Ouvrez **Carrousel** dans le menu de gauche.
2. Choisissez éventuellement un **Modèle de carrousel rapide** dans la liste déroulante (chargé depuis `library/prompts.json`) ou rédigez votre propre **Scène commune**.
3. Dans **Actions par slide**, écrivez **une action par ligne**. Chaque ligne génère une image distincte numérotée `slide_01`, `slide_02`, etc.
4. Utilisez un **Nom de série** explicite (ex. `cafe_matin`) et sélectionnez votre LoRA si vous en avez un.
5. Cliquez sur **Lancer la génération**.

## Astuce de cohérence

- Utilisez une **seed de base fixe** (ex. `4200`) : le moteur applique automatiquement `seed + i` à chaque diapositive, ce qui facilite la reproduction de la série.
- Gardez une description de tenue **identique et précise** dans le champ *Scène commune*.
