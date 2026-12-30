"""Unit and integration tests for Atelier Persona workflow engine, library, and FastAPI server."""

from __future__ import annotations

import base64
import io
import json
import random
import socket
import sys
import threading
import time
import zipfile
from pathlib import Path

import httpx
import pytest
import uvicorn
from fastapi.testclient import TestClient

PANEL_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = PANEL_DIR.parent
sys.path.insert(0, str(PANEL_DIR))

import server  # noqa: E402
from dev import mock_comfy  # noqa: E402
from workflow_engine import (  # noqa: E402
    apply_params,
    build_batch,
    bypass_node,
    get_module,
    load_library,
    load_manifest,
    load_workflow,
    remove_input,
    render_training_yaml,
)


def test_manifest_targets_and_links_valid():
    manifest = load_manifest()
    modules = manifest["modules"]
    assert len(modules) == 6
    for mod in modules:
        wf = load_workflow(mod["workflow"])
        # Every link points to an existing node
        for nid, node in wf.items():
            for in_name, val in node.get("inputs", {}).items():
                if isinstance(val, list) and len(val) == 2:
                    assert str(val[0]) in wf, f"{mod['id']} {nid}.{in_name} -> {val[0]}"
        # Every manifest param target exists in workflow
        for p in mod["params"]:
            target = p.get("target")
            if target:
                tid, tin = str(target[0]), target[1]
                assert tid in wf, f"{mod['id']}.{p['name']} target node {tid} missing"
                assert tin in wf[tid]["inputs"], f"{mod['id']}.{p['name']} input {tin} missing on {tid}"


def test_bypass_node_rewires_lora():
    wf = load_workflow("image_flux_krea.json")
    assert "4" in wf
    assert wf["9"]["inputs"]["model"] == ["4", 0]
    bypass_node(wf, "4", "model")
    assert "4" not in wf
    assert wf["9"]["inputs"]["model"] == ["1", 0]

    # Also through apply_params when lora_name is empty
    mod = get_module("image")
    wf2 = apply_params(load_workflow("image_flux_krea.json"), mod, {"lora_name": "", "seed": -1}, rng=random.Random(1))
    assert "4" not in wf2
    assert wf2["9"]["inputs"]["model"] == ["1", 0]
    assert wf2["9"]["inputs"]["seed"] >= 0


def test_video_remove_start_image():
    mod = get_module("video")
    wf = apply_params(load_workflow("video_wan22_ti2v.json"), mod, {"start_image": ""})
    assert "start_image" not in wf["8"]["inputs"]
    assert "7" not in wf

    # Direct remove_input helper test
    raw = load_workflow("video_wan22_ti2v.json")
    remove_input(raw, "8", "start_image", orphan_nodes=["7"])
    assert "start_image" not in raw["8"]["inputs"]
    assert "7" not in raw


def test_batch_carousel_and_dataset():
    rng = random.Random(42)
    car_mod = get_module("carousel")
    car_wfs = build_batch(
        car_mod,
        {
            "scene": "Sunny cafe",
            "actions": "sipping coffee\nreading a book\nlaughing softly",
            "series_name": "matin_01",
            "seed": 100,
        },
        rng=rng,
    )
    assert len(car_wfs) == 3
    for i, wf in enumerate(car_wfs):
        assert wf["9"]["inputs"]["seed"] == 100 + i
        assert wf["11"]["inputs"]["filename_prefix"] == f"atelier/carousel/matin_01/slide_{i + 1:02d}"
        assert "Sunny cafe" in wf["5"]["inputs"]["text"]

    ds_mod = get_module("dataset")
    ds_wfs = build_batch(
        ds_mod,
        {
            "image": "ref.png",
            "character_name": "maya",
            "count": 20,
            "seed": 500,
        },
        rng=rng,
    )
    assert len(ds_wfs) == 20
    assert ds_wfs[0]["13"]["inputs"]["filename_prefix"] == "atelier/dataset/maya/var_01"
    assert ds_wfs[19]["13"]["inputs"]["filename_prefix"] == "atelier/dataset/maya/var_20"
    assert ds_wfs[19]["11"]["inputs"]["seed"] == 519


