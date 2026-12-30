"""Pure, testable workflow manipulation engine for Atelier Persona."""

from __future__ import annotations

import copy
import json
import random
import re
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = ROOT_DIR / "workflows"
LIBRARY_DIR = ROOT_DIR / "library"
TRAINING_DIR = ROOT_DIR / "training"

_SAFE_SEGMENT_RE = re.compile(r"[^a-zA-Z0-9_-]+")


def load_manifest() -> dict[str, Any]:
    path = WORKFLOWS_DIR / "manifest.json"
    return json.loads(path.read_text(encoding="utf-8"))


def get_module(module_id: str, manifest: dict[str, Any] | None = None) -> dict[str, Any]:
    data = manifest or load_manifest()
    for mod in data.get("modules", []):
        if mod["id"] == module_id:
            return mod
    raise KeyError(f"Module inconnu : {module_id}")


def load_workflow(name: str) -> dict[str, Any]:
    if not name or "/" in name or "\\" in name or ".." in name:
        raise ValueError(f"Nom de workflow invalide : {name}")
    path = (WORKFLOWS_DIR / name).resolve()
    if path.parent != WORKFLOWS_DIR.resolve():
        raise ValueError(f"Chemin de workflow interdit : {name}")
    return copy.deepcopy(json.loads(path.read_text(encoding="utf-8")))


def load_library() -> dict[str, Any]:
    poses = json.loads((LIBRARY_DIR / "poses.json").read_text(encoding="utf-8"))
    prompts = json.loads((LIBRARY_DIR / "prompts.json").read_text(encoding="utf-8"))
    return {"poses": poses, **prompts}


def sanitize_prefix(value: str, fallback: str = "atelier/item") -> str:
    cleaned = (value or "").strip().replace("\\", "/")
    cleaned = cleaned.lstrip("/")
    if not cleaned or ".." in cleaned.split("/"):
        return fallback
    parts = [p for p in cleaned.split("/") if p]
    safe_parts = [_SAFE_SEGMENT_RE.sub("_", p).strip("_") or "item" for p in parts]
    return "/".join(safe_parts) or fallback


def sanitize_filename(name: str) -> str:
    if not name or ".." in name or "/" in name or "\\" in name or "\x00" in name:
        raise ValueError(f"Nom de fichier invalide : {name!r}")
    return name


def sanitize_subfolder(subfolder: str) -> str:
    if not subfolder:
        return ""
    if "\\" in subfolder or "\x00" in subfolder:
        raise ValueError(f"Sous-dossier invalide : {subfolder!r}")
    parts = subfolder.split("/")
    if any(p in ("..", "") for p in parts):
        raise ValueError(f"Sous-dossier invalide : {subfolder!r}")
    return subfolder


def bypass_node(wf: dict[str, Any], node_id: str, passthrough_input: str) -> dict[str, Any]:
    """Rewire every link referencing [node_id, 0] to wf[node_id].inputs[passthrough_input], then drop node_id."""
    if node_id not in wf:
        return wf
    node = wf[node_id]
    replacement = node.get("inputs", {}).get(passthrough_input)
    if replacement is None:
        raise ValueError(f"Le nœud {node_id} n'a pas d'entrée '{passthrough_input}'")

    for other_id, other_node in wf.items():
        if other_id == node_id:
            continue
        inputs = other_node.get("inputs", {})
        for key, val in list(inputs.items()):
            if isinstance(val, list) and len(val) == 2 and str(val[0]) == str(node_id) and val[1] == 0:
                inputs[key] = copy.deepcopy(replacement)

    del wf[node_id]
    return wf


def _find_referenced_nodes(wf: dict[str, Any]) -> set[str]:
    referenced: set[str] = set()
    for node in wf.values():
        for val in node.get("inputs", {}).values():
            if isinstance(val, list) and len(val) == 2 and isinstance(val[0], str):
                referenced.add(val[0])
    return referenced


def remove_input(
    wf: dict[str, Any],
    node_id: str,
    input_name: str,
    orphan_nodes: list[str] | None = None,
) -> dict[str, Any]:
    """Delete an optional input link from a node and drop nodes that become unreferenced."""
    target_node = wf.get(node_id)
    removed_ref: str | None = None
    if target_node and input_name in target_node.get("inputs", {}):
        old_val = target_node["inputs"].pop(input_name)
        if isinstance(old_val, list) and len(old_val) == 2 and isinstance(old_val[0], str):
            removed_ref = old_val[0]

    candidates = set(orphan_nodes or [])
    if removed_ref:
        candidates.add(removed_ref)

    changed = True
    while changed:
        changed = False
        referenced = _find_referenced_nodes(wf)
        for cand in list(candidates):
            if cand in wf and cand not in referenced:
                del wf[cand]
                candidates.discard(cand)
                changed = True
    return wf


