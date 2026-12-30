"""FastAPI backend for Atelier Persona control panel."""

from __future__ import annotations

import base64
import io
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import uuid
import zipfile
from pathlib import Path
from typing import Any

import httpx
import markdown as md_lib
from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, Response, StreamingResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from workflow_engine import (
    ROOT_DIR,
    build_batch,
    get_module,
    load_library,
    load_manifest,
    render_training_yaml,
    sanitize_filename,
    sanitize_prefix,
    sanitize_subfolder,
)

DOCS_DIR = ROOT_DIR / "docs"
STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_UPLOAD_BYTES = 500 * 1024 * 1024  # 500 Mo
ALLOWED_UPLOAD_EXTS = {
    ".png", ".jpg", ".jpeg", ".webp", ".bmp",
    ".mp4", ".mov", ".webm", ".mkv", ".avi",
}

DOC_CATALOG: list[tuple[str, str]] = [
    ("01-presentation", "01. Présentation du kit"),
    ("02-installation-windows-nvidia", "02. Installation locale (Windows / NVIDIA)"),
    ("03-installation-runpod", "03. Installation sur RunPod (Cloud)"),
    ("04-modeles-et-licences", "04. Modèles et licences"),
    ("05-creer-son-personnage-dataset", "05. Créer son personnage et son dataset"),
    ("06-entrainer-son-lora", "06. Entraîner son LoRA"),
    ("07-generer-des-images", "07. Générer des images"),
    ("08-edition-img2img", "08. Édition d'images (Img2Img)"),
    ("09-carrousels", "09. Créer des carrousels"),
    ("10-video", "10. Générer des vidéos"),
    ("11-motion-control", "11. Motion Control (Wan 2.2 14B)"),
    ("12-utiliser-le-panneau", "12. Utiliser le panneau de contrôle"),
    ("13-bonnes-pratiques-ethique-legal", "13. Bonnes pratiques, éthique et légal"),
]
DOC_SLUGS = {slug: title for slug, title in DOC_CATALOG}

_security = HTTPBasic(auto_error=False)


def get_comfy_url() -> str:
    return os.environ.get("COMFY_URL", "http://127.0.0.1:8188").rstrip("/")


def require_auth(credentials: HTTPBasicCredentials | None = Depends(_security)) -> None:
    expected_pw = os.environ.get("PANEL_PASSWORD", "")
    if not expected_pw:
        return
    if credentials is None or not secrets.compare_digest(credentials.password, expected_pw):
        raise HTTPException(
            status_code=401,
            detail="Authentification requise.",
            headers={"WWW-Authenticate": 'Basic realm="Atelier Persona"'},
        )


def _extract_choice_list(object_info: dict[str, Any], node_class: str, input_name: str) -> list[str]:
    node = object_info.get(node_class, {})
    req = node.get("input", {}).get("required", {})
    opt = node.get("input", {}).get("optional", {})
    spec = req.get(input_name) or opt.get(input_name)
    if not spec or not isinstance(spec, list):
        return []
    first = spec[0]
    if isinstance(first, list):
        return [str(x) for x in first]
    if first == "COMBO" and len(spec) > 1 and isinstance(spec[1], dict):
        return [str(x) for x in spec[1].get("options", [])]
    return []


def _guess_module_from_prefix(prefix: str) -> str:
    p = prefix.lower()
    if "dataset" in p:
        return "dataset"
    if "carousel" in p or "carrousel" in p:
        return "carousel"
    if "edit" in p:
        return "edit"
    if "motion" in p:
        return "motion"
    if "video" in p:
        return "video"
    return "image"


def _is_video_filename(name: str) -> bool:
    return Path(name).suffix.lower() in {".mp4", ".webm", ".mov", ".mkv", ".avi", ".gif"}


app = FastAPI(title="Atelier Persona", version="2.0.0")


@app.middleware("http")
async def basic_auth_middleware(request: Request, call_next):
    expected_pw = os.environ.get("PANEL_PASSWORD", "")
    if expected_pw:
        auth_header = request.headers.get("Authorization", "")
        ok = False
        if auth_header.startswith("Basic "):
            try:
                decoded = base64.b64decode(auth_header[6:]).decode("utf-8")
                _, sep, pwd = decoded.partition(":")
                if sep and secrets.compare_digest(pwd, expected_pw):
                    ok = True
            except Exception:
                ok = False
        if not ok:
            return Response(
                content="Authentification requise.",
                status_code=401,
                headers={"WWW-Authenticate": 'Basic realm="Atelier Persona"'},
            )
    return await call_next(request)


