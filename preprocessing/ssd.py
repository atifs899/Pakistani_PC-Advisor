"""Identify internal SSDs and aggregate prices by product and physical format."""
from collections import defaultdict
import re
from statistics import median

from preprocessing.listings import audit_latest, write_tables
from scrapers.ssd import SSD_CATALOGS

BRANDS = ("ADATA", "Colorful", "Corsair", "Crucial", "Dahua", "Ease", "Gigabyte",
          "Hiksemi", "Hikvision", "Kingston", "Lenovo", "Lexar", "Maxtor", "MSI",
          "Netac", "Patriot", "PNY", "Ramsta", "Samsung", "Seagate", "Silicon Power",
          "TeamGroup", "Transcend", "TwinMOS", "WD", "XPG", "SanDisk")
SERIES = re.compile(
    r"\b(?:LEGEND \d+(?: PRO)?|SU\d+|CN\d+|MP600(?: CORE XT| ELITE| MINI)?|BX\d+|"
    r"E1000?N?|P510|T[57]\d\d|C910|EM\d+M2|AORUS|FUTURE|WAVE(?: PRO)?(?:\([PS]\))?|"
    r"KC\d+|NV[123]|LN\d+|N[MQS]\d+(?: PRO)?|EQ\d+|Z1|M570 PRO|N600S|SA\d+|P210|"
    r"CS\d+|R900|(?:870|970|980|990|9100)(?: PRO| EVO(?: PLUS)?)?|BARRACUDA|A55|"
    r"CX2|MP33|Z44L|G50|G70 PRO|VULCAN Z|Z540|(?:MTE)?(?:115|225|255|300|310|410)S?|"
    r"ALPHA PRO|SN\d+[XP]?|GAMMIX S\d+(?: PRO| BLADE)?)(?!\w)"
)
EXCLUDED = re.compile(r"EXTERNAL|PORTABLE|ENCLOSURE|USB|MICROSD|HARD DRIVE|\b(?:HDD|BUNDLE|LAPTOP|DESKTOP PC|ADAPTER|NAS SERVER)\b")


def parse(title):
    """Extract internal drive specifications while rejecting accessories and ambiguous titles."""
    text = re.sub(r"\s+", " ", title.upper().strip()).replace("WESTERN DIGITAL", "WD")
    if EXCLUDED.search(text):
        return {}
    brand = next((b for b in BRANDS if text.startswith(b.upper() + " ")), "")
    text = text.replace("WAVE PROP ", "WAVE PRO(P) ")
    match = SERIES.search(text)
    sizes = {int(size) * (1000 if unit == "T" else 1)
             for size, unit in re.findall(r"(?<![\w.])(\d+)\s*([GT])B\b(?!\s*/)", text)
             if 60 <= int(size) * (1000 if unit == "T" else 1) <= 16000}
    if not brand or not match or len(sizes) != 1:
        return {}
    series = match[0]
    if brand == "Transcend":
        series = series.removeprefix("MTE")
    nvme = re.search(r"NVME|PC[IL]E|GEN\s*[345]", text)
    sata = re.search(r"\bSATA", text)
    if nvme and sata:
        return {}
    interface = "NVMe" if nvme else "SATA" if sata else ""
    length = re.search(r"\b(2230|2242|2260|2280|22110)\b", text)
    form = "M.2 " + length[0] if length else "2.5in" if "2.5" in text else ""
    if re.search(r"M[. -]?2\b", text) and not form:
        form = "M.2"
    generations = re.findall(r"(?:GEN\s*|PC[IL]E\s*)([345])", text)
    generation = min(generations, default="")
    return dict(brand=brand, series=series, capacity_gb=sizes.pop(), interface=interface,
                form_factor=form, generation=generation)


def model(spec):
    """Format a drive key with decimal storage units, interface and physical format."""
    size = spec["capacity_gb"]
    capacity = f"{size // 1000}TB" if size % 1000 == 0 else f"{size}GB"
    return f'{spec["brand"]} {spec["series"]} {capacity} {spec["interface"]} {spec["form_factor"]}'


def normalize(name):
    """Require a known interface and keep missing drive formats explicitly unspecified."""
    spec = parse(name)
    if not spec or not spec["interface"]:
        return ""
    spec["form_factor"] = spec["form_factor"] or "Unspecified"
    return model(spec)


def conflict(left, right):
    """Compare product identity while allowing a URL to omit the precise M.2 length."""
    a, b = parse(left), parse(right)
    if any(a[k] != b[k] for k in ("brand", "series", "capacity_gb", "interface")):
        return True
    forms = {a["form_factor"], b["form_factor"]}
    return len(forms) > 1 and "" not in forms and not ("M.2" in forms and all(f.startswith("M.2") for f in forms))


def enrich(rows):
    """Fill missing values in place only when same-series evidence agrees, recording each inference."""
    # Only fill omissions when the same retail series supplies one consistent value.
    evidence = defaultdict(set)
    for row in rows:
        spec = parse(row["raw_product_name"])
        row.update(spec)
        if spec:
            for field in ("interface", "form_factor", "generation"):
                if spec[field] and spec[field] != "M.2":
                    evidence[spec["brand"], spec["series"], field].add(spec[field])
    for row in rows:
        if not row.get("brand"):
            continue
        inferred = []
        for field in ("interface", "form_factor", "generation"):
            options = evidence[row["brand"], row["series"], field]
            if len(options) == 1:
                value, = options
                if not row[field] or (row[field] == "M.2" and value.startswith("M.2 ")):
                    row[field] = value
                    inferred.append(field)
        row["inferred"] = "|".join(inferred)
        if not row["interface"]:
            continue
        row["form_factor"] = row["form_factor"] or "Unspecified"
        row["model"] = model(row)
        flags = list(filter(None, row["flags"].split("|")))
        if "unresolved" in flags:
            flags.remove("unresolved")
            row["status"] = "exclude" if set(flags) & {
                "out_of_stock", "build_only", "invalid_price", "invalid_link"
            } else "review"
        row["flags"] = "|".join(flags)
    for row in rows:
        for key in ("brand", "series", "capacity_gb", "interface", "form_factor", "generation", "inferred"):
            row.setdefault(key, "")


def integrate(rows):
    """Combine eligible store prices and drive features for each SSD catalog key."""
    groups = defaultdict(list)
    for row in rows:
        if row["model"]:
            groups[row["model"]].append(row)
    for name, listings in sorted(groups.items()):
        prices = defaultdict(list)
        for r in listings:
            if r["status"] != "exclude" and r["condition"] != "used" and "url_model_conflict" not in r["flags"]:
                prices[r["store"]].append(int(r["price_pkr"]))
        generations = {r["generation"] for r in listings if r["generation"]}
        spec = parse(name)
        spec["form_factor"] = spec["form_factor"] or "Unspecified"
        spec["generation"] = generations.pop() if len(generations) == 1 else "unknown"
        yield dict(spec, model=name, stores=len(prices),
                   market_price_pkr=median(median(p) for p in prices.values()) if prices else "",
                   exclusion="" if prices else "no_eligible_price")


if __name__ == "__main__":
    audit = audit_latest("ssd", SSD_CATALOGS, normalize, conflict)
    enrich(audit)
    write_tables("ssd", audit, list(integrate(audit)))
