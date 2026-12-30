"""Unit and integration tests for Atelier Persona v2 workflow engine, library, and FastAPI server."""

from __future__ import annotations

import base64
import io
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
    assert len(modules) == 7
    expected_ids = {"image", "carousel", "edit", "dataset", "video", "motion", "img2prompt"}
    assert {m["id"] for m in modules} == expected_ids

    for mod in modules:
        wf = load_workflow(mod["workflow"])
        # Every link points to an existing node
        for nid, node in wf.items():
            for in_name, val in node.get("inputs", {}).items():
                if isinstance(val, list) and len(val) == 2:
                    assert str(val[0]) in wf, f"{mod['id']} {nid}.{in_name} -> {val[0]}"
        # Every manifest param target(s) exist in workflow
        for p in mod["params"]:
            targets = list(p.get("targets") or [])
            if p.get("target"):
                targets.append(p["target"])
            for target in targets:
                tid, tin = str(target[0]), target[1]
                assert tid in wf, f"{mod['id']}.{p['name']} target node {tid} missing"
                assert tin in wf[tid]["inputs"], f"{mod['id']}.{p['name']} input {tin} missing on {tid}"


def test_krea2_lora_bypass_and_prompt_enhance():
    wf = load_workflow("image_krea2_turbo.json")
    assert "4" in wf
    assert wf["13"]["inputs"]["model"] == ["4", 0]
    bypass_node(wf, "4", "model")
    assert "4" not in wf
    assert wf["13"]["inputs"]["model"] == ["1", 0]

    mod = get_module("image")
    wf2 = apply_params(
        load_workflow("image_krea2_turbo.json"),
        mod,
        {"lora_name": "", "prompt_enhance": True, "seed": -1, "width": 1024, "height": 1536, "steps": 8},
        rng=random.Random(1),
    )
    assert "4" not in wf2
    assert wf2["13"]["inputs"]["model"] == ["1", 0]
    assert wf2["9"]["inputs"]["switch"] is True
    assert wf2["12"]["inputs"]["width"] == 1024
    assert wf2["12"]["inputs"]["height"] == 1536
    assert wf2["13"]["inputs"]["steps"] == 8
    assert wf2["13"]["inputs"]["seed"] >= 0


def test_qwen2511_edit_optional_image2_and_lora():
    mod = get_module("edit")
    # 1-image mode (image2 empty) strips node 9 and removes image2 from both positive/negative encoders
    wf1 = apply_params(
        load_workflow("edit_qwen2511.json"),
        mod,
        {"image": "char.png", "image2": "", "lora_name": ""},
    )
    assert "9" not in wf1
    assert "image2" not in wf1["12"]["inputs"]
    assert "image2" not in wf1["13"]["inputs"]
    assert "5" not in wf1
    assert wf1["6"]["inputs"]["model"] == ["4", 0]

    # 2-image mode keeps node 9 wired to both TextEncodeQwenImageEditPlus nodes
    wf2 = apply_params(
        load_workflow("edit_qwen2511.json"),
        mod,
        {"image": "char.png", "image2": "outfit.png", "lora_name": "persona_demo.safetensors"},
    )
    assert "9" in wf2
    assert wf2["9"]["inputs"]["image"] == "outfit.png"
    assert wf2["12"]["inputs"]["image2"] == ["9", 0]
    assert wf2["13"]["inputs"]["image2"] == ["9", 0]
    assert "5" in wf2
    assert wf2["6"]["inputs"]["model"] == ["5", 0]


def test_wan22_14b_split_steps_and_optional_start_image():
    mod = get_module("video")
    wf = apply_params(
        load_workflow("video_wan22_i2v_14b.json"),
        mod,
        {"start_image": "", "steps": 6, "cfg": 1.5, "seed": 42},
    )
    assert "start_image" not in wf["12"]["inputs"]
    assert "11" not in wf
    assert wf["13"]["inputs"]["steps"] == 6
    assert wf["13"]["inputs"]["start_at_step"] == 0
    assert wf["13"]["inputs"]["end_at_step"] == 3
    assert wf["14"]["inputs"]["steps"] == 6
    assert wf["14"]["inputs"]["start_at_step"] == 3
    assert wf["14"]["inputs"]["end_at_step"] == 6
    assert wf["13"]["inputs"]["cfg"] == 1.5
    assert wf["14"]["inputs"]["cfg"] == 1.5
    assert wf["13"]["inputs"]["noise_seed"] == 42

    motion_mod = get_module("motion")
    mwf = apply_params(
        load_workflow("motion_wan22_fun_control.json"),
        motion_mod,
        {"motion_video": "m.mp4", "reference_image": "r.png", "steps": 8, "cfg": 2.0},
    )
    assert mwf["16"]["inputs"]["steps"] == 8
    assert mwf["16"]["inputs"]["end_at_step"] == 4
    assert mwf["17"]["inputs"]["start_at_step"] == 4
    assert mwf["17"]["inputs"]["end_at_step"] == 8
    assert mwf["16"]["inputs"]["cfg"] == 2.0
    assert mwf["17"]["inputs"]["cfg"] == 2.0

    # Direct remove_input helper test
    raw = load_workflow("video_wan22_i2v_14b.json")
    remove_input(raw, "12", "start_image", orphan_nodes=["11"])
    assert "start_image" not in raw["12"]["inputs"]
    assert "11" not in raw