@app.get("/api/status", dependencies=[Depends(require_auth)])
async def api_status() -> dict[str, Any]:
    comfy_url = get_comfy_url()
    manifest = load_manifest()
    result: dict[str, Any] = {
        "comfy_url": comfy_url,
        "reachable": False,
        "system_stats": None,
        "modules": [],
        "missing_models_count": 0,
        "error": None,
    }

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            stats_resp = await client.get(f"{comfy_url}/system_stats")
            stats_resp.raise_for_status()
            stats = stats_resp.json()
            info_resp = await client.get(f"{comfy_url}/object_info")
            info_resp.raise_for_status()
            obj_info = info_resp.json()
    except Exception as exc:
        result["error"] = f"ComfyUI injoignable ({exc.__class__.__name__})"
        for mod in manifest.get("modules", []):
            result["modules"].append({
                "id": mod["id"],
                "label": mod["label"],
                "profile": mod.get("profile", mod["id"]),
                "ready": False,
                "models": [
                    {"file": m["file"], "present": False}
                    for m in mod.get("required_models", [])
                ],
            })
        return result

    result["reachable"] = True
    result["system_stats"] = stats

    missing_unique: set[str] = set()
    for mod in manifest.get("modules", []):
        model_statuses = []
        ready = True
        for m in mod.get("required_models", []):
            choices = _extract_choice_list(obj_info, m["node_class"], m["input"])
            present = m["file"] in choices
            if not present:
                ready = False
                missing_unique.add(m["file"])
            model_statuses.append({"file": m["file"], "present": present})
        result["modules"].append({
            "id": mod["id"],
            "label": mod["label"],
            "profile": mod.get("profile", mod["id"]),
            "ready": ready,
            "models": model_statuses,
        })
    result["missing_models_count"] = len(missing_unique)
    result["missing_models"] = sorted(missing_unique)
    return result


@app.get("/api/modules", dependencies=[Depends(require_auth)])
async def api_modules() -> dict[str, Any]:
    return load_manifest()


@app.get("/api/loras", dependencies=[Depends(require_auth)])
async def api_loras() -> dict[str, Any]:
    comfy_url = get_comfy_url()
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{comfy_url}/object_info/LoraLoaderModelOnly")
            resp.raise_for_status()
            data = resp.json()
            loras = _extract_choice_list(data, "LoraLoaderModelOnly", "lora_name")
            return {"loras": loras}
    except Exception:
        return {"loras": []}


@app.post("/api/upload", dependencies=[Depends(require_auth)])
async def api_upload(file: UploadFile = File(...)) -> dict[str, Any]:
    orig_name = Path(file.filename or "upload.png").name
    ext = Path(orig_name).suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Format non pris en charge ({ext}). Formats acceptés : images et vidéos courantes.",
        )

    safe_name = f"{uuid.uuid4().hex[:10]}_{orig_name}"
    safe_name = sanitize_filename(safe_name)

    content = bytearray()
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        content.extend(chunk)
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Fichier trop volumineux (limite 500 Mo).")

    comfy_url = get_comfy_url()
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            files = {"image": (safe_name, bytes(content), file.content_type or "application/octet-stream")}
            data = {"overwrite": "true", "type": "input"}
            resp = await client.post(f"{comfy_url}/upload/image", files=files, data=data)
            resp.raise_for_status()
            payload = resp.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Échec de l'envoi vers ComfyUI : {exc}") from exc

    return {
        "name": payload.get("name", safe_name),
        "subfolder": payload.get("subfolder", ""),
        "type": payload.get("type", "input"),
    }


