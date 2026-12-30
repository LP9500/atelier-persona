# Atelier Persona v2 — Image Docker prête pour RunPod (ComfyUI + Panneau web FR)
# Compatible GPU NVIDIA Ampere, Ada, Hopper et Blackwell (RTX 3090 / 4090 / 5090 / A40 / L40S / A6000)
FROM runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    APP_DIR=/opt \
    COMFY_DIR=/opt/ComfyUI \
    REPO_ROOT=/opt/atelier-persona \
    LOG_DIR=/tmp/atelier-logs \
    PROFILES="image edit"

# Outils système requis (téléchargement HF, vidéo FFmpeg, OpenCV/Canny)
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    wget \
    curl \
    ffmpeg \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# 1. Installer ComfyUI dans /opt/ComfyUI (disque rapide du conteneur)
RUN git clone --depth 1 https://github.com/comfyanonymous/ComfyUI.git /opt/ComfyUI \
    && pip install --no-input -r /opt/ComfyUI/requirements.txt

# 2. Copier Atelier Persona v2 et installer les dépendances du panneau
COPY . /opt/atelier-persona
RUN pip install --no-input -r /opt/atelier-persona/panel/requirements.txt \
    && chmod +x /opt/atelier-persona/scripts/*.sh

WORKDIR /opt/atelier-persona

EXPOSE 8080 8188

CMD ["/opt/atelier-persona/scripts/runpod_entrypoint.sh"]