def test_batch_carousel_and_dataset_24():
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
        assert wf["13"]["inputs"]["seed"] == 100 + i
        assert wf["15"]["inputs"]["filename_prefix"] == f"atelier/carousel/matin_01/slide_{i + 1:02d}"
        assert "Sunny cafe" in wf["5"]["inputs"]["value"]

    ds_mod = get_module("dataset")
    ds_wfs = build_batch(
        ds_mod,
        {
            "image": "ref.png",
            "character_name": "maya",
            "count": 24,
            "seed": 500,
        },
        rng=rng,
    )
    assert len(ds_wfs) == 24
    assert ds_wfs[0]["18"]["inputs"]["filename_prefix"] == "atelier/dataset/maya/var_01"
    assert ds_wfs[23]["18"]["inputs"]["filename_prefix"] == "atelier/dataset/maya/var_24"
    assert ds_wfs[23]["16"]["inputs"]["seed"] == 523
    assert "9" not in ds_wfs[0]


def test_library_well_formed():
    lib = load_library()
    assert len(lib["poses"]) >= 40
    required_pose_keys = {"id", "categorie", "titre", "description", "fragment_prompt", "tags"}
    for pose in lib["poses"]:
        assert required_pose_keys.issubset(pose.keys())
    assert len(lib["dataset_prompts"]) == 24
    categories = {p.get("categorie") for p in lib["dataset_prompts"]}
    assert categories == {"Visage & Angles", "Corps & Poses", "Expressions & Éclairages"}
    for key in ("scenes", "tenues", "eclairages", "cadrages", "expressions"):
        assert len(lib[key]) >= 15
    assert len(lib["carousel_templates"]) >= 6
    assert len(lib["video_motions"]) >= 12


def test_training_yaml_render_krea2():
    turbo = render_training_yaml("maya_test", "ohwx_maya", "/workspace/ds", "/workspace/out", 1500, variant="krea2_turbo")
    assert "maya_test" in turbo
    assert "ohwx_maya" in turbo
    assert "1500" in turbo
    assert "krea/Krea-2-Turbo" in turbo
    assert "krea2_turbo_training_adapter_v1.safetensors" in turbo
    assert "{{" not in turbo

    raw = render_training_yaml("maya_raw", "ohwx_maya", "/workspace/ds", "/workspace/out", 2000, variant="krea2_raw")
    assert "krea/Krea-2-Raw" in raw
    assert "assistant_lora_path" not in raw
    assert "2000" in raw
    assert "{{" not in raw

    with pytest.raises(ValueError):
        render_training_yaml("x", "y", "/ds", "/out", 1000, variant="unknown")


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

    # Run image generation (Krea 2 Turbo) & wait until done
    r = client.post("/api/run/image", json={"prompt": "test portrait", "prompt_enhance": True, "lora_name": "", "seed": 12})
    assert r.status_code == 200
    pid = r.json()["prompt_ids"][0]
    time.sleep(0.2)

    job = client.get(f"/api/jobs/{pid}").json()
    assert job["status"] == "done"
    assert len(job["outputs"]) == 1
    out_item = job["outputs"][0]

    # Run img2prompt (PreviewAny text-only output)
    r_txt = client.post("/api/run/img2prompt", json={"image": "sample.png", "seed": 7})
    assert r_txt.status_code == 200
    pid_txt = r_txt.json()["prompt_ids"][0]
    time.sleep(0.2)
    job_txt = client.get(f"/api/jobs/{pid_txt}").json()
    assert job_txt["status"] == "done"
    assert len(job_txt["texts"]) == 1
    assert "portrait" in job_txt["texts"][0].lower()

    # Training config endpoint (Krea 2 Turbo & Raw)
    tr_resp = client.post("/api/training/config", json={"name": "maya", "trigger": "ohwx_maya", "steps": 1500, "variant": "krea2_turbo"})
    assert tr_resp.status_code == 200
    assert "krea2_lora_config.yaml" in tr_resp.headers["content-disposition"]
    assert "krea/Krea-2-Turbo" in tr_resp.text

    tr_raw = client.post("/api/training/config", json={"name": "maya", "trigger": "ohwx_maya", "steps": 2000, "variant": "krea2_raw"})
    assert tr_raw.status_code == 200
    assert "krea2_raw_lora_config.yaml" in tr_raw.headers["content-disposition"]
    assert "krea/Krea-2-Raw" in tr_raw.text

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