@app.post("/api/run/{module_id}", dependencies=[Depends(require_auth)])
async def api_run(module_id: str, request: Request) -> dict[str, Any]:
    try:
        module = get_module(module_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    try:
        params = await request.json()
        if not isinstance(params, dict):
            raise ValueError("Corps JSON attendu (objet).")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Paramètres invalides : {exc}") from exc

    try:
        workflows = build_batch(module, params)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    client_id = f"atelier-{uuid.uuid4().hex[:12]}"
    comfy_url = get_comfy_url()
    prompt_ids: list[str] = []

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            for wf in workflows:
                resp = await client.post(
                    f"{comfy_url}/prompt",
                    json={"prompt": wf, "client_id": client_id},
                )
                body = resp.json() if resp.content else {}
                if resp.status_code >= 400 or body.get("error") or body.get("node_errors"):
                    detail = body.get("error") or body.get("node_errors") or resp.text
                    raise HTTPException(status_code=400, detail=f"ComfyUI a refusé le workflow : {detail}")
                pid = body.get("prompt_id")
                if not pid:
                    raise HTTPException(status_code=502, detail="ComfyUI n'a pas retourné de prompt_id.")
                prompt_ids.append(pid)
    except HTTPException:
        raise
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"ComfyUI injoignable : {exc}") from exc

    return {
        "module": module_id,
        "client_id": client_id,
        "count": len(prompt_ids),
        "prompt_ids": prompt_ids,
    }


def _collect_outputs(entry: dict[str, Any], prompt_id: str, prefix_hint: str = "") -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    outputs = entry.get("outputs", {}) or {}
    for _, node_out in outputs.items():
        if not isinstance(node_out, dict):
            continue
        for _, val in node_out.items():
            if not isinstance(val, list):
                continue
            for obj in val:
                if not isinstance(obj, dict) or "filename" not in obj:
                    continue
                fname = str(obj["filename"])
                sub = str(obj.get("subfolder", ""))
                ftype = str(obj.get("type", "output"))
                items.append({
                    "prompt_id": prompt_id,
                    "filename": fname,
                    "subfolder": sub,
                    "type": ftype,
                    "media_type": "video" if _is_video_filename(fname) else "image",
                    "module": _guess_module_from_prefix(f"{sub}/{fname}/{prefix_hint}"),
                })
    return items


def _collect_texts(entry: dict[str, Any]) -> list[str]:
    texts: list[str] = []
    outputs = entry.get("outputs", {}) or {}
    for _, node_out in outputs.items():
        if not isinstance(node_out, dict):
            continue
        raw_texts = node_out.get("text")
        if isinstance(raw_texts, list):
            for t in raw_texts:
                s = str(t).strip()
                if s:
                    texts.append(s)
        elif isinstance(raw_texts, str) and raw_texts.strip():
            texts.append(raw_texts.strip())
    return texts


@app.get("/api/jobs/{prompt_id}", dependencies=[Depends(require_auth)])
async def api_job(prompt_id: str) -> dict[str, Any]:
    try:
        sanitize_filename(prompt_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Identifiant de job invalide.") from exc

    comfy_url = get_comfy_url()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            hist_resp = await client.get(f"{comfy_url}/history/{prompt_id}")
            hist_resp.raise_for_status()
            hist = hist_resp.json()
            if prompt_id in hist:
                entry = hist[prompt_id]
                status_info = entry.get("status", {}) or {}
                status_str = status_info.get("status_str", "success")
                if status_str == "error":
                    return {
                        "prompt_id": prompt_id,
                        "status": "error",
                        "outputs": [],
                        "texts": [],
                        "messages": status_info.get("messages", []),
                    }
                return {
                    "prompt_id": prompt_id,
                    "status": "done",
                    "outputs": _collect_outputs(entry, prompt_id),
                    "texts": _collect_texts(entry),
                }

            queue_resp = await client.get(f"{comfy_url}/queue")
            queue_resp.raise_for_status()
            queue = queue_resp.json()
            running = queue.get("queue_running", []) or []
            pending = queue.get("queue_pending", []) or []

            for item in running:
                if len(item) > 1 and item[1] == prompt_id:
                    return {"prompt_id": prompt_id, "status": "running", "outputs": []}
            for idx, item in enumerate(pending):
                if len(item) > 1 and item[1] == prompt_id:
                    return {
                        "prompt_id": prompt_id,
                        "status": "pending",
                        "position": idx + 1,
                        "outputs": [],
                    }
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"ComfyUI injoignable : {exc}") from exc

    return {"prompt_id": prompt_id, "status": "unknown", "outputs": []}


@app.get("/api/gallery", dependencies=[Depends(require_auth)])
async def api_gallery(module: str | None = Query(default=None)) -> dict[str, Any]:
    comfy_url = get_comfy_url()
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(f"{comfy_url}/history", params={"max_items": 200})
            resp.raise_for_status()
            history = resp.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"ComfyUI injoignable : {exc}") from exc

    items: list[dict[str, Any]] = []
    # History keys are usually insertion-ordered; reverse to show newest first.
    for pid, entry in reversed(list(history.items())):
        if not isinstance(entry, dict):
            continue
        collected = _collect_outputs(entry, pid)
        for out in collected:
            if module and module != "all" and out["module"] != module:
                continue
            items.append(out)

    return {"items": items}


