"""Normalize advertised memory configurations and balance prices by retailer."""
from collections import defaultdict
import re
from statistics import median

from preprocessing.ram_brands import identity
from preprocessing.listings import audit_latest, write_tables
from scrapers.ram import RAM_CATALOGS


def profile(title):
    """Parse memory specifications, rejecting conflicting kit sizes or form factors."""
    text = re.sub(r"\bNON[- ]?ECC\b", "", title.upper().replace("×", "X"))
    if re.search(r"\b(ECC|RDIMM|REGISTERED|SERVER|BUNDLE|SSD|GDDR\d|LPDDR\d|PREBUILT|MOTHERBOARD|LAPTOP PC)\b", text):
        return {}
    generations = set(re.findall(r"\bDDR[- ]?([345])(?!\d)", text))
    rates = set(re.findall(r"\b(\d{4})\s*(?:MHZ|MT/?S)\b", text))
    rates.update(re.findall(r"\bDDR[345][ -]+(\d{4})\b", text))
    if len(generations) != 1 or len(rates) != 1:
        return {}
    ddr = "DDR" + generations.pop()
    speed = int(rates.pop())
    if not 800 <= speed <= 9999:
        return {}
    kits = set()
    for a, unit, b in re.findall(r"\b(\d{1,3})\s*(GB)?\s*X\s*(\d{1,3})(?:\s*GB)?\b", text):
        count, size = int(a), int(b)
        if unit or count > size:
            count, size = size, count
        if count not in (1, 2, 4, 8) or size < 2:
            return {}
        kits.add((count, size))
    totals = {int(n) for n in re.findall(r"\b(\d{1,3})\s*GB\b", text)}
    if len(kits) > 1:
        return {}
    modules = "unknown"
    if kits:
        count, size = kits.pop()
        capacity = count * size
        if totals - {capacity, size}:
            return {}
        modules = str(count)
    elif len(totals) == 1:
        capacity = totals.pop()
    else:
        return {}
    if capacity not in (2, 4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256):
        return {}
    laptop = re.search(r"\b(SO[- ]?DIMM|LAPTOP|NOTEBOOK)\b", text)
    desktop = re.search(r"\b(DESKTOP|U[- ]?DIMM|LONG[- ]?DIMM|DIMM)\b",
                        re.sub(r"SO[- ]?DIMM", "", text))
    if laptop and desktop:
        return {}
    form = "SO-DIMM" if laptop else "DIMM" if desktop else "Unspecified"
    latencies = set(re.findall(r"\bCL?[- ]*(\d{2})\b", text))
    if len(latencies) > 1:
        return {}
    latency = "CL" + latencies.pop() if latencies else "unknown"
    name = f"{ddr} {capacity}GB {speed} MT/s {form}"
    if modules != "unknown":
        name += f" ({count}x{size}GB)"
    if latency != "unknown":
        name += f" {latency}"
    return dict(model=name, ddr=ddr, capacity_gb=capacity, speed_mt=speed,
                form_factor=form, modules=modules, latency=latency)


def ram_model(title):
    """Return the brand-independent RAM configuration key or an empty string."""
    return profile(title).get("model", "")


def conflicting_specs(name, slug):
    """Flag disagreements only for specifications present in both title and URL."""
    # A shorter URL can omit the kit layout, latency or form factor.
    left, right = profile(name), profile(slug)
    missing = {"unknown", "Unspecified"}
    return any(left[k] != right[k] and left[k] not in missing and right[k] not in missing
               for k in left if k != "model")


def integrate(rows):
    """Give each store one median price per configuration before combining retailers."""
    groups = defaultdict(list)
    for row in rows:
        if row["model"]:
            groups[row["model"]].append(row)
    for name, offers in sorted(groups.items()):
        stores = defaultdict(list)
        for offer in offers:
            if (offer["status"] != "exclude" and offer["condition"] != "used"
                    and "url_model_conflict" not in offer["flags"]):
                stores[offer["store"]].append(int(offer["price_pkr"]))
        prices = [median(values) for values in stores.values()]
        yield dict(profile(name), stores=len(stores), market_price_pkr=median(prices) if prices else "",
                   exclusion="" if prices else "no_eligible_price")


def by_brand(rows):
    """Recompute configuration targets separately for each recognized brand."""
    brands = defaultdict(list)
    for row in rows:
        if row["brand"]:
            brands[row["brand"]].append(row)
    for brand, listings in sorted(brands.items()):
        for record in integrate(listings):
            yield dict(record, brand=brand, configuration=record["model"],
                       model=f'{brand} | {record["model"]}')


if __name__ == "__main__":
    audit = audit_latest("ram", RAM_CATALOGS, ram_model, conflicting_specs)
    for row in audit:
        row["brand"], row["series"] = identity(row["raw_product_name"])
    write_tables("ram", audit, list(integrate(audit)))
    write_tables("ram_brand", audit, list(by_brand(audit)), include_audit=False)
