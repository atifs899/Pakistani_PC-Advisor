"""Extract desktop single-GPU Blender scores from the local CC0 archive."""
from collections import defaultdict
import csv
import json
import math
import re
from statistics import median
from zipfile import ZipFile

from preprocessing.blender import EXTERNAL, SCENES, benchmark_archive
from preprocessing.training import VERSION

BACKEND = {"RTX": "OPTIX", "GTX": "CUDA", "RX": "HIP", "ARC": "ONEAPI"}
CHIP = re.compile(
    r"(?<![A-Z])(?:(RTX|GTX|RX)[ -]?(\d{3,4})(?:[ -]?(XTX|XT|GRE|TI|SUPER))?"
    r"(?:[ -]?(SUPER))?|ARC[ -]?([AB]\d{3}))(?![A-Z0-9])", re.I)


def chip_name(text):
    """Normalize a GPU chip identifier independently of its memory capacity."""
    text = text.upper().replace("™", "").replace("®", "").replace("(TM)", "")
    if re.search(r"LAPTOP|MOBILE|NOTEBOOK|MAX-Q|QUADRO|RADEON PRO|WORKSTATION", text):
        return ""
    match = CHIP.search(text)
    if not match:
        return ""
    if match[5]:
        return "ARC " + match[5]
    return " ".join(x for x in match.groups()[:4] if x)


def run_score(scenes):
    """Check the rendering backend and combine the three qualifying GPU scenes."""
    if len(scenes) != 3:
        return None
    values, chips = {}, set()
    for scene in scenes:
        info = scene["device_info"]
        devices = info["compute_devices"]
        if len(devices) != 1 or scene["blender_version"]["label"] != VERSION:
            return None
        dev = devices[0]
        chip = chip_name(dev["name"])
        if not chip or "/" in dev["name"] or info["device_type"] != BACKEND[chip.split()[0]]:
            return None
        if dev["type"] != info["device_type"]:
            return None
        value = scene["stats"]["samples_per_minute"]
        if not math.isfinite(value) or value <= 0:
            return None
        values[scene["scene"]["label"]] = value
        chips.add(chip)
    if len(chips) == 1 and values.keys() == SCENES:
        return chips.pop(), sum(values.values())


def main():
    """Write chip-level benchmark medians and sample counts for the configured release."""
    runs = defaultdict(list)
    with ZipFile(benchmark_archive()) as archive:
        member, = [n for n in archive.namelist() if n.endswith(".jsonl")]
        with archive.open(member) as stream:
            for line in stream:
                if VERSION.encode() not in line or b"samples_per_minute" not in line:
                    continue
                try:
                    result = run_score(json.loads(line)["data"])
                except (ValueError, TypeError, KeyError):
                    continue
                if result:
                    runs[result[0]].append(result[1])
    if not runs:
        raise ValueError("No matching GPU benchmarks in archive")
    with (EXTERNAL / "gpu_scores.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["chip", "blender_version", "backend", "runs", "blender_score", "snapshot"])
        for chip, values in sorted(runs.items()):
            writer.writerow([chip, VERSION, BACKEND[chip.split()[0]], len(values),
                             round(median(values), 3), member])
    print(len(runs), "GPU chips from", sum(map(len, runs.values())), "runs")


if __name__ == "__main__":
    main()