@app.get("/api/view", dependencies=[Depends(require_auth)])
async def api_view(
    filename: str = Query(...),
    subfolder: str = Query(default=""),
    type: str = Query(default="output"),
) -> StreamingResponse:
    try:
        safe_file = sanitize_filename(filename)
        safe_sub = sanitize_subfolder(subfolder)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if type not in {"output", "input", "temp"}:
        raise HTTPException(status_code=400, detail="Paramètre 'type' invalide.")

    comfy_url = get_comfy_url()
    params = {"filename": safe_file, "subfolder": safe_sub, "type": type}
    client = httpx.AsyncClient(timeout=60.0)
    try:
        req = client.build_request("GET", f"{comfy_url}/view", params=params)
        resp = await client.send(req, stream=True)
        if resp.status_code >= 400:
            await resp.aclose()
            await client.aclose()
            raise HTTPException(status_code=resp.status_code, detail="Média introuvable dans ComfyUI.")
    except HTTPException:
        raise
    except httpx.HTTPError as exc:
        await client.aclose()
        raise HTTPException(status_code=502, detail=f"ComfyUI injoignable : {exc}") from exc

    content_type = resp.headers.get("content-type", "application/octet-stream")

    async def body_stream():
        try:
            async for chunk in resp.aiter_bytes():
                yield chunk
        finally:
            await resp.aclose()
            await client.aclose()

    return StreamingResponse(body_stream(), media_type=content_type)


@app.post("/api/interrupt", dependencies=[Depends(require_auth)])
async def api_interrupt() -> dict[str, Any]:
    comfy_url = get_comfy_url()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(f"{comfy_url}/interrupt")
            resp.raise_for_status()
            return {"ok": True}
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"ComfyUI injoignable : {exc}") from exc


@app.get("/api/library", dependencies=[Depends(require_auth)])
async def api_library() -> dict[str, Any]:
    return load_library()


@app.get("/api/docs", dependencies=[Depends(require_auth)])
async def api_docs() -> dict[str, Any]:
    docs = []
    for slug, title in DOC_CATALOG:
        path = DOCS_DIR / f"{slug}.md"
        docs.append({"slug": slug, "title": title, "available": path.exists()})
    return {"docs": docs}


@app.get("/api/docs/{slug}", dependencies=[Depends(require_auth)])
async def api_doc_detail(slug: str) -> dict[str, Any]:
    if slug not in DOC_SLUGS:
        raise HTTPException(status_code=404, detail="Tutoriel introuvable.")
    path = DOCS_DIR / f"{slug}.md"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Fichier de tutoriel manquant.")
    raw = path.read_text(encoding="utf-8")
    html = md_lib.markdown(raw, extensions=["fenced_code", "tables", "toc"])
    return {"slug": slug, "title": DOC_SLUGS[slug], "html": html}


class DatasetItem(BaseModel):
    filename: str
    subfolder: str = ""
    type: str = "output"
    caption: str = ""


class DatasetExportRequest(BaseModel):
    trigger: str = Field(..., min_length=1, max_length=64)
    items: list[DatasetItem] = Field(..., min_length=1, max_length=100)


@app.post("/api/dataset/export", dependencies=[Depends(require_auth)])
async def api_dataset_export(payload: DatasetExportRequest) -> Response:
    comfy_url = get_comfy_url()
    trigger = payload.trigger.strip()
    lib = load_library()
    default_captions = [p.get("caption", "") for p in lib.get("dataset_prompts", [])]

    buf = io.BytesIO()
    async with httpx.AsyncClient(timeout=30.0) as client:
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for idx, item in enumerate(payload.items, start=1):
                try:
                    safe_file = sanitize_filename(item.filename)
                    safe_sub = sanitize_subfolder(item.subfolder)
                except ValueError as exc:
                    raise HTTPException(status_code=400, detail=str(exc)) from exc
                if item.type not in {"output", "input", "temp"}:
                    raise HTTPException(status_code=400, detail="Type de média invalide.")

                resp = await client.get(
                    f"{comfy_url}/view",
                    params={"filename": safe_file, "subfolder": safe_sub, "type": item.type},
                )
                if resp.status_code >= 400:
                    raise HTTPException(
                        status_code=404,
                        detail=f"Impossible de récupérer {safe_file} depuis ComfyUI.",
                    )
                ext = Path(safe_file).suffix.lower() or ".png"
                stem = f"{idx:03d}"
                zf.writestr(f"{stem}{ext}", resp.content)
                desc = item.caption.strip() or (
                    default_captions[(idx - 1) % len(default_captions)] if default_captions else "portrait"
                )
                zf.writestr(f"{stem}.txt", f"{trigger}, {desc}\n")

    buf.seek(0)
    return Response(
        content=buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="atelier_dataset.zip"'},
    )