def coerce_param(spec: dict[str, Any], raw_value: Any, rng: random.Random | None = None) -> Any:
    ptype = spec["type"]
    name = spec["name"]
    val = raw_value if raw_value is not None else spec.get("default")

    if ptype in ("text", "textarea"):
        text = str(val if val is not None else "")
        if name == "filename_prefix":
            return sanitize_prefix(text, spec.get("default", "atelier/item"))
        return text

    if ptype in ("image", "video"):
        s = str(val if val is not None else "").strip()
        if not s:
            if spec.get("optional"):
                return ""
            raise ValueError(f"Le paramètre '{spec.get('label', name)}' est requis.")
        return sanitize_filename(s)

    if ptype == "lora":
        s = str(val if val is not None else "").strip()
        if not s:
            return ""
        return sanitize_filename(s)

    if ptype == "int":
        num = int(val)
        if "min" in spec and num < spec["min"]:
            raise ValueError(f"{name} doit être >= {spec['min']}")
        if "max" in spec and num > spec["max"]:
            raise ValueError(f"{name} doit être <= {spec['max']}")
        return num

    if ptype == "float":
        num = float(val)
        if "min" in spec and num < spec["min"]:
            raise ValueError(f"{name} doit être >= {spec['min']}")
        if "max" in spec and num > spec["max"]:
            raise ValueError(f"{name} doit être <= {spec['max']}")
        return num

    if ptype == "seed":
        num = int(val)
        if num == -1:
            generator = rng or random.SystemRandom()
            return generator.randint(0, 2_147_483_647)
        if num < 0 or num > spec.get("max", 2_147_483_647):
            raise ValueError(f"Seed invalide : {num}")
        return num

    if ptype == "bool":
        if isinstance(val, bool):
            return val
        if isinstance(val, (int, float)):
            return bool(val)
        s = str(val if val is not None else "").strip().lower()
        return s in ("true", "1", "yes", "on", "oui")

    if ptype == "select":
        options = spec.get("options", [])
        if options and isinstance(options[0], int):
            coerced = int(val)
        elif options and isinstance(options[0], float):
            coerced = float(val)
        else:
            coerced = val
        if options and coerced not in options:
            raise ValueError(f"Valeur '{val}' non autorisée pour {name}")
        return coerced

    return val


