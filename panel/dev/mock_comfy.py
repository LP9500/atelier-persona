"""Mock ComfyUI server for local UI development and automated tests (port 8189)."""

from __future__ import annotations

import base64
import struct
import time
import uuid
import zlib
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response

app = FastAPI(title="Mock ComfyUI")

JOB_DURATION_SECONDS = 2.0

_JOBS: dict[str, dict[str, Any]] = {}
_UPLOADED: dict[str, bytes] = {}
_INTERRUPTED = False

MODEL_CHOICES = {
    "UNETLoader": {
        "unet_name": [
            "krea2_turbo_fp8_scaled.safetensors",
            "qwen_image_edit_2511_fp8mixed.safetensors",
            "wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors",
            "wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors",
            "wan2.2_fun_control_high_noise_14B_fp8_scaled.safetensors",
            "wan2.2_fun_control_low_noise_14B_fp8_scaled.safetensors",
        ]
    },
    "CLIPLoader": {
        "clip_name": [
            "qwen3vl_4b_fp8_scaled.safetensors",
            "qwen_2.5_vl_7b_fp8_scaled.safetensors",
            "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
        ],
    },
    "VAELoader": {
        "vae_name": [
            "qwen_image_vae.safetensors",
            "wan_2.1_vae.safetensors",
        ],
    },
    "LoraLoaderModelOnly": {
        "lora_name": [
            "Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors",
            "wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors",
            "wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors",
            "persona_demo.safetensors",
        ],
    },
}