def test_library_well_formed():
    lib = load_library()
    assert len(lib["poses"]) >= 40
    required_pose_keys = {"id", "categorie", "titre", "description", "fragment_prompt", "tags"}
    for pose in lib["poses"]:
        assert required_pose_keys.issubset(pose.keys())
    assert len(lib["dataset_prompts"]) == 20
    for key in ("scenes", "tenues", "eclairages", "cadrages", "expressions"):
        assert len(lib[key]) >= 15
    assert len(lib["carousel_templates"]) >= 6
    assert len(lib["video_motions"]) >= 12


def test_training_yaml_render():
    out = render_training_yaml("maya_test", "ohwx_maya", "/workspace/ds", "/workspace/out", 1500)
    assert "maya_test" in out
    assert "ohwx_maya" in out
    assert "1500" in out
    assert "{{" not in out


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def mock_comfy_url():
    port = _find_free_port()
    mock_comfy.JOB_DURATION_SECONDS = 0.05
    config = uvicorn.Config(mock_comfy.app, host="127.0.0.1", port=port, log_level="error")
    srv = uvicorn.Server(config)
    thread = threading.Thread(target=srv.run, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{port}"
    for _ in range(50):
        try:
            if httpx.get(f"{url}/system_stats", timeout=1.0).status_code == 200:
                break
        except Exception:
            time.sleep(0.05)
    yield url
    srv.should_exit = True
    thread.join(timeout=3)


def test_api_routes_against_mock(mock_comfy_url, monkeypatch):
    monkeypatch.setenv("COMFY_URL", mock_comfy_url)
    monkeypatch.delenv("PANEL_PASSWORD", raising=False)
    client = TestClient(server.app)

    r = client.get("/api/status")
    assert r.status_code == 200
    assert r.json()["reachable"] is True
    assert r.json()["missing_models_count"] == 0

    r = client.get("/api/loras")
    assert "persona_demo.safetensors" in r.json()["loras"]

    r = client.get("/api/docs")
    assert len(r.json()["docs"]) == 13
    r = client.get("/api/docs/01-presentation")
    assert r.status_code == 200
    assert "Atelier Persona" in r.json()["html"]
    assert client.get("/api/docs/../../etc/passwd").status_code == 404

    # Upload an image
    r = client.post(
        "/api/upload",
        files={"file": ("sample.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
    )
    assert r.status_code == 200
    assert r.json()["name"].endswith("sample.png")

    # Reject path traversal in /api/view
    assert client.get("/api/view?filename=../secret.png").status_code == 400

    # Run image generation & wait until done
    r = client.post("/api/run/image", json={"prompt": "test portrait", "lora_name": "", "seed": 12})
    assert r.status_code == 200
    pid = r.json()["prompt_ids"][0]
    time.sleep(0.2)

    job = client.get(f"/api/jobs/{pid}").json()
    assert job["status"] == "done"
    assert len(job["outputs"]) == 1
    out_item = job["outputs"][0]

    # Gallery includes output
    gal = client.get("/api/gallery").json()["items"]
    assert any(it["filename"] == out_item["filename"] for it in gal)

    # View proxies PNG bytes
    vr = client.get(
        "/api/view",
        params={"filename": out_item["filename"], "subfolder": out_item["subfolder"], "type": "output"},
    )
    assert vr.status_code == 200
    assert vr.content[:4] == b"\x89PNG"

    # Dataset zip export contains paired image + .txt
    zr = client.post(
        "/api/dataset/export",
        json={
            "trigger": "ohwx_maya",
            "items": [
                {"filename": out_item["filename"], "subfolder": out_item["subfolder"], "type": "output", "caption": "studio portrait"}
            ],
        },
    )
    assert zr.status_code == 200
    with zipfile.ZipFile(io.BytesIO(zr.content), "r") as zf:
        names = set(zf.namelist())
        assert "001.png" in names
        assert "001.txt" in names
        assert zf.read("001.txt").decode("utf-8").startswith("ohwx_maya, studio portrait")


def test_basic_auth_protection(mock_comfy_url, monkeypatch):
    monkeypatch.setenv("COMFY_URL", mock_comfy_url)
    monkeypatch.setenv("PANEL_PASSWORD", "secret123")
    client = TestClient(server.app)

    assert client.get("/api/status").status_code == 401
    token = base64.b64encode(b"atelier:secret123").decode("ascii")
    assert client.get("/api/status", headers={"Authorization": f"Basic {token}"}).status_code == 200
    bad = base64.b64encode(b"atelier:wrong").decode("ascii")
    assert client.get("/api/status", headers={"Authorization": f"Basic {bad}"}).status_code == 401