def test_dataset_save_and_training_runner(mock_comfy_url, monkeypatch, tmp_path):
    datasets_dir = tmp_path / "datasets"
    ai_dir = tmp_path / "ai-toolkit"
    loras_dir = tmp_path / "loras"
    out_dir = tmp_path / "lora_out"
    log_dir = tmp_path / "logs"
    ai_dir.mkdir(parents=True)

    monkeypatch.setenv("COMFY_URL", mock_comfy_url)
    monkeypatch.delenv("PANEL_PASSWORD", raising=False)
    monkeypatch.setenv("ATELIER_DATASETS_DIR", str(datasets_dir))
    monkeypatch.setenv("AI_TOOLKIT_DIR", str(ai_dir))
    monkeypatch.setenv("COMFY_LORAS_DIR", str(loras_dir))
    monkeypatch.setenv("ATELIER_LOG_DIR", str(log_dir))
    monkeypatch.delenv("HF_TOKEN", raising=False)

    # Reset in-memory training state
    with server._TRAINING_LOCK:
        server._TRAINING_STATE.update({
            "proc": None,
            "status": "idle",
            "name": "",
            "variant": "krea2_turbo",
            "output_dir": "",
            "log_path": None,
            "copied_lora": "",
            "exit_code": None,
            "error": "",
        })

    client = TestClient(server.app)

    # Generate one image via mock ComfyUI
    r = client.post("/api/run/image", json={"prompt": "studio portrait", "lora_name": "", "seed": 99})
    assert r.status_code == 200
    pid = r.json()["prompt_ids"][0]
    time.sleep(0.2)
    out_item = client.get(f"/api/jobs/{pid}").json()["outputs"][0]

    # Save dataset directly to pod folder
    sr = client.post(
        "/api/dataset/save",
        json={
            "trigger": "ohwx_maya",
            "folder_name": "maya_ds",
            "items": [
                {"filename": out_item["filename"], "subfolder": out_item["subfolder"], "type": "output", "caption": "studio portrait"}
            ],
        },
    )
    assert sr.status_code == 200
    saved = sr.json()
    assert saved["count"] == 1
    ds_path = Path(saved["path"])
    assert (ds_path / "001.png").is_file()
    assert (ds_path / "001.txt").read_text(encoding="utf-8").startswith("ohwx_maya, studio portrait")

    # Status before ai-toolkit & HF_TOKEN
    st0 = client.get("/api/training/status").json()
    assert st0["ai_toolkit_ready"] is False
    assert st0["hf_token_set"] is False

    # Start fails cleanly when ai-toolkit missing
    assert client.post(
        "/api/training/start",
        json={"name": "maya_v1", "trigger": "ohwx_maya", "dataset_path": str(ds_path), "output_dir": str(out_dir)},
    ).status_code == 400

    # Create mock ai-toolkit run.py that produces a safetensors output
    mock_run = ai_dir / "run.py"
    mock_run.write_text(
        "import sys, pathlib, re\n"
        "cfg = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8')\n"
        "name = re.search(r'name:\\s*\"([^\"]+)\"', cfg).group(1)\n"
        "out = re.search(r'training_folder:\\s*\"([^\"]+)\"', cfg).group(1)\n"
        "target = pathlib.Path(out) / name\n"
        "target.mkdir(parents=True, exist_ok=True)\n"
        "(target / f'{name}.safetensors').write_bytes(b'MOCK_LORA_BYTES')\n"
        "print('Mock Krea 2 LoRA training completed!')\n",
        encoding="utf-8",
    )

    # Still fails when HF_TOKEN is missing
    assert client.post(
        "/api/training/start",
        json={"name": "maya_v1", "trigger": "ohwx_maya", "dataset_path": str(ds_path), "output_dir": str(out_dir)},
    ).status_code == 400

    # Now set HF_TOKEN and launch full simulated training run
    monkeypatch.setenv("HF_TOKEN", "hf_test_dummy")
    st1 = client.get("/api/training/status").json()
    assert st1["ai_toolkit_ready"] is True
    assert st1["hf_token_set"] is True

    start_r = client.post(
        "/api/training/start",
        json={
            "name": "maya_v1",
            "trigger": "ohwx_maya",
            "dataset_path": str(ds_path),
            "output_dir": str(out_dir),
            "steps": 1500,
            "variant": "krea2_turbo",
        },
    )
    assert start_r.status_code == 200
    assert start_r.json()["started"] is True

    final_status = None
    for _ in range(40):
        final_status = client.get("/api/training/status").json()
        if not final_status["running"] and final_status["status"] in ("done", "error"):
            break
        time.sleep(0.1)

    assert final_status is not None
    assert final_status["status"] == "done"
    assert final_status["copied_lora"] == "maya_v1.safetensors"
    assert (loras_dir / "maya_v1.safetensors").read_bytes() == b"MOCK_LORA_BYTES"
    assert "Mock Krea 2 LoRA training completed!" in final_status["logs"]


