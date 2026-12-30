#!/usr/bin/env python3
"""Validate all Atelier Persona ComfyUI workflows (and engine variants) against a live ComfyUI server."""

from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path
from typing import Any

import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "panel"))

from workflow_engine import apply_params, get_module, load_manifest, load_workflow  # noqa: E402

COMFY_URL = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8188"


def _combo_options(spec: Any) -> list[Any] | None:
    if not isinstance(spec, list) or not spec:
        return None
    first = spec[0]
    if isinstance(first, list):
        return first
    if first == "COMBO" and len(spec) > 1 and isinstance(spec[1], dict):
        return spec[1].get("options", [])
    return None


def _input_type(spec: Any) -> str | None:
    if not isinstance(spec, list) or not spec:
        return None
    first = spec[0]
    if isinstance(first, list) or first == "COMBO":
        return "COMBO"
    return str(first) if isinstance(first, str) else None


def _types_compatible(out_type: str, in_type: str) -> bool:
    if out_type == "*" or in_type == "*":
        return True
    if out_type == in_type:
        return True
    return False


def static_validate(name: str, wf: dict[str, Any], obj_info: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for node_id, node in wf.items():
        ct = node.get("class_type")
        if ct not in obj_info:
            errors.append(f"[{name}] Nœud {node_id} : class_type '{ct}' absent de /object_info")
            continue
        meta = obj_info[ct]
        req = meta.get("input", {}).get("required", {})
        opt = meta.get("input", {}).get("optional", {})
        all_specs = {**req, **opt}
        inputs = node.get("inputs", {})

        for req_name in req:
            if req_name not in inputs:
                errors.append(f"[{name}] Nœud {node_id} ({ct}) : entrée requise '{req_name}' manquante")

        for in_name, val in inputs.items():
            if in_name not in all_specs:
                parent_key = in_name.split(".", 1)[0]
                if "." in in_name and parent_key in all_specs:
                    continue
                errors.append(f"[{name}] Nœud {node_id} ({ct}) : entrée inconnue '{in_name}'")
                continue
            spec = all_specs[in_name]
            expected_type = _input_type(spec)

            if isinstance(val, list) and len(val) == 2:
                src_id, out_idx = str(val[0]), val[1]
                if src_id not in wf:
                    errors.append(f"[{name}] Nœud {node_id}.{in_name} -> nœud source '{src_id}' inexistant")
                    continue
                src_ct = wf[src_id].get("class_type")
                src_meta = obj_info.get(src_ct, {})
                src_outputs = src_meta.get("output", [])
                if not isinstance(out_idx, int) or out_idx < 0 or out_idx >= len(src_outputs):
                    errors.append(
                        f"[{name}] Nœud {node_id}.{in_name} -> sortie [{src_id}, {out_idx}] hors limites (len={len(src_outputs)})"
                    )
                    continue
                out_type = str(src_outputs[out_idx])
                if expected_type and not _types_compatible(out_type, expected_type):
                    errors.append(
                        f"[{name}] Nœud {node_id}.{in_name} attend {expected_type} mais [{src_id}, {out_idx}] produit {out_type}"
                    )
            else:
                options = _combo_options(spec)
                if options is not None and val not in options:
                    errors.append(
                        f"[{name}] Nœud {node_id} ({ct}).{in_name} = {val!r} absent des choix valides (ex: {options[:5]})"
                    )
    return errors


def submit_check(name: str, wf: dict[str, Any], client: httpx.Client) -> list[str]:
    cid = f"validate-{uuid.uuid4().hex[:8]}"
    resp = client.post(f"{COMFY_URL}/prompt", json={"prompt": wf, "client_id": cid})
    data = resp.json() if resp.content else {}
    errors: list[str] = []
    if resp.status_code >= 400 or data.get("error") or data.get("node_errors"):
        errors.append(
            f"[{name}] /prompt HTTP {resp.status_code} : error={json.dumps(data.get('error'))} node_errors={json.dumps(data.get('node_errors'))}"
        )
    # Clear queue / interrupt so dummy model loading errors don't pile up
    client.post(f"{COMFY_URL}/interrupt")
    client.post(f"{COMFY_URL}/queue", json={"clear": True})
    return errors


def main() -> int:
    with httpx.Client(timeout=30.0) as client:
        obj_info = client.get(f"{COMFY_URL}/object_info").json()

        manifest = load_manifest()
        cases: list[tuple[str, dict[str, Any]]] = [
            ("image_krea2_turbo.json", load_workflow("image_krea2_turbo.json")),
            ("edit_qwen2511.json", load_workflow("edit_qwen2511.json")),
            ("video_wan22_i2v_14b.json", load_workflow("video_wan22_i2v_14b.json")),
            ("motion_wan22_fun_control.json", load_workflow("motion_wan22_fun_control.json")),
            ("img2prompt_qwen3vl.json", load_workflow("img2prompt_qwen3vl.json")),
            (
                "image_sans_lora",
                apply_params(load_workflow("image_krea2_turbo.json"), get_module("image", manifest), {"lora_name": ""}),
            ),
            (
                "image_prompt_enhance",
                apply_params(
                    load_workflow("image_krea2_turbo.json"),
                    get_module("image", manifest),
                    {"lora_name": "", "prompt_enhance": True},
                ),
            ),
            (
                "edit_sans_lora_ni_image2",
                apply_params(
                    load_workflow("edit_qwen2511.json"),
                    get_module("edit", manifest),
                    {"lora_name": "", "image2": ""},
                ),
            ),
            (
                "video_texte_vers_video",
                apply_params(
                    load_workflow("video_wan22_i2v_14b.json"),
                    get_module("video", manifest),
                    {"start_image": ""},
                ),
            ),
            (
                "video_6_steps",
                apply_params(
                    load_workflow("video_wan22_i2v_14b.json"),
                    get_module("video", manifest),
                    {"start_image": "start.png", "steps": 6},
                ),
            ),
            (
                "motion_6_steps",
                apply_params(
                    load_workflow("motion_wan22_fun_control.json"),
                    get_module("motion", manifest),
                    {"motion_video": "motion.mp4", "reference_image": "ref.png", "steps": 6},
                ),
            ),
            (
                "img2prompt",
                apply_params(
                    load_workflow("img2prompt_qwen3vl.json"),
                    get_module("img2prompt", manifest),
                    {"image": "input.png"},
                ),
            ),
        ]

        all_errors: list[str] = []
        for label, wf in cases:
            errs = static_validate(label, wf, obj_info)
            if not errs:
                errs = submit_check(label, wf, client)
            if errs:
                print(f"ECHEC : {label}")
                for e in errs:
                    print(f"  - {e}")
                all_errors.extend(errs)
            else:
                print(f"OK    : {label}")

    return 1 if all_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
