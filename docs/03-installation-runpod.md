# 03. Installation et Template RunPod (Cloud GPU)

RunPod permet de louer une carte graphique NVIDIA à la seconde directement depuis votre navigateur (idéal sur Mac, PC portable ou si vous avez moins de 24 Go de VRAM).

Atelier Persona v2 propose désormais **deux façons de déployer sur RunPod** :
- **Option A (recommandée — 1 clic)** : créer votre **Template RunPod** basé sur l'image Docker `ghcr.io/lp9500/atelier-persona:latest` (PyTorch 2.8 + CUDA 12.8 + ComfyUI + panneau v2 préinstallés).
- **Option B (immédiate sans image custom)** : déployer le template officiel **RunPod PyTorch** et lancer une seule commande.

---

## 1. Choisir un GPU et un stockage persistant

### Quel GPU choisir pour la v2 ?

| GPU | VRAM | Usage conseillé |
|---|---|---|
| **RTX 5090** | 32 Go | Très rapide sur Krea 2, Qwen-Edit 2511 et Wan 2.2 14B (CUDA 12.8 natif) |
| **RTX 4090** | 24 Go | Excellent rapport vitesse/prix pour tous les modules v2 |
| **A40** | 48 Go | Budget maîtrisé + 48 Go VRAM (vidéo 14B et entraînement LoRA sans OOM) |
| **L40 / L40S** | 48 Go | Très rapide pour Wan 2.2 14B et l'entraînement LoRA Krea 2 |
| **RTX A6000** | 48 Go | Bonne alternative à l'A40 |
| **RTX A5000 / 3090** | 24 Go | Option économique pour Krea 2, Carrousels, `img2prompt` et Dataset |

### Tailles des modèles v2 à prévoir sur le stockage

| Profils choisis (`PROFILES`) | Modules couverts | Espace disque |
|---|---|---|
| `image` | Images (Krea 2 Turbo), Carrousel, `img2prompt` | ~18 Go |
| `image edit` *(défaut recommandé)* | + Édition multi-ref & Dataset 24 vues (Qwen-Edit 2511) | ~46 Go |
| `image edit video` | + Vidéo Wan 2.2 14B I2V/T2V (4 étapes) | ~83 Go |
| `all` | Tous les workflows (+ Motion Control 14B Fun Control) | ~112 Go |

### Créer un Global Volume (100 Go gratuits)

1. Dans RunPod, allez dans **Storage → New Storage → Global Volume** (ou **Network Volume** de 150 Go si vous voulez le profil `all` complet).
2. Un **Global Volume** offre **100 Go gratuits**, fonctionne dans toutes les régions *Secure Cloud* et se monte automatiquement sur `/workspace-global` (parfait pour `image edit` = ~46 Go ou `image edit video` = ~83 Go).
3. Les scripts d'Atelier Persona détectent automatiquement `/workspace-global` (sinon `/workspace`), y stockent `models/` et `output/`, et créent les liens symboliques vers `/opt/ComfyUI`.
4. **Important** : gardez toujours un petit solde positif (> 0 \$) sur RunPod pour éviter la suppression automatique du Global Volume après 15 jours d'inactivité.

---

## 2. Option A — Créer le Template RunPod 1-clic (recommandé)

L'image Docker `ghcr.io/lp9500/atelier-persona:latest` est compilée automatiquement par GitHub Actions (`.github/workflows/docker-runpod.yml`) à chaque mise à jour de la branche `main`.

> **Première fois uniquement** : sur GitHub, ouvrez l'onglet **Packages** de votre compte `LP9500` → `atelier-persona` → **Package settings → Change visibility → Public** afin que RunPod puisse télécharger l'image sans identifiants.

### Champs exacts du Template RunPod

Dans la console RunPod, cliquez sur **Templates → New Template** (type **Pod**) et remplissez :

| Champ RunPod | Valeur exacte |
|---|---|
| **Template Name** | `Atelier Persona v2 (Krea 2 + Wan 2.2 14B)` |
| **Container Image** | `ghcr.io/lp9500/atelier-persona:latest` |
| **Container Disk** | `20` GB |
| **Volume Disk** | `30` GB *(ou `0` GB si vous attachez un Network Volume sur `/workspace`)* |
| **Volume Mount Path** | `/workspace` |
| **Expose HTTP Ports** | `8080,8188` |
| **Expose TCP Ports** | `22` *(optionnel, pour SSH)* |
| **Container Start Command** | *(laisser vide — utilise automatiquement `/opt/atelier-persona/scripts/runpod_entrypoint.sh`)* |

