"""Load pinned manufacturer tables and match exact catalog variants."""
import csv
import hashlib
import re

import requests

from preprocessing.audit_cpu import DATA, model

EXTERNAL = DATA / "external"
REV = "c1eb2bf35d30b6bd8ca6940623bf9756a4764776"
BASE = f"https://raw.githubusercontent.com/felixsteinke/cpu-spec-dataset/{REV}/dataset/"
HASHES = {
    "intel": "516e0c96474cd5731c00ea7b0f416f8914c034eedff2f11b75d706233f45cf7a",
    "amd": "58e1c1f65f2cfd9a4077ba8cc2b9bbc5c2826913410afd840e261d32d9d27683",
}


def table(vendor):
    """Verify a pinned vendor CSV before reading it or saving a new download."""
    path = EXTERNAL / f"{vendor}-cpus.csv"
    if not path.exists():
        response = requests.get(BASE + path.name, timeout=60)
        response.raise_for_status()
        data = response.content
    else:
        data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != HASHES[vendor]:
        raise ValueError(f"Unexpected contents of {path}")
    if not path.exists():
        path.write_bytes(data)
    with path.open(encoding="utf-8-sig", newline="") as source:
        yield from csv.DictReader(source)


def spec_model(title):
    """Normalize reference CPU names for matching against retail model keys."""
    return model(re.sub(r"\b(i[3579]) processor ", r"\1-", title, flags=re.I))


def specs(names):
    """Gather reference specifications for the requested processor models."""
    result = {}
    for vendor in HASHES:
        intel = vendor == "intel"
        for row in table(vendor):
            key = spec_model(row["CpuName" if intel else "Name"])
            if key not in names:
                continue
            if key in result:
                raise ValueError(f"Ambiguous specifications for {key}")
            boost = row["Max Turbo Frequency" if intel else "Max. Boost Clock"]
            result[key] = dict(
                cores=int(row["Total Cores" if intel else "# of CPU Cores"]),
                threads=int(row["Total Threads" if intel else "# of Threads"]),
                boost_ghz=float(re.search(r"([\d.]+)\s*GHz", boost, re.I)[1]),
                socket=row["Sockets Supported" if intel else "CPU Socket"].removeprefix("FC"),
                release_year=2000 + int(row["Launch Date"].strip()[-2:]),
                spec_source=BASE + vendor + "-cpus.csv",
            )
    key = "AMD Ryzen 5 3500X"
    if key in names:
        result[key] = dict(cores=6, threads=6, boost_ghz=4.1, socket="AM4", release_year=2019,
                           spec_source="https://www.techspot.com/specs/cpu/212757-amd-ryzen-5-3500x.html")
    return result
