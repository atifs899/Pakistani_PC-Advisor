"""Build model medians from complete CPU-only Blender Open Data runs."""
from collections import defaultdict
import csv
import hashlib
import json
import math
from statistics import median
from zipfile import ZipFile

import requests

from preprocessing.specs import EXTERNAL, DATA, spec_model

SOURCE = "https://opendata.blender.org/snapshots/opendata-latest.zip"
SCENES = {"monster", "junkshop", "classroom"}


def score(scenes):
    """Sum three valid single-socket CPU scenes from the same model and release."""
    if not isinstance(scenes, list) or len(scenes) != 3:
        return None
    values, keys = {}, set()
    for scene in scenes:
        info = scene["device_info"]
        if info["device_type"] != "CPU" or scene["system_info"]["num_cpu_sockets"] != 1:
            return None
        devices = info["compute_devices"]
        if len(devices) != 1 or devices[0]["type"] != "CPU":
            return None
        key = spec_model(devices[0]["name"])
        value = scene["stats"].get("samples_per_minute")
        if not key or not value or not math.isfinite(value) or value <= 0:
            return None
        keys.add((scene["blender_version"]["label"], key))
        values[scene["scene"]["label"]] = value
    if len(keys) == 1 and values.keys() == SCENES:
        return (*keys.pop(), sum(values.values()))


def aggregate(lines, names):
    """Stream benchmark records into medians and run counts by release and CPU."""
    runs = defaultdict(list)
    for line in lines:
        if b"samples_per_minute" not in line:
            continue
        try:
            result = score(json.loads(line)["data"])
        except (KeyError, TypeError, ValueError):
            continue
        if result and result[1] in names:
            runs[result[:2]].append(result[2])
    for (version, key), values in sorted(runs.items()):
        yield dict(version=version, model=key, samples=len(values),
                   blender_score=round(median(values), 3))


def benchmark_archive():
    """Reuse the local Blender ZIP or validate a new download before publishing it."""
    EXTERNAL.mkdir(parents=True, exist_ok=True)
    archive = EXTERNAL / "blender.zip"
    if not archive.exists():
        tmp = archive.with_suffix(".part")
        with requests.get(SOURCE, stream=True, timeout=120) as response:
            response.raise_for_status()
            with tmp.open("wb") as out:
                for chunk in response.iter_content(262144):
                    out.write(chunk)
        with ZipFile(tmp) as z:
            if z.testzip():
                raise ValueError("Damaged Blender archive")
        tmp.replace(archive)
    return archive


def main():
    """Match benchmark results to audited CPUs and record the source archive digest."""
    archive = benchmark_archive()
    with (DATA / "processed/cpu_models.csv").open(encoding="utf-8-sig") as source:
        names = {r["model"] for r in csv.DictReader(source)}
    with archive.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    with ZipFile(archive) as z:
        member, = [n for n in z.namelist() if n.startswith("opendata-")]
        with z.open(member) as stream:
            rows = list(aggregate(stream, names))
    if not rows:
        raise ValueError("No matching CPU runs found")
    with (EXTERNAL / "blender_scores.csv").open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=[*rows[0], "snapshot", "sha256"])
        writer.writeheader()
        writer.writerows(dict(row, snapshot=member, sha256=digest) for row in rows)
    print(member, digest, len(rows), "version/model pairs")


if __name__ == "__main__":
    main()
