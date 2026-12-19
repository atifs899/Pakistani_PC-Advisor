"""Budget-constrained selection from audited component offers."""
from bisect import bisect_right
from dataclasses import dataclass
from math import log2

from recommendation.cpu import top_three
from recommendation.motherboard import supports


MEMORY = {"AM4": {"DDR4"}, "AM5": {"DDR5"}, "LGA1200": {"DDR4"},
          "LGA1700": {"DDR4", "DDR5"}, "LGA1851": {"DDR5"}}
INTEGRATED = {"AMD Ryzen 5 5600G", "AMD Ryzen 7 5700G", "AMD Ryzen 5 7600",
              "Intel Core i3-12100", "Intel Core i5-12400"}


@dataclass(frozen=True)
class Usage:
    description: str
    weights: tuple  # CPU, GPU, RAM, storage
    min_ram: int
    min_storage: int
    min_vram: int
    ram_target: int
    storage_target: int


USAGES = {
    "Gaming": Usage("Prioritize graphics and a balanced CPU.", (30, 52, 10, 8), 16, 480, 6, 32, 2000),
    "Video editing": Usage("Favor memory and working space for footage.", (31, 26, 23, 20), 16, 500, 6, 64, 4000),
    "3D rendering": Usage("Prioritize GPU rendering and video memory.", (20, 57, 16, 7), 16, 480, 8, 64, 2000),
    "Programming": Usage("Favor CPU and RAM for builds and multitasking.", (50, 0, 32, 18), 16, 480, 0, 64, 2000),
    "Office & study": Usage("Keep costs down with integrated graphics.", (40, 0, 35, 25), 8, 240, 0, 16, 512),
}


@dataclass(frozen=True)
class Part:
    kind: str
    offer: dict
    specs: dict
    utility: float

    @property
    def price(self):
        return int(self.offer["price_pkr"])


def utility(kind, spec, usage):
    cpu, gpu, ram, storage = usage.weights
    if kind in ("cpu", "gpu"):
        score = float(spec.get("blender_score") or 0)
        if score <= 0 or int(spec.get("runs") or 0) < 3:
            return None
        if kind == "cpu":
            if spec["socket"] not in MEMORY or (not gpu and spec["model"] not in INTEGRATED):
                return None
            return cpu * log2(min(score, 150) if usage.min_ram == 8 else score)
        vram = int(spec["vram_gb"])
        if gpu and vram >= usage.min_vram:
            return gpu * (.7 * log2(score) + .3 * log2(vram))
    elif kind == "motherboard" and spec["ddr"] in {"DDR4", "DDR5"}:
        return 0
    elif kind == "ram":
        size = int(spec["capacity_gb"])
        if spec["form_factor"] == "DIMM" and size >= usage.min_ram and spec["modules"] in {"1", "2"}:
            return ram * log2(min(size, usage.ram_target))
    elif kind == "ssd":
        size = int(spec["capacity_gb"])
        if size >= usage.min_storage and (spec["interface"], spec["form_factor"]) in {
                ("SATA", "2.5in"), ("NVMe", "M.2 2280")}:
            return storage * log2(min(size, usage.storage_target))


def candidates(kind, advisor, usage, hidden, allow_used):
    rows = (r for r in advisor.listings if (allow_used or r["condition"] != "used")
            and not set(r["flags"].split("|")) & {"url_model_conflict", "check_price", "price_gap"})
    for offer in top_three(rows, hidden):
        if offer["rank"] != 1:
            continue
        spec = advisor.specs.get(offer["model"])
        if spec:
            score = utility(kind, spec, usage)
            if score is not None:
                yield Part(kind, offer, spec, score)


def recommend_build(advisors, budget, usage, *, reserve=0, hidden=(), allow_used=True, motherboard=None):
    if type(budget) is not int or budget < 1 or type(reserve) is not int or not 0 <= reserve < budget:
        raise ValueError("Enter a positive total budget and a smaller nonnegative reserve in whole PKR.")
    profile = USAGES[usage]
    kinds = ("cpu", "ram", "ssd", "gpu") if profile.min_vram else ("cpu", "ram", "ssd")
    kinds += ("motherboard",)
    pools = {k: list(candidates(k, advisors[k], profile, hidden, allow_used)) for k in kinds}
    if motherboard:
        pools["motherboard"] = [b for b in pools["motherboard"] if b.offer["model"] == motherboard]
    missing = [k.upper() for k, parts in pools.items() if not parts]
    if missing:
        raise ValueError("No eligible offers for " + ", ".join(missing) + ". Check hidden offers and condition filters.")

    # Keep only graphics/storage pairs that improve on every cheaper pair.
    pairs = [(s, g) if g else (s,) for s in pools["ssd"] for g in pools.get("gpu", [None])]
    frontier, costs = [], []
    best = float("-inf")
    for pair in sorted(pairs, key=lambda p: sum(x.price for x in p)):
        score = sum(x.utility for x in pair)
        if score > best:
            frontier.append(pair)
            costs.append(sum(x.price for x in pair))
            best = score

    minimum, winner = None, None
    boards = sorted(pools["motherboard"], key=lambda part: part.price)
    for cpu in pools["cpu"]:
        # A board contributes its price and compatibility, without an artificial benchmark.
        options = {ddr: next((b for b in boards if supports(b.specs, cpu.specs, ddr)), None)
                   for ddr in MEMORY[cpu.specs["socket"]]}
        for ram in pools["ram"]:
            board = options.get(ram.specs["ddr"])
            if board is None:
                continue
            fixed = cpu.price + board.price + ram.price + reserve
            minimum = min(minimum or fixed + costs[0], fixed + costs[0])
            index = bisect_right(costs, budget - fixed) - 1
            if index < 0:
                continue
            parts = (cpu, board, ram, *frontier[index])
            rank = (sum(x.utility for x in parts), -sum(x.price for x in parts))
            if winner is None or rank > winner[0]:
                winner = rank, parts
    if minimum is None:
        raise ValueError("No eligible motherboard matches both CPU and desktop memory.")
    chosen = {p.kind: p for p in winner[1]} if winner else {}
    return dict(parts=chosen, subtotal=sum(p.price for p in chosen.values()), minimum=minimum,
                budget=budget, reserve=reserve, usage=usage)