def _make_png(width: int = 320, height: int = 400, seed: int = 0) -> bytes:
    """Generate a valid RGB PNG using only Python stdlib (gradient + warm coral accent)."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw = bytearray()
    shift = (seed * 37) % 100
    for y in range(height):
        raw.append(0)
        fy = y / max(height - 1, 1)
        for x in range(width):
            fx = x / max(width - 1, 1)
            r = int(28 + 185 * (0.65 * fx + 0.35 * (1 - fy))) % 256
            g = int(24 + 85 * fy + shift * 0.4) % 256
            b = int(38 + 75 * (1 - fx) + shift * 0.3) % 256
            # Draw a subtle centered circular silhouette
            dx = (x - width / 2) / (width * 0.28)
            dy = (y - height * 0.42) / (height * 0.24)
            if dx * dx + dy * dy < 1.0:
                r = min(255, r + 40)
                g = min(255, g + 28)
                b = min(255, b + 20)
            raw.extend((r, g, b))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), level=6))
        + chunk(b"IEND", b"")
    )


def _extract_prefix(prompt: dict[str, Any]) -> tuple[str, bool, bool]:
    has_text_only = False
    for node in prompt.values():
        ct = node.get("class_type", "")
        if ct == "SaveVideo":
            return node.get("inputs", {}).get("filename_prefix", "atelier/video"), True, False
        if ct == "SaveImage":
            return node.get("inputs", {}).get("filename_prefix", "atelier/image"), False, False
        if ct == "PreviewAny":
            has_text_only = True
    if has_text_only:
        return "atelier/img2prompt", False, True
    return "atelier/image", False, False


def _refresh_jobs() -> None:
    now = time.monotonic()
    for job in _JOBS.values():
        if job["status"] == "running" and now >= job["finish_at"]:
            job["status"] = "done"


@app.get("/system_stats")
async def system_stats() -> dict[str, Any]:
    return {
        "system": {
            "os": "mock-linux",
            "comfyui_version": "0.25.0+mock",
            "pytorch_version": "2.6.0+mock",
        },
        "devices": [
            {
                "name": "GPU simulé (Mock ComfyUI)",
                "type": "cuda",
                "vram_total": 24 * 1024**3,
                "vram_free": 20 * 1024**3,
            }
        ],
    }


@app.get("/object_info")
async def object_info() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for cls, inputs in MODEL_CHOICES.items():
        out[cls] = {
            "input": {
                "required": {k: [v] for k, v in inputs.items()},
                "optional": {},
            }
        }
    return out


@app.get("/object_info/{node_class}")
async def object_info_single(node_class: str) -> dict[str, Any]:
    info = await object_info()
    if node_class not in info:
        return {}
    return {node_class: info[node_class]}


@app.post("/prompt")
async def post_prompt(request: Request) -> dict[str, Any]:
    body = await request.json()
    prompt = body.get("prompt")
    if not isinstance(prompt, dict) or not prompt:
        return {"error": {"message": "Prompt invalide"}, "node_errors": {}}

    pid = f"mock-{uuid.uuid4().hex[:10]}"
    prefix, is_video, is_text = _extract_prefix(prompt)
    parts = prefix.split("/")
    subfolder = "/".join(parts[:-1])
    stem = parts[-1]
    ext = ".mp4" if is_video else ".png"
    filename = f"{stem}_{len(_JOBS) + 1:04d}_{ext}"
    seed_val = len(_JOBS) + 1

    _JOBS[pid] = {
        "status": "running",
        "finish_at": time.monotonic() + JOB_DURATION_SECONDS,
        "subfolder": subfolder,
        "filename": filename,
        "is_video": is_video,
        "is_text": is_text,
        "seed": seed_val,
        "prompt": prompt,
    }
    return {"prompt_id": pid, "number": len(_JOBS), "node_errors": {}}


@app.get("/queue")
async def get_queue() -> dict[str, Any]:
    _refresh_jobs()
    running = [[i, pid, j["prompt"], {}, []] for i, (pid, j) in enumerate(_JOBS.items()) if j["status"] == "running"]
    return {"queue_running": running, "queue_pending": []}


def _history_entry(pid: str, job: dict[str, Any]) -> dict[str, Any]:
    if job.get("is_text"):
        return {
            "prompt": [0, pid, job["prompt"], {}, []],
            "outputs": {
                "out": {
                    "text": [
                        "Natural candid portrait of an adult woman in her late twenties wearing a cream knit sweater in a sunlit Parisian cafe, soft morning window light, shallow depth of field, authentic skin texture, 35mm photography"
                    ]
                }
            },
            "status": {"status_str": "success", "completed": True, "messages": []},
        }
    key = "images" if not job["is_video"] else "videos"
    return {
        "prompt": [0, pid, job["prompt"], {}, []],
        "outputs": {
            "out": {
                key: [
                    {
                        "filename": job["filename"],
                        "subfolder": job["subfolder"],
                        "type": "output",
                    }
                ]
            }
        },
        "status": {"status_str": "success", "completed": True, "messages": []},
    }


@app.get("/history")
async def get_history(max_items: int = Query(default=200)) -> dict[str, Any]:
    _refresh_jobs()
    done = [(pid, j) for pid, j in _JOBS.items() if j["status"] == "done"]
    done = done[-max_items:]
    return {pid: _history_entry(pid, j) for pid, j in done}


@app.get("/history/{prompt_id}")
async def get_history_single(prompt_id: str) -> dict[str, Any]:
    _refresh_jobs()
    job = _JOBS.get(prompt_id)
    if not job or job["status"] != "done":
        return {}
    return {prompt_id: _history_entry(prompt_id, job)}


@app.post("/upload/image")
async def upload_image(
    image: UploadFile = File(...),
    overwrite: str = Form(default="true"),
    type: str = Form(default="input"),
) -> dict[str, Any]:
    data = await image.read()
    name = image.filename or f"upload_{uuid.uuid4().hex[:6]}.png"
    _UPLOADED[name] = data
    return {"name": name, "subfolder": "", "type": type}


@app.get("/view")
async def view_file(
    filename: str = Query(...),
    subfolder: str = Query(default=""),
    type: str = Query(default="output"),
) -> Response:
    if type == "input" and filename in _UPLOADED:
        media = "video/mp4" if filename.endswith(".mp4") else "image/png"
        return Response(content=_UPLOADED[filename], media_type=media)

    if filename.endswith(".mp4"):
        # Minimal placeholder bytes for mock video requests
        fake_mp4 = base64.b64decode("AAAAIGZ0eXBpc29tAAACAGlzb21pc28yYXZjMW1wNDE=")
        return Response(content=fake_mp4, media_type="video/mp4")

    seed = sum(ord(c) for c in filename)
    return Response(content=_make_png(320, 400, seed=seed), media_type="image/png")


@app.post("/interrupt")
async def interrupt() -> dict[str, Any]:
    global _INTERRUPTED
    _INTERRUPTED = True
    for job in _JOBS.values():
        if job["status"] == "running":
            job["status"] = "done"
    return {"ok": True}