_SAFE_NAME_RE = re.compile(r"[^a-zA-Z0-9_-]+")
_DATASET_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def get_datasets_dir() -> Path:
    env_dir = os.environ.get("ATELIER_DATASETS_DIR", "").strip()
    if env_dir:
        return Path(env_dir)
    for candidate in (Path("/workspace-global/datasets"), Path("/workspace/datasets")):
        if candidate.parent.is_dir() and os.access(candidate.parent, os.W_OK):
            return candidate
    return ROOT_DIR / "datasets"


def get_ai_toolkit_dir() -> Path:
    env_dir = os.environ.get("AI_TOOLKIT_DIR", "").strip()
    return Path(env_dir) if env_dir else Path("/opt/ai-toolkit")


def get_loras_dir() -> Path:
    env_dir = os.environ.get("COMFY_LORAS_DIR", "").strip()
    if env_dir:
        return Path(env_dir)
    for candidate in (
        Path("/workspace-global/models/loras"),
        Path("/workspace/models/loras"),
        Path("/opt/ComfyUI/models/loras"),
        ROOT_DIR / "ComfyUI" / "models" / "loras",
    ):
        if candidate.is_dir():
            return candidate
    return ROOT_DIR / "ComfyUI" / "models" / "loras"


def get_log_dir() -> Path:
    env_dir = os.environ.get("ATELIER_LOG_DIR", "").strip()
    return Path(env_dir) if env_dir else Path("/tmp/atelier-logs")


def _tail_lines(path: Path | None, max_lines: int = 80) -> str:
    if not path or not path.is_file():
        return ""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(lines[-max_lines:])
    except OSError:
        return ""


_TRAINING_LOCK = threading.Lock()
_TRAINING_STATE: dict[str, Any] = {
    "proc": None,
    "status": "idle",
    "name": "",
    "variant": "krea2_turbo",
    "output_dir": "",
    "log_path": None,
    "copied_lora": "",
    "exit_code": None,
    "error": "",
}


class DatasetSaveRequest(BaseModel):
    trigger: str = Field(..., min_length=1, max_length=64)
    items: list[DatasetItem] = Field(..., min_length=1, max_length=100)
    folder_name: str = ""


@app.post("/api/dataset/save", dependencies=[Depends(require_auth)])
async def api_dataset_save(payload: DatasetSaveRequest) -> dict[str, Any]:
    comfy_url = get_comfy_url()
    trigger = payload.trigger.strip()
    raw_folder = (payload.folder_name or trigger).strip()
    safe_folder = _SAFE_NAME_RE.sub("_", raw_folder).strip("_") or "persona_v1"
    dest_dir = get_datasets_dir() / safe_folder
    dest_dir.mkdir(parents=True, exist_ok=True)

    lib = load_library()
    default_captions = [p.get("caption", "") for p in lib.get("dataset_prompts", [])]

    async with httpx.AsyncClient(timeout=30.0) as client:
        for idx, item in enumerate(payload.items, start=1):
            try:
                safe_file = sanitize_filename(item.filename)
                safe_sub = sanitize_subfolder(item.subfolder)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            if item.type not in {"output", "input", "temp"}:
                raise HTTPException(status_code=400, detail="Type de média invalide.")

            resp = await client.get(
                f"{comfy_url}/view",
                params={"filename": safe_file, "subfolder": safe_sub, "type": item.type},
            )
            if resp.status_code >= 400:
                raise HTTPException(
                    status_code=404,
                    detail=f"Impossible de récupérer {safe_file} depuis ComfyUI.",
                )
            ext = Path(safe_file).suffix.lower() or ".png"
            stem = f"{idx:03d}"
            (dest_dir / f"{stem}{ext}").write_bytes(resp.content)
            desc = item.caption.strip() or (
                default_captions[(idx - 1) % len(default_captions)] if default_captions else "portrait"
            )
            (dest_dir / f"{stem}.txt").write_text(f"{trigger}, {desc}\n", encoding="utf-8")

    return {
        "path": str(dest_dir),
        "count": len(payload.items),
        "trigger": trigger,
        "name": safe_folder,
    }