def test_job_progress_ws_events_and_api(mock_comfy_url, monkeypatch):
    monkeypatch.setenv("COMFY_URL", mock_comfy_url)
    monkeypatch.setenv("PANEL_PASSWORD", "")

    pid_single = "test-prog-single-1"
    wf_single = {
        "1": {"class_type": "UNETLoader", "inputs": {}},
        "13": {"class_type": "KSampler", "inputs": {}},
        "14": {"class_type": "VAEDecode", "inputs": {}},
        "15": {"class_type": "SaveImage", "inputs": {}},
    }
    server._register_job_progress(pid_single, wf_single)
    server._handle_comfy_ws_event({"type": "execution_start", "data": {"prompt_id": pid_single}})
    assert server._get_job_progress_snapshot(pid_single, "running")["percent"] >= 5

    server._handle_comfy_ws_event({"type": "executing", "data": {"prompt_id": pid_single, "node": "1"}})
    snap_load = server._get_job_progress_snapshot(pid_single, "running")
    assert snap_load["node_label"] == "Chargement du modèle"

    server._handle_comfy_ws_event({"type": "executing", "data": {"prompt_id": pid_single, "node": "13"}})
    server._handle_comfy_ws_event(
        {"type": "progress", "data": {"prompt_id": pid_single, "node": "13", "value": 4, "max": 8}}
    )
    snap_mid = server._get_job_progress_snapshot(pid_single, "running")
    assert snap_mid["node_label"] == "Génération GPU"
    assert snap_mid["step"] == 4
    assert snap_mid["max_steps"] == 8
    assert 45 <= snap_mid["percent"] <= 60

    server._handle_comfy_ws_event({"type": "executing", "data": {"prompt_id": pid_single, "node": None}})
    snap_done = server._get_job_progress_snapshot(pid_single, "done")
    assert snap_done["percent"] == 100
    assert snap_done["node_label"] == "Terminé"

    # 2-stage MoE progress_state (ComfyUI 0.50+)
    pid_moe = "test-prog-moe-2"
    wf_moe = {
        "1": {"class_type": "UNETLoader", "inputs": {}},
        "13": {"class_type": "KSamplerAdvanced", "inputs": {}},
        "14": {"class_type": "KSamplerAdvanced", "inputs": {}},
        "15": {"class_type": "VAEDecode", "inputs": {}},
    }
    server._register_job_progress(pid_moe, wf_moe)
    server._handle_comfy_ws_event({"type": "execution_start", "data": {"prompt_id": pid_moe}})
    server._handle_comfy_ws_event(
        {
            "type": "progress_state",
            "data": {
                "prompt_id": pid_moe,
                "nodes": {
                    "13": {"value": 4, "max": 4, "state": "finished"},
                    "14": {"value": 2, "max": 4, "state": "running"},
                },
            },
        }
    )
    snap_moe = server._get_job_progress_snapshot(pid_moe, "running")
    assert snap_moe["node_label"] == "Génération GPU"
    assert snap_moe["step"] == 2
    assert snap_moe["max_steps"] == 4
    assert snap_moe["percent"] >= 65

    # Verify /api/jobs/{pid} returns progress dict
    client = TestClient(server.app)
    run_resp = client.post(
        "/api/run/image",
        json={"prompt": "test portrait progress", "batch_size": 1},
    )
    assert run_resp.status_code == 200
    real_pid = run_resp.json()["prompt_ids"][0]
    job_resp = client.get(f"/api/jobs/{real_pid}")
    assert job_resp.status_code == 200
    jdata = job_resp.json()
    assert "progress" in jdata
    for key in ("percent", "step", "max_steps", "node_label", "phase", "elapsed_sec"):
        assert key in jdata["progress"]


def test_pause_resume_local_comfyui_guards():
    assert server._pause_local_comfyui("http://remote-host:8188") is None
    assert server._pause_local_comfyui("https://example.com:8188") is None
    assert server._resume_local_comfyui(None) is None

