# 03. Installation sur RunPod (Cloud)

RunPod permet de louer une carte graphique NVIDIA à la minute dans le navigateur. C'est la solution idéale sur Mac ou sur un PC léger.

## 1. Choisir un GPU et un stockage

- **Images / Édition / Dataset** : RTX 4090 (24 Go) ou RTX A5000 (24 Go) pour un bon rapport vitesse/prix.
- **Vidéo (Wan 2.2) et Entraînement LoRA** : RTX 4090 (24 Go), A6000 ou L40S (48 Go).
- **Network Volume (recommandé)** : créez un volume réseau de **100 Go** monté sur `/workspace`. Vos modèles (~46 Go au complet), datasets et LoRA resteront conservés même quand le pod est supprimé.

## 2. Configurer le pod

1. Choisissez un template **RunPod PyTorch** récent (CUDA 12.x, Python 3.11/3.12).
2. Dans **Edit Template / Expose HTTP Ports**, exposez les ports :
   - `8080` (panneau Atelier Persona)
   - `8188` (ComfyUI, optionnel si vous utilisez le panneau)
3. Déployez le pod et ouvrez le **Web Terminal**.

## 3. Lancer l'installation automatique

Copiez le dépôt `atelier-persona` dans `/workspace` puis exécutez le script idempotent avec un **mot de passe obligatoire** (l'URL HTTP du port 8080 sur RunPod est publique) :

```bash
cd /workspace/atelier-persona
PANEL_PASSWORD="remplacez-par-un-mot-de-passe-solide" ./scripts/runpod_setup.sh image
```

Remplacez `image` par `edit`, `video`, `motion` ou `all` selon vos besoins.

## 4. Accéder au panneau

Dans l'interface RunPod, cliquez sur **Connect → HTTP Service [Port 8080]**.
Votre navigateur vous demandera une authentification HTTP Basic :
- **Identifiant** : libre (ex. `atelier`).
- **Mot de passe** : la valeur exacte de `PANEL_PASSWORD`.

## 5. Suivre les logs et maîtriser les coûts

- Logs ComfyUI : `/workspace/logs/comfyui.log`
- Logs panneau : `/workspace/logs/panel.log`
- **Pensez toujours à arrêter (Stop) ou supprimer (Terminate) votre pod dès que vous avez terminé !** Un pod laissé allumé continue d'être facturé à la minute même sans génération active. Un Network Volume continue d'avoir un léger coût de stockage mensuel.