def _copy_best_lora(output_dir: Path, safe_name: str) -> str:
    search_dirs = [output_dir / safe_name, output_dir]
    candidates: list[Path] = []
    exact_match: Path | None = None
    for d in search_dirs:
        if not d.is_dir():
            continue
        for p in d.rglob("*.safetensors"):
            if not p.is_file():
                continue
            candidates.append(p)
            if p.name == f"{safe_name}.safetensors":
                exact_match = p
    chosen = exact_match or (max(candidates, key=lambda p: p.stat().st_mtime) if candidates else None)
    if chosen is None:
        return ""
    loras_dir = get_loras_dir()
    loras_dir.mkdir(parents=True, exist_ok=True)
    target = loras_dir / chosen.name
    shutil.copy2(chosen, target)
    return target.name


def _monitor_training(proc: subprocess.Popen[Any], log_fh: Any, safe_name: str, output_dir: Path) -> None:
    try:
        rc = proc.wait()
    finally:
        try:
            log_fh.close()
        except Exception:
            pass

    copied = ""
    err_msg = ""
    if rc == 0:
        try:
            copied = _copy_best_lora(output_dir, safe_name)
        except Exception as exc:
            err_msg = f"Copie du LoRA impossible : {exc}"

    with _TRAINING_LOCK:
        if _TRAINING_STATE.get("proc") is proc:
            _TRAINING_STATE["proc"] = None
            _TRAINING_STATE["exit_code"] = rc
            if _TRAINING_STATE["status"] == "stopped":
                pass
            elif rc == 0:
                _TRAINING_STATE["status"] = "done"
                _TRAINING_STATE["copied_lora"] = copied
                _TRAINING_STATE["error"] = err_msg
            else:
                _TRAINING_STATE["status"] = "error"
                _TRAINING_STATE["error"] = f"Entraînement terminé avec le code {rc}. Consultez le journal ci-dessous."


class TrainingConfigRequest(BaseModel):
    name: str = "persona_v1"
    trigger: str = "ohwx_persona"
    dataset_path: str = "/workspace/datasets/persona_v1"
    output_dir: str = "/workspace/lora_output"
    steps: int = 1500
    variant: str = "krea2_turbo"


@app.get("/api/training/status", dependencies=[Depends(require_auth)])
async def api_training_status() -> dict[str, Any]:
    ai_dir = get_ai_toolkit_dir()
    ai_ready = (ai_dir / "run.py").is_file()
    hf_token_set = bool(os.environ.get("HF_TOKEN", "").strip())
    with _TRAINING_LOCK:
        proc = _TRAINING_STATE.get("proc")
        running = proc is not None and proc.poll() is None
        status = _TRAINING_STATE["status"] if running or _TRAINING_STATE["status"] != "running" else "idle"
        return {
            "ai_toolkit_ready": ai_ready,
            "ai_toolkit_dir": str(ai_dir),
            "hf_token_set": hf_token_set,
            "datasets_dir": str(get_datasets_dir()),
            "loras_dir": str(get_loras_dir()),
            "running": running,
            "status": status,
            "name": _TRAINING_STATE["name"],
            "variant": _TRAINING_STATE["variant"],
            "output_dir": _TRAINING_STATE["output_dir"],
            "copied_lora": _TRAINING_STATE["copied_lora"],
            "exit_code": _TRAINING_STATE["exit_code"],
            "error": _TRAINING_STATE["error"],
            "logs": _tail_lines(_TRAINING_STATE["log_path"]),
        }


