# 03. Installation sur RunPod (Cloud)

RunPod permet de louer une carte graphique NVIDIA à la seconde dans le navigateur. C'est la solution idéale sur Mac ou sur un PC léger.

## 1. Choisir un GPU et un stockage

Si la **RTX 4090 (24 Go)** est indisponible, voici les meilleures alternatives (24 Go minimum, 48 Go très confortable pour la vidéo et le LoRA) :

| GPU | VRAM | Usage conseillé |
|---|---|---|
| **A40** | 48 Go | Meilleur équilibre budget + confort (tout passe sans erreur mémoire) |
| **RTX A6000** | 48 Go | Très bonne alternative à l'A40 |
| **RTX A5000** | 24 Go | Option économique pour images et dataset |
| **RTX 3090** | 24 Go | Bonne alternative à la 4090 si disponible |
| **L40 / L40S** | 48 Go | Très rapide pour l'entraînement LoRA et la vidéo |
| **RTX 5090** | 32 Go | Remplaçante directe de la 4090, très rapide |

### Stockage recommandé : Global Volume (100 Go gratuits)

Créez un **Global Volume** dans RunPod (**Storage → New storage → Global volume**) :
- Les **100 premiers Go de stockage sont gratuits** (tous les modèles du kit tiennent largement dedans : ~28 Go pour Image + Édition, ~46 Go au complet).
- Il est **multi-régions** : vous pouvez l'attacher à n'importe quel pod *Secure Cloud*, quel que soit le datacenter qui a un GPU disponible.
- Il est monté automatiquement sur `/workspace-global`. Le script `runpod_setup.sh` le détecte tout seul, y télécharge les modèles et crée les liens symboliques vers `/workspace/ComfyUI/models/`.

**Deux points d'attention avec le Global Volume :**
1. **Gardez les logiciels et l'entraînement en cours sur `/workspace`** (disque local du pod, 30–40 Go suffisent) : `ComfyUI`, `ai-toolkit`, les environnements Python et le dossier `output_dir` pendant l'entraînement fonctionnent bien mieux sur le disque local. Copiez simplement le `.safetensors` final dans `/workspace-global/models/loras/`.
2. **Conservez un petit solde positif (> 0 \$)** : le stockage jusqu'à 100 Go est gratuit, mais les requêtes lecture/écriture sont facturées à l'usage (fractions de centime). Si le solde tombe à 0 \$, RunPod supprime le Global Volume après 15 jours.

*(Alternative : un Network Volume classique de 100 Go monté sur `/workspace`, utile pour de l'écriture intensive mais payant au Go réservé et attaché à un seul datacenter.)*

## 2. Configurer le pod

1. Choisissez un template **RunPod PyTorch** récent (CUDA 12.x, Python 3.11/3.12).
2. Attachez votre **Global Volume** (monté sur `/workspace-global`) et gardez un **Volume Disk** local de 30–40 Go.
3. Dans **Edit Template / Expose HTTP Ports**, exposez les ports :
   - `8080` (panneau Atelier Persona)
   - `8188` (ComfyUI, optionnel si vous utilisez le panneau)
4. Déployez le pod et ouvrez le **Web Terminal**.

## 3. Lancer l'installation automatique

Clonez le dépôt `atelier-persona` dans `/workspace` puis exécutez le script idempotent avec un **mot de passe obligatoire** (l'URL HTTP du port 8080 sur RunPod est publique). Vous pouvez passer un ou plusieurs profils (`image`, `edit`, `video`, `motion` ou `all`) :

```bash
cd /workspace
git clone https://github.com/LP9500/atelier-persona.git atelier-persona
cd /workspace/atelier-persona
PANEL_PASSWORD="remplacez-par-un-mot-de-passe-solide" ./scripts/runpod_setup.sh image edit
```

Si `/workspace-global` est présent, les modèles sont automatiquement stockés dans `/workspace-global/models/` et reliés à `/workspace/ComfyUI/models/`.

## 4. Accéder au panneau

Dans l'interface RunPod, cliquez sur **Connect → HTTP Service [Port 8080]**.
Votre navigateur vous demandera une authentification HTTP Basic :
- **Identifiant** : libre (ex. `atelier`).
- **Mot de passe** : la valeur exacte de `PANEL_PASSWORD`.

## 5. Suivre les logs et maîtriser les coûts

- Logs ComfyUI : `/workspace/logs/comfyui.log`
- Logs panneau : `/workspace/logs/panel.log`
- **Pensez toujours à arrêter (Stop) puis supprimer (Terminate) votre pod dès que vous avez terminé !** Un pod laissé allumé continue d'être facturé à la seconde même sans génération active. Avant de supprimer le pod, vérifiez que vos créations et vos fichiers `.safetensors` sont sauvegardés (localement ou dans `/workspace-global/models/loras/`).
