"""Shared build features and inference. No labels or hand-written utility enter the model."""
import json
from functools import lru_cache
from math import isfinite, log2
import os
from pathlib import Path

from pipeline import HOME
from recommendation.build import USAGES
from recommendation.shortlist import cost, identity

MODEL = Path(os.environ.get("PC_RANKER_PATH", HOME / "models" / "build_ranker.json"))
KINDS = ("cpu", "gpu", "motherboard", "ram", "ssd")


def features(parts, usage, budget):
    cpu = parts["cpu"].specs
    gpu = parts["gpu"].specs if "gpu" in parts else {}
    ram = parts["ram"].specs
    drive = parts["ssd"].specs
    total = cost(parts)
    row = dict(budget=budget, spend=total / budget, cpu=float(cpu["blender_score"]),
               cores=int(cpu.get("cores") or 0), threads=int(cpu.get("threads") or 0),
               gpu=float(gpu.get("blender_score") or 0), vram=int(gpu.get("vram_gb") or 0),
               ram=int(ram["capacity_gb"]), speed=int(ram.get("speed_mt") or 0),
               storage=int(drive["capacity_gb"]), nvme=int(drive["interface"] == "NVMe"),
               ddr5=int(ram["ddr"] == "DDR5"),
               stores=len({p.offer["store"] for p in parts.values()}),
               used=sum(p.offer["condition"] == "used" for p in parts.values()),
               unknown=sum(p.offer["condition"] == "unknown" for p in parts.values()),
               stock=sum(p.offer["availability"] == "in_stock" for p in parts.values()))
    for i, task in enumerate(USAGES):
        row[f"task_{i}"] = int(task == usage)
        for key in ("cpu", "gpu", "ram", "storage", "vram", "spend"):
            row[f"task_{i}_{key}"] = log2(1 + row[key]) if task == usage else 0
    for k in KINDS:
        part = parts.get(k)
        row[k + "_share"] = part.price / total if part else 0
        estimate = part.estimate if part and part.offer["condition"] != "used" else None
        row[k + "_gap"] = 1 - part.price / estimate if estimate else 0
        row[k + "_estimated"] = int(bool(estimate))
        row[k + "_error"] = (part.error_pct or 0) if estimate else 0
    return row


@lru_cache(maxsize=2)
def load(path, modified):
    """Cache the native LightGBM booster, refreshing after atomic publication."""
    import lightgbm as lgb
    bundle = json.loads(path.read_text(encoding="utf-8"))
    if bundle["schema"] != 1 or bundle["tasks"] != list(USAGES):
        raise ValueError("Incompatible ranking model")
    model = lgb.Booster(model_str=bundle["model"])
    return model, bundle["labels"]


def score(result, path=MODEL):
    import numpy as np
    model, source = load(path, path.stat().st_mtime_ns)
    rows = [features(p, result["usage"], result["budget"]) for p in result["candidates"]]
    keys = model.feature_name()
    matrix = np.asarray([[r[k] for k in keys] for r in rows], dtype=float)
    values = model.predict(matrix, num_threads=1)
    if len(values) != len(rows) or not all(map(isfinite, values)):
        raise ValueError("Invalid rank scores")
    return list(map(float, values)), source


def explain(result, path=MODEL):
    """Compare the displayed build with a different option using exact tree contributions."""
    import numpy as np
    model, _ = load(path, path.stat().st_mtime_ns)
    other = next((p for p in (result["baseline"], result["assisted"], *result["candidates"])
                  if identity(p) != identity(result["parts"])), None)
    if not other:
        return []
    names = model.feature_name()
    rows = [features(p, result["usage"], result["budget"]) for p in (result["parts"], other)]
    matrix = np.array([[row[k] for k in names] for row in rows], dtype=float)
    contrib = model.predict(matrix, pred_contrib=True, num_threads=1)
    grouped = {}
    for key, delta in zip(names, (contrib[0] - contrib[1])[:-1]):
        if key.startswith("task_"):
            key = key.split("_", 2)[-1] if key.count("_") > 1 else "usage"
        label = {"gpu": "Graphics benchmark", "cpu": "Processor benchmark", "ram": "RAM capacity",
                 "vram": "Graphics memory", "spend": "Budget used", "storage": "Storage capacity",
                 "stock": "Stock evidence", "speed": "RAM speed", "unknown": "Unknown condition",
                 "nvme": "Drive interface", "ddr5": "Memory generation"}.get(key, key.replace("_", " ").capitalize())
        grouped[label] = grouped.get(label, 0) + float(delta)
    return sorted(((k, v) for k, v in grouped.items() if abs(v) >= .005),
                  key=lambda pair: -abs(pair[1]))[:3]


def order(result, method, scores=None):
    """Apply deterministic price tie breaking on the same candidate set."""
    options = result["candidates"]
    if method == "learned":
        if scores is None:
            scores, _ = score(result)
    elif method in ("rules", "assisted"):
        scores = [sum(p.utility + (p.bonus if method == "assisted" else 0)
                      for p in parts.values()) for parts in options]
    else:
        raise ValueError(method)
    return sorted(range(len(options)), key=lambda i: (-scores[i], cost(options[i])))


def choices(result, method, path=MODEL):
    """Keep exact legacy winners and offer up to three materially different lists."""
    warning, source, scores = None, None, None
    if method == "learned":
        try:
            scores, source = score(result, path)
        except (ImportError, OSError, ValueError, KeyError, TypeError, RuntimeError, AttributeError):
            warning = "Build model unavailable. Showing price-assisted results."
            method = "assisted"
    indices = order(result, method, scores)
    if method != "learned":
        first = result["baseline" if method == "rules" else "assisted"]
        index = next(i for i in indices if identity(result["candidates"][i]) == identity(first))
        indices = [index] + [i for i in indices if i != index]
    selected, seen = [], set()
    for i in indices:
        parts = result["candidates"][i]
        key = tuple(parts[k].offer["model"] for k in sorted(parts) if k != "motherboard")
        if key in seen:
            continue
        seen.add(key)
        base = result["baseline"]
        selected.append(dict(result, parts=parts, subtotal=cost(parts), method=method,
                             label_source=source, warning=warning,
                             changed=[k for k, p in parts.items() if p.offer["product_url"] != base[k].offer["product_url"]],
                             performance_delta=sum(parts[k].utility - base[k].utility for k in sorted(base))))
        if len(selected) == 3:
            break
    return selected
