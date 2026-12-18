"""Category-specific wiring for the shared search and offer views."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable
from urllib.parse import urlsplit

from recommendation.engine import CpuAdvisor, GpuAdvisor
from preprocessing.training import PROCESSED
from ml.train import MODELS


def cpu_details(advisor, result):
    specs = advisor.specs.get(result["model"], {})
    return [f"{specs[key]} {unit}" for key, unit in (
        ("cores", "cores"), ("threads", "threads"), ("boost_ghz", "GHz boost"),
        ("socket", "socket")) if specs.get(key)]


def gpu_details(advisor, result):
    row = advisor.specs.get(result["model"], {})
    details = [{"RTX": "NVIDIA", "GTX": "NVIDIA", "RX": "AMD", "ARC": "Intel"}.get(
        result["model"].split()[0], "Desktop GPU")]
    if result["blender_score"]:
        details += [f'Blender {row["blender_version"]}', f'{result["blender_score"]:,.0f} points',
                    f'{row["runs"]} runs']
    return details


@dataclass(frozen=True)
class Category:
    label: str
    icon: str
    loader: Callable | None = None
    default: str = ""
    details: Callable | None = None
    guidance: str = ""
    sources: tuple = ()
    score_field: str = "score"


CATEGORIES = {
    "cpu": Category("CPU", "memory", CpuAdvisor.load, "AMD Ryzen 5 5600", cpu_details,
                    "Same socket and Blender release. Check motherboard BIOS and graphics needs. "
                    "Rendering scores may differ from gaming performance.",
                    (PROCESSED / "cpu_audit.csv", PROCESSED / "cpu_coverage.csv",
                     MODELS / "cpu_model.joblib"), score_field="blender_score"),
    "gpu": Category("GPU", "developer_board", GpuAdvisor.load, "RTX 5060 TI 16GB", gpu_details,
                    "Equal or higher VRAM. Blender scores are chip-level rendering results. "
                    "Check case clearance, power supply and connectors.",
                    (PROCESSED / "gpu_audit.csv", PROCESSED / "gpu_coverage.csv",
                     MODELS / "gpu_model.joblib"), score_field="blender_score"),
    "ram": Category("RAM", "view_week"),
    "ssd": Category("SSD", "storage"),
}

STORES = {"czone": "Czone", "buyerspk": "BuyersPK", "junaidtech": "JunaidTech",
          "techmatched": "TechMatched", "pakbyte": "PakByte", "parastech": "ParasTech",
          "dadducharger": "Daddu Charger"}


def snapshot(rows):
    local = timezone(timedelta(hours=5))
    dates = [datetime.fromisoformat(r["observed_utc"]).astimezone(local).date() for r in rows]
    return min(dates).strftime("%d %b %Y") if dates else "No snapshot"


def offer_link(url):
    parsed = urlsplit(url)
    if parsed.scheme == "https" and parsed.hostname and not parsed.username:
        return url
    return None


def price(amount):
    return f"Rs. {amount:,}" if amount is not None else "Unavailable"


def difference(amount):
    if amount is None:
        return "No comparison"
    if not amount:
        return "At estimate"
    return f"{price(abs(amount))} {'below' if amount > 0 else 'above'} estimate"
