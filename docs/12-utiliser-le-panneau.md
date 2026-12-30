# 12. Utiliser le panneau de contrôle

Le panneau **Atelier Persona** regroupe tous vos workflows ComfyUI dans une interface web claire en français.

## Navigation

- **Accueil** : indique si ComfyUI est joignable, la VRAM détectée et les modèles manquants par module (avec la commande `download_models.sh` prête à copier).
- **Modules de création** (*Images*, *Carrousel*, *Édition*, *Dataset*, *Vidéo*, *Motion*) : formulaires générés automatiquement depuis `workflows/manifest.json`.
- **Entraînement LoRA** : génère et télécharge votre fichier YAML pour `ostris/ai-toolkit`.
- **Galerie** : affiche les images et vidéos sorties de ComfyUI, permet de filtrer par module, d'ouvrir un aperçu grand format et d'exporter une sélection en `.zip` dataset (image + `.txt`).
- **Bibliothèque** : recherche dans les poses, scènes, tenues, éclairages, cadrages, expressions et mouvements vidéo avec boutons **Copier** et **Utiliser dans le générateur**.
- **Tutoriels** : accès direct à ces 13 guides.

## Variables d'environnement utiles

| Variable | Défaut | Rôle |
|---|---|---|
| `COMFY_URL` | `http://127.0.0.1:8188` | Adresse du serveur ComfyUI |
| `PANEL_HOST` | `127.0.0.1` | Interface d'écoute (`0.0.0.0` sur RunPod uniquement avec mot de passe) |
| `PANEL_PORT` | `8080` | Port HTTP du panneau |
| `PANEL_PASSWORD` | *(vide)* | Active l'authentification HTTP Basic sur toutes les routes |

## Sécurité

- Par défaut, le panneau écoute uniquement en local (`127.0.0.1`).
- Ne l'exposez **jamais** sur internet (`0.0.0.0` ou port public RunPod) sans définir `PANEL_PASSWORD`.
- Les noms de fichiers sont filtrés contre les traversées de chemin (`..`) et les uploads sont limités à 500 Mo.
