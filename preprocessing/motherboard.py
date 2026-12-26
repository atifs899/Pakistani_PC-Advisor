"""Retail board identities, desktop platform rules and store-balanced prices."""
from collections import defaultdict
import re
from statistics import median

from preprocessing.listings import audit_latest, write_tables
from scrapers.motherboard import BOARD_CATALOGS

PLATFORMS = {
    "AM4": "A320 B350 X370 B450 X470 A520 B550 X570",
    "AM5": "A620 B650 B650E X670 X670E B840 B850 X870 X870E",
    "LGA1200": "H410 B460 H470 Z490 H510 B560 H570 Z590",
    "LGA1700": "H610 B660 H670 Z690 B760 H770 Z790",
    "LGA1851": "H810 B860 Z890",
}
SOCKET = {chip: socket for socket, chips in PLATFORMS.items() for chip in chips.split()}
CHIP = re.compile(r"\b(" + "|".join(sorted(SOCKET, key=len, reverse=True)) + r")(?!\d)")
BRAND = re.compile(r"^(ASUS|MSI|GIGABYTE|ASROCK|BIOSTAR|COLORFUL|MAXSUN|BOOST|SAPPHIRE|DARKFLASH)\b")


def parse(title):
    """Extract board identity and platform features from a retailer title."""
    text = re.sub(r"[^A-Z0-9+]+", " ", title.upper()).strip()
    text = re.sub(r"\bWI FI", "WIFI", text)
    text = re.sub(r"\bLGA (\d+)", r"LGA\1", text)
    brand = BRAND.match(text)
    chip = CHIP.search(text)
    if not brand or not chip or re.search(r"\b(BUNDLE|COMBO|PREBUILT|LAPTOP|BRACKET|DAMAGED)\b", text):
        return {}
    chipset = chip[1]
    socket = SOCKET[chipset]
    sockets = set(re.findall(r"\b(?:AM[45]|LGA\d{4})\b", text))
    if sockets - {socket}:
        return {}
    memory = set(re.findall(r"(?:\bD|DDR)\s*([45])(?!\d)", text))
    if socket != "LGA1700":
        memory.add("4" if socket in {"AM4", "LGA1200"} else "5")
    if len(memory) > 1:
        return {}
    ddr = "DDR" + memory.pop() if memory else "Unknown"
    # Keep model suffixes such as II, MAX and AX. Trim descriptions and platform tags.
    prefix = re.sub(r"\b(?:AMD|INTEL|AM[45]|LGA\d+|MOTHERBOARD)\b", "", text[:chip.start()])
    rest = re.split(r"\b(?:MOTHER\s?BOARD|MAINBOARD|PCIE|SOCKET|WITH|SUPPORTS?|PARAS|GENERATION|"
                    r"USED|OPEN BOX|FOR|RYZEN|PROSERIES|LGA\d+|AM[45]|AMD|INTEL|CHIPSET)\b",
                    text[chip.start():], maxsplit=1)[0]
    rest = re.sub(r"\b(?:(?:MICRO|MINI|M|E)? ?(?:ATX|ITX)|D(?:DR)?[45]|UNKNOWN)\b", " ", rest)
    rest = re.sub(r"\bPOWER MEETS SPEED\b", "", rest)
    if len(CHIP.findall(rest)) > 1:
        rest = rest[:CHIP.search(rest, len(chipset)).start()]
    base = " ".join((prefix + " " + rest).split())
    if not CHIP.search(base):
        return {}
    series = next((s for s in ("ROG", "TUF", "PRIME", "AORUS", "EAGLE", "MAG", "MPG", "MEG",
                               "GAMING", "PRO", "STEEL LEGEND", "TAICHI", "PHANTOM")
                   if re.search(r"\b" + s + r"\b", base)), "Other")
    return dict(model=f"{base} {ddr}", brand=brand[1], chipset=chipset, socket=socket,
                ddr=ddr, series=series, wireless=int(bool(re.search(r"WIFI|\bAX\b|\bAC\b", base))),
                compact=int(bool(re.search(chipset + r"[MI]\b", base))))


def normalize(name):
    """Convert a recognized board title into its catalog key."""
    return parse(name).get("model", "")


def conflict(a, b):
    """Check whether a URL-derived board description contradicts the title."""
    left, right = parse(a), parse(b)
    return (any(left[k] != right[k] for k in ("brand", "chipset"))
            or ("Unknown" not in (left["ddr"], right["ddr"]) and left["ddr"] != right["ddr"]))


def integrate(rows):
    """Aggregate motherboard prices by normalized board and retain coverage evidence."""
    groups = defaultdict(list)
    for row in rows:
        if row["model"]:
            groups[row["model"]].append(row)
    for name, offers in sorted(groups.items()):
        stores = defaultdict(list)
        for r in offers:
            if r["status"] != "exclude" and r["condition"] != "used" and "url_model_conflict" not in r["flags"]:
                stores[r["store"]].append(int(r["price_pkr"]))
        yield dict(parse(name), stores=len(stores),
                   market_price_pkr=median(median(p) for p in stores.values()) if stores else "",
                   exclusion="" if stores else "no_eligible_price")


if __name__ == "__main__":
    audit = audit_latest("motherboard", BOARD_CATALOGS, normalize, conflict)
    write_tables("motherboard", audit, list(integrate(audit)))