@app.post("/api/training/start", dependencies=[Depends(require_auth)])
async def api_training_start(payload: TrainingConfigRequest) -> dict[str, Any]:
    ai_dir = get_ai_toolkit_dir()
    run_py = ai_dir / "run.py"
    if not run_py.is_file():
        raise HTTPException(
            status_code=400,
            detail=f"ai-toolkit introuvable dans {ai_dir}. Lancez ./scripts/install_ai_toolkit.sh ou redémarrez le pod avec lora-train.",
        )
    if not os.environ.get("HF_TOKEN", "").strip():
        raise HTTPException(
            status_code=400,
            detail="Variable HF_TOKEN absente. Ajoutez votre token Hugging Face (après acceptation de la licence Krea 2).",
        )
    ds_dir = Path(payload.dataset_path.strip())
    if not ds_dir.is_dir():
        raise HTTPException(status_code=400, detail=f"Dossier dataset introuvable : {ds_dir}")
    images = [p for p in ds_dir.iterdir() if p.is_file() and p.suffix.lower() in _DATASET_IMAGE_EXTS]
    if not images:
        raise HTTPException(status_code=400, detail=f"Aucune image trouvée dans {ds_dir}.")

    with _TRAINING_LOCK:
        proc = _TRAINING_STATE.get("proc")
        if proc is not None and proc.poll() is None:
            raise HTTPException(status_code=409, detail="Un entraînement LoRA est déjà en cours.")

    try:
        yaml_text = render_training_yaml(
            name=payload.name,
            trigger=payload.trigger,
            dataset_path=str(ds_dir),
            output_dir=payload.output_dir,
            steps=payload.steps,
            variant=payload.variant,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    safe_name = _SAFE_NAME_RE.sub("_", (payload.name or "persona_v1").strip()).strip("_") or "persona_v1"
    out_dir = Path(payload.output_dir.strip() or "/workspace/lora_output")
    out_dir.mkdir(parents=True, exist_ok=True)
    log_dir = get_log_dir()
    log_dir.mkdir(parents=True, exist_ok=True)
    yaml_path = log_dir / f"lora_{safe_name}.yaml"
    yaml_path.write_text(yaml_text, encoding="utf-8")
    log_path = log_dir / "training.log"

    # Best-effort VRAM release from ComfyUI before training
    comfy_url = get_comfy_url()
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(f"{comfy_url}/free", json={"unload_models": True, "free_memory": True})
    except Exception:
        pass

    venv_py = ai_dir / ".venv" / "bin" / "python"
    py_bin = str(venv_py) if venv_py.is_file() and os.access(venv_py, os.X_OK) else sys.executable

    log_fh = open(log_path, "w", encoding="utf-8")
    try:
        new_proc = subprocess.Popen(
            [py_bin, str(run_py), str(yaml_path)],
            cwd=str(ai_dir),
            stdout=log_fh,
            stderr=subprocess.STDOUT,
            env=os.environ.copy(),
        )
    except Exception as exc:
        log_fh.close()
        raise HTTPException(status_code=500, detail=f"Impossible de démarrer ai-toolkit : {exc}") from exc

    with _TRAINING_LOCK:
        _TRAINING_STATE.update({
            "proc": new_proc,
            "status": "running",
            "name": safe_name,
            "variant": payload.variant,
            "output_dir": str(out_dir),
            "log_path": log_path,
            "copied_lora": "",
            "exit_code": None,
            "error": "",
        })

    threading.Thread(target=_monitor_training, args=(new_proc, log_fh, safe_name, out_dir), daemon=True).start()
    return {
        "started": True,
        "name": safe_name,
        "variant": payload.variant,
        "yaml_path": str(yaml_path),
        "log_path": str(log_path),
    }


@app.post("/api/training/stop", dependencies=[Depends(require_auth)])
async def api_training_stop() -> dict[str, Any]:
    with _TRAINING_LOCK:
        proc = _TRAINING_STATE.get("proc")
        if proc is None or proc.poll() is not None:
            return {"stopped": False, "status": _TRAINING_STATE["status"]}
        _TRAINING_STATE["status"] = "stopped"
    try:
        proc.terminate()
        try:
            proc.wait(timeout=5.0)
        except subprocess.TimeoutExpired:
            proc.kill()
    except Exception:
        pass
    return {"stopped": True, "status": "stopped"}


@app.post("/api/training/config", dependencies=[Depends(require_auth)])
async def api_training_config(payload: TrainingConfigRequest) -> PlainTextResponse:
    try:
        yaml_text = render_training_yaml(
            name=payload.name,
            trigger=payload.trigger,
            dataset_path=payload.dataset_path,
            output_dir=payload.output_dir,
            steps=payload.steps,
            variant=payload.variant,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    fname = "krea2_raw_lora_config.yaml" if payload.variant == "krea2_raw" else "krea2_lora_config.yaml"
    return PlainTextResponse(
        content=yaml_text,
        media_type="application/x-yaml",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", response_class=HTMLResponse, dependencies=[Depends(require_auth)])
async def index_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
