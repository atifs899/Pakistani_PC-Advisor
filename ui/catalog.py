"""Category-specific wiring for the shared search and offer views."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable
from urllib.parse import urlsplit

from recommendation.motherboard import BoardAdvisor
from recommendation.ssd import SsdAdvisor
from recommendation.engine import CpuAdvisor, GpuAdvisor, RamAdvisor
from preprocessing.training import PROCESSED
from ml.train import MODELS


def cpu_details(advisor, result):
    """Format known processor features without inventing missing specifications."""
    specs = advisor.specs.get(result["model"], {})
    return [f"{specs[key]} {unit}" for key, unit in (
        ("cores", "cores"), ("threads", "threads"), ("boost_ghz", "GHz boost"),
        ("socket", "socket")) if specs.get(key)]


def gpu_details(advisor, result):
    """Show the chip vendor and available Blender release and score."""
    row = advisor.specs.get(result["model"], {})
    details = [{"RTX": "NVIDIA", "GTX": "NVIDIA", "RX": "AMD", "ARC": "Intel"}.get(
        result["model"].split()[0], "Desktop GPU")]
    if result["blender_score"]:
        details += [f'Blender {row["blender_version"]}', f'{result["blender_score"]:,.0f} points',
                    f'{row["runs"]} runs']
    return details


def ram_details(advisor, result):
    """Describe kit layout and flag missing form factor or module count."""
    row = advisor.specs.get(result["model"], {})
    parts = result["model"].split(" MT/s ")[-1].split()
    if parts[0] == "Unspecified":
        parts[0] = "Form factor unknown"
    if not row.get("modules") or row["modules"] == "unknown":
        parts.append("Module count unknown")
    if row.get("latency") == "unknown":
        parts.append("CL unknown")
    return parts


def board_details(advisor, result):
    """Show the platform identifiers needed for motherboard comparisons."""
    spec = advisor.specs[result["model"]]
    return [spec["brand"], spec["socket"], spec["chipset"],
            spec["ddr"] if spec["ddr"] != "Unknown" else "Memory type unconfirmed"]


def ssd_details(advisor, result):
    """Format drive connectivity without displaying an unknown PCIe generation."""
    spec = advisor.specs.get(result["model"], {})
    details = [spec.get("interface", ""), spec.get("form_factor", "")]
    if spec.get("generation") not in ("unknown", "", None):
        details.append("PCIe Gen " + str(spec["generation"]))
    return details


@dataclass(frozen=True)
class Category:
    """Bind an advisor to its controls, display conventions and cache dependencies."""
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
    "ram": Category("RAM", "view_week", RamAdvisor.load,
                    "DDR5 32GB 6000 MT/s DIMM (2x16GB) CL36", ram_details,
                    "Same DDR generation, capacity, form factor and listed module count. "
                    "Transfer rate alone cannot predict application performance.",
                    (PROCESSED / "ram_audit.csv", PROCESSED / "ram_coverage.csv",
                     MODELS / "ram_model.joblib", MODELS / "ram_brand_model.joblib"), score_field="speed_mt"),
    "motherboard": Category("Motherboard", "developer_board", BoardAdvisor.load,
                            "GIGABYTE A520M K V2 DDR4", board_details,
                            "Verify CPU support, BIOS, expansion slots, storage ports and case size.",
                            (PROCESSED / "motherboard_audit.csv", PROCESSED / "motherboard_coverage.csv",
                             MODELS / "motherboard_model.joblib")),
    "ssd": Category("SSD", "storage", SsdAdvisor.load, "Samsung 990 PRO 1TB NVMe M.2 2280",
                    ssd_details, "Same interface and physical format. Check slot support, heatsink "
                    "clearance and warranty. Capacity does not measure read or write speed.",
                    (PROCESSED / "ssd_audit.csv", PROCESSED / "ssd_coverage.csv",
                     MODELS / "ssd_model.joblib", MODELS / "ssd_brand_model.joblib",
                     MODELS / "ssd_series_model.joblib"), score_field="capacity_gb"),
}

STORES = {"czone": "Czone", "buyerspk": "BuyersPK", "junaidtech": "JunaidTech",
          "techmatched": "TechMatched", "pakbyte": "PakByte", "parastech": "ParasTech",
          "dadducharger": "Daddu Charger"}


def snapshot(rows):
    """Format the observation date or date range in Pakistan local time."""
    local = timezone(timedelta(hours=5))
    dates = [datetime.fromisoformat(r["observed_utc"]).astimezone(local).date() for r in rows]
    if not dates:
        return "No snapshot"
    first, last = min(dates), max(dates)
    if first == last:
        return first.strftime("%d %b %Y")
    start = first.strftime("%d" if (first.year, first.month) == (last.year, last.month) else "%d %b %Y")
    return f"{start}–{last:%d %b %Y}"


def offer_link(url):
    """Allow HTTPS store links with a hostname and no embedded username."""
    parsed = urlsplit(url)
    if parsed.scheme == "https" and parsed.hostname and not parsed.username:
        return url
    return None


def price(amount):
    """Format a PKR amount while keeping missing estimates distinct from zero."""
    return f"Rs. {amount:,}" if amount is not None else "Unavailable"


def difference(amount):
    """Describe the signed gap between the estimate and the store price."""
    if amount is None:
        return "No comparison"
    if not amount:
        return "At estimate"
    return f"{price(abs(amount))} {'below' if amount > 0 else 'above'} estimate"