def apply_params(
    wf: dict[str, Any],
    module: dict[str, Any],
    params: dict[str, Any] | None = None,
    rng: random.Random | None = None,
) -> dict[str, Any]:
    """Return a deep-copied workflow with validated parameters, bypassed optionals, and removed inputs."""
    result = copy.deepcopy(wf)
    supplied = params or {}
    resolved: dict[str, Any] = {}

    for spec in module.get("params", []):
        name = spec["name"]
        raw = supplied[name] if name in supplied else spec.get("default")
        resolved[name] = coerce_param(spec, raw, rng=rng)

    # First remove optional inputs whose controlling parameter is empty.
    for _, cfg in module.get("removable_inputs", {}).items():
        if not resolved.get(cfg["param"]):
            remove_input(
                result,
                cfg["node"],
                cfg["input"],
                orphan_nodes=cfg.get("orphan_nodes"),
            )

    # Apply values to remaining nodes (supports single 'target' or list 'targets').
    for spec in module.get("params", []):
        if spec["type"] == "lora" and not resolved[spec["name"]]:
            continue
        if spec.get("optional") and not resolved[spec["name"]]:
            continue
        targets = list(spec.get("targets") or [])
        if spec.get("target"):
            targets.append(spec["target"])
        for target in targets:
            node_id, input_name = str(target[0]), target[1]
            if node_id in result:
                result[node_id]["inputs"][input_name] = resolved[spec["name"]]

    # Handle Wan 2.2 MoE high/low noise step splitting across two KSamplerAdvanced nodes.
    split_cfg = module.get("split_steps")
    if split_cfg and split_cfg.get("param") in resolved:
        total = int(resolved[split_cfg["param"]])
        half = max(1, total // 2)
        high_id = str(split_cfg["high_node"])
        low_id = str(split_cfg["low_node"])
        if high_id in result:
            result[high_id]["inputs"]["steps"] = total
            result[high_id]["inputs"]["start_at_step"] = 0
            result[high_id]["inputs"]["end_at_step"] = half
        if low_id in result:
            result[low_id]["inputs"]["steps"] = total
            result[low_id]["inputs"]["start_at_step"] = half
            result[low_id]["inputs"]["end_at_step"] = total

    # Bypass optional nodes (e.g. LoraLoaderModelOnly when lora_name is empty).
    for node_id, cfg in module.get("optional_nodes", {}).items():
        if not resolved.get(cfg["param"]):
            bypass_node(result, str(node_id), cfg["passthrough_input"])

    return result


def build_batch(
    module: dict[str, Any],
    params: dict[str, Any] | None = None,
    library: dict[str, Any] | None = None,
    rng: random.Random | None = None,
) -> list[dict[str, Any]]:
    """Build one or multiple ready-to-submit ComfyUI workflows for a module."""
    supplied = dict(params or {})
    base_wf = load_workflow(module["workflow"])
    batch_cfg = module.get("batch")
    generator = rng or random.SystemRandom()

    if not batch_cfg:
        return [apply_params(base_wf, module, supplied, rng=generator)]

    mode = batch_cfg["mode"]
    raw_seed = supplied.get("seed", -1)
    base_seed = int(raw_seed) if raw_seed is not None else -1
    if base_seed == -1:
        base_seed = generator.randint(0, 2_147_483_000)

    if mode == "carousel":
        scene = str(supplied.get("scene") or "").strip()
        if not scene:
            raise ValueError("La scène commune du carrousel est requise.")
        raw_actions = supplied.get("actions") or ""
        if isinstance(raw_actions, list):
            actions = [str(a).strip() for a in raw_actions if str(a).strip()]
        else:
            actions = [line.strip() for line in str(raw_actions).splitlines() if line.strip()]
        if not actions:
            raise ValueError("Ajoutez au moins une action (une ligne par slide).")
        if len(actions) > 12:
            raise ValueError("Le carrousel est limité à 12 images par lot.")

        series = sanitize_prefix(str(supplied.get("series_name") or "serie_01"), "serie_01")
        prefix_base = f"{batch_cfg.get('default_prefix', 'atelier/carousel')}/{series}"

        workflows: list[dict[str, Any]] = []
        p_node, p_in = batch_cfg["prompt_target"]
        s_node, s_in = batch_cfg["seed_target"]
        pr_node, pr_in = batch_cfg["prefix_target"]
        for i, action in enumerate(actions):
            item_params = dict(supplied)
            item_params["seed"] = base_seed + i
            wf = apply_params(base_wf, module, item_params, rng=generator)
            wf[str(p_node)]["inputs"][p_in] = f"{scene}, {action}"
            wf[str(s_node)]["inputs"][s_in] = base_seed + i
            wf[str(pr_node)]["inputs"][pr_in] = f"{prefix_base}/slide_{i + 1:02d}"
            workflows.append(wf)
        return workflows

    if mode == "dataset":
        lib = library or load_library()
        ds_prompts = lib.get("dataset_prompts", [])
        if not ds_prompts:
            raise ValueError("Aucun prompt de dataset trouvé dans library/prompts.json.")
        count = int(supplied.get("count", len(ds_prompts)))
        count = max(1, min(count, len(ds_prompts)))
        char_name = sanitize_prefix(str(supplied.get("character_name") or "mon_personnage"), "mon_personnage")
        prefix_base = f"{batch_cfg.get('default_prefix', 'atelier/dataset')}/{char_name}"

        workflows = []
        p_node, p_in = batch_cfg["prompt_target"]
        s_node, s_in = batch_cfg["seed_target"]
        pr_node, pr_in = batch_cfg["prefix_target"]
        for i, entry in enumerate(ds_prompts[:count]):
            item_params = dict(supplied)
            item_params["seed"] = base_seed + i
            wf = apply_params(base_wf, module, item_params, rng=generator)
            wf[str(p_node)]["inputs"][p_in] = entry["instruction"]
            wf[str(s_node)]["inputs"][s_in] = base_seed + i
            wf[str(pr_node)]["inputs"][pr_in] = f"{prefix_base}/var_{i + 1:02d}"
            workflows.append(wf)
        return workflows

    raise ValueError(f"Mode de lot inconnu : {mode}")


def render_training_yaml(
    name: str,
    trigger: str,
    dataset_path: str,
    output_dir: str,
    steps: int = 1500,
    variant: str = "krea2_turbo",
) -> str:
    templates = {
        "krea2_turbo": "krea2_turbo_lora_ai_toolkit.yaml",
        "krea2_raw": "krea2_raw_lora_ai_toolkit.yaml",
    }
    if variant not in templates:
        raise ValueError(f"Variante d'entraînement inconnue : {variant}")
    template = (TRAINING_DIR / templates[variant]).read_text(encoding="utf-8")
    safe_name = _SAFE_SEGMENT_RE.sub("_", (name or "persona_v1").strip()).strip("_") or "persona_v1"
    safe_trigger = _SAFE_SEGMENT_RE.sub("_", (trigger or "ohwx_persona").strip()).strip("_") or "ohwx_persona"
    safe_steps = max(250, min(int(steps), 10000))
    safe_ds = (dataset_path or "/workspace/datasets/persona").strip().replace('"', "")
    safe_out = (output_dir or "/workspace/lora_output").strip().replace('"', "")

    return (
        template.replace("{{name}}", safe_name)
        .replace("{{trigger}}", safe_trigger)
        .replace("{{dataset_path}}", safe_ds)
        .replace("{{output_dir}}", safe_out)
        .replace("{{steps}}", str(safe_steps))
    )
