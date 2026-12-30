# 04. Modèles et licences

Atelier Persona est un assemblage de code open source (licence **MIT**). Les **modèles IA** que vous téléchargez restent soumis à leurs propres licences. Lisez-les avant toute utilisation commerciale.

| Modèle | Utilisation dans le kit | Licence | Accès Hugging Face |
|---|---|---|---|
| `flux1-krea-dev_fp8_scaled.safetensors` | Images & Carrousels | Licence non commerciale FLUX.1-dev (Black Forest Labs) sur les poids | Public (Comfy-Org) |
| `flux1-dev-kontext_fp8_scaled.safetensors` | Édition Img2Img & Dataset | Licence non commerciale FLUX.1-dev (Black Forest Labs) sur les poids | Public (Comfy-Org) |
| `black-forest-labs/FLUX.1-dev` | Entraînement LoRA (`ai-toolkit`) | Licence non commerciale FLUX.1-dev sur les poids | **Restreint** (`HF_TOKEN` + acceptation) |
| `wan2.2_ti2v_5B_fp16.safetensors` | Vidéo TI2V | **Apache-2.0** | Public (Comfy-Org) |
| `wan2.1_vace_1.3B_fp16.safetensors` | Motion Control (exp.) | **Apache-2.0** | Public (Comfy-Org) |
| `clip_l`, `t5xxl`, `umt5_xxl`, `ae`, `wan VAE` | Encodeurs & VAE | Licences respectives OpenAI/Google/BFL/Wan | Public |

## Points essentiels

- **FLUX.1-dev / Krea-dev / Kontext-dev** : les **poids** sont sous licence non commerciale (vous ne pouvez pas revendre ni héberger le modèle lui-même comme service payant sans licence commerciale dédiée). La licence FLUX.1-dev autorise en général l'usage des **images générées** à titre personnel ou commercial, sous réserve de respecter la loi et les restrictions d'usage (pas d'abus, pas de désinformation, etc.). Vérifiez toujours la version en vigueur de la licence officielle sur Hugging Face.
- **Wan 2.2 / Wan 2.1 VACE** : publiés sous licence **Apache-2.0**, très permissive pour un usage personnel comme commercial.
- **Modèles restreints (*gated*)** : pour entraîner un LoRA avec `ai-toolkit`, créez un compte Hugging Face, acceptez la licence de `black-forest-labs/FLUX.1-dev` puis exportez `HF_TOKEN`.