### Variables d'environnement du Template

Ajoutez ces variables dans la section **Environment Variables** :

| Clé | Valeur exemple | Rôle |
|---|---|---|
| `PANEL_PASSWORD` | `un-mot-de-passe-long` | Mot de passe HTTP Basic du panneau (port `8080`). Si omis, un mot de passe aléatoire est généré et affiché dans les logs du conteneur. |
| `ATELIER_PROFILES` / `PROFILES` | `image edit lora-train` | Profils téléchargés / installés automatiquement au démarrage (`image`, `edit`, `video`, `motion`, `lora-train`, `all`, ou `none`). `lora-train` installe `ostris/ai-toolkit` en arrière-plan pour l'entraînement LoRA 1-clic. |
| `HF_TOKEN` | `hf_...` *(requis pour LoRA)* | Token Hugging Face (lecture) après acceptation de la licence sur `https://huggingface.co/krea/Krea-2-Turbo`. |
| `AUTO_UPDATE_COMFY` | `false` *(optionnel)* | Passez à `true` pour exécuter `git pull` sur ComfyUI à chaque démarrage. |

Cliquez sur **Save Template**.

### Déployer un Pod en 1 clic

1. Allez dans **Pods → Deploy**.
2. Sélectionnez votre GPU (ex. **RTX 4090**, **RTX 5090** ou **A40**).
3. Cliquez sur **Change Template** et sélectionnez **Atelier Persona v2 (Krea 2 + Wan 2.2 14B + LoRA)**.
4. Attachez votre **Global Volume** (ou Network Volume) et cliquez sur **Deploy On-Demand**.
5. Après ~30 secondes, cliquez sur **Connect → HTTP Service [Port 8080]**.
   - **Identifiant** : libre (ex. `atelier`).
   - **Mot de passe** : votre `PANEL_PASSWORD`.
6. Les modèles demandés et `ai-toolkit` (si `lora-train` est actif) s'installent automatiquement en arrière-plan. Cliquez sur **Actualiser** dans le panneau jusqu'à ce que les modules passent au vert (**Prêt**).

---

## 3. Option B — Sans image custom (Template RunPod PyTorch officiel)

Si vous ne voulez pas utiliser GHCR, déployez le template officiel **RunPod PyTorch** (CUDA 12.8+ / PyTorch 2.8+) avec :
- **Container Disk** : `45` GB, **Volume Disk** : `50` GB + votre **Global Volume** attaché.
- **Expose HTTP Ports** : `8080,8188`.

Une fois le pod démarré, ouvrez le **Web Terminal** et collez :

```bash
git clone https://github.com/LP9500/atelier-persona.git /opt/atelier-persona
cd /opt/atelier-persona
PANEL_PASSWORD="remplacez-par-un-mot-de-passe-solide" HF_TOKEN="hf_VOTRE_TOKEN" ./scripts/runpod_setup.sh image edit lora-train
```

Remplacez `image edit lora-train` par `image edit video lora-train` ou `all` selon vos besoins.

---

## 4. Suivre les logs, entraîner un LoRA et maîtriser les coûts

### Journaux en temps réel (Web Terminal)

- Panneau web : `tail -f /tmp/atelier-logs/panel.log`
- ComfyUI : `tail -f /tmp/atelier-logs/comfyui.log`
- Installation `ai-toolkit` : `tail -f /tmp/atelier-logs/ai-toolkit-install.log`
- Entraînement LoRA en direct : `tail -f /tmp/atelier-logs/training.log`
- Téléchargement des modèles (Option A) : `tail -f /tmp/atelier-logs/downloads.log`

### Ajouter un profil plus tard sur un pod déjà lancé

```bash
/opt/atelier-persona/scripts/download_models.sh --profile video --comfy-dir /workspace-global
```
*(Remplacez `/workspace-global` par `/workspace` si vous utilisez un Network Volume classique, puis cliquez sur **Actualiser** dans le panneau.)*

### Arrêter le pod en fin de session

- **Arrêtez (Stop) puis supprimez (Terminate)** votre pod dès que vous avez terminé : RunPod facture le GPU à la seconde tant que le pod tourne.
- Vos modèles et sorties générées restent en sécurité sur `/workspace-global` (ou `/workspace`) pour votre prochaine session.
