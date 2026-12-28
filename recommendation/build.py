"""Budget-constrained selection from audited component offers."""
from bisect import bisect_right
from dataclasses import dataclass
from math import isfinite, log2

from recommendation.cpu import top_three
from recommendation.motherboard import supports


MEMORY = {"AM4": {"DDR4"}, "AM5": {"DDR5"}, "LGA1200": {"DDR4"},
          "LGA1700": {"DDR4", "DDR5"}, "LGA1851": {"DDR5"}}
INTEGRATED = {"AMD Ryzen 5 5600G", "AMD Ryzen 7 5700G", "AMD Ryzen 5 7600",
              "Intel Core i3-12100", "Intel Core i5-12400"}


@dataclass(frozen=True)
class Usage:
    """Separate workload weights and reward ceilings from hard eligibility limits."""
    description: str
    weights: tuple  # CPU, GPU, RAM, storage
    min_ram: int
    min_storage: int
    min_vram: int
    ram_target: int
    storage_target: int
    cpu_score_cap: int | None = None
    preferred_storage: int | None = None


USAGES = {
    "Gaming": Usage("Prioritize graphics and a balanced CPU.", (30, 52, 10, 8), 8, 256, 4, 32, 2000, preferred_storage=512),
    "Video editing": Usage("Favor memory and working space for footage.", (31, 26, 23, 20), 16, 500, 6, 64, 4000),
    "3D rendering": Usage("Prioritize GPU rendering and video memory.", (20, 57, 16, 7), 16, 480, 8, 64, 2000),
    "Programming": Usage("Favor CPU and RAM for builds and multitasking.", (50, 0, 32, 18), 8, 256, 0, 64, 2000, preferred_storage=512),
    "Office & study": Usage("Keep costs down with integrated graphics.", (40, 0, 35, 25), 8, 240, 0, 16, 512, cpu_score_cap=150),
}


@dataclass(frozen=True)
class Part:
    """Bind a store offer and its utility to an optional price estimate and error scale."""
    kind: str
    offer: dict
    specs: dict
    utility: float
    estimate: int | None = None
    estimate_source: str = "unavailable"
    error_pct: float | None = None

    @property
    def price(self):
        """Return the retailer's listed PKR amount used by the budget constraint."""
        return int(self.offer["price_pkr"])

    @property
    def bonus(self):
        """A positive model gap earns at most one point per part."""
        if not self.estimate or self.offer["condition"] == "used":
            return 0.0
        # Family MAPE is a scale for the gap, not an individual confidence interval.
        gap = max(0.0, 1 - self.price / self.estimate)
        return min(1.0, gap / max(0.10, (self.error_pct or 25) / 100))


def utility(kind, spec, usage):
    """Score a component for one workload or return None if it cannot qualify."""
    cpu, gpu, ram, storage = usage.weights
    if kind in ("cpu", "gpu"):
        score = float(spec.get("blender_score") or 0)
        if score <= 0 or int(spec.get("runs") or 0) < 3:
            return None
        if kind == "cpu":
            if spec["socket"] not in MEMORY or (not gpu and spec["model"] not in INTEGRATED):
                return None
            return cpu * log2(min(score, usage.cpu_score_cap) if usage.cpu_score_cap else score)
        vram = int(spec["vram_gb"])
        if gpu and vram >= usage.min_vram:
            return gpu * (.7 * log2(score) + .3 * log2(vram))
    elif kind == "motherboard" and spec["ddr"] in {"DDR4", "DDR5"}:
        return 0
    elif kind == "ram":
        size = int(spec["capacity_gb"])
        # Some desktop listings give total capacity without a stick count.
        if spec["form_factor"] == "DIMM" and size >= usage.min_ram and spec["modules"] in {"1", "2", "unknown"}:
            return ram * log2(min(size, usage.ram_target))
    elif kind == "ssd":
        size = int(spec["capacity_gb"])
        if size >= usage.min_storage and (spec["interface"], spec["form_factor"]) in {
                ("SATA", "2.5in"), ("NVMe", "M.2 2280")}:
            return storage * log2(min(size, usage.storage_target))


def candidates(kind, advisor, usage, hidden, allow_used):
    """Yield the cheapest eligible listing per model after applying exclusions and profile rules."""
    rows = (r for r in advisor.listings if (allow_used or r["condition"] != "used")
            and not set(r["flags"].split("|")) & {"url_model_conflict", "check_price", "price_gap"})
    for offer in top_three(rows, hidden):
        if offer["rank"] != 1:
            continue
        spec = advisor.specs.get(offer["model"])
        if spec:
            score = utility(kind, spec, usage)
            if score is not None:
                estimate, source, error = None, "unavailable", None
                if hasattr(advisor, "build_estimate"):
                    brand = offer.get("brand") if kind == "ram" else None
                    estimate, source, error = advisor.build_estimate(offer["model"], brand)
                    if estimate is None or not isfinite(estimate) or estimate <= 0:
                        estimate, source, error = None, "unavailable", None
                yield Part(kind, offer, spec, score, estimate, source, error)


def recommend_build(advisors, budget, usage, *, reserve=0, hidden=(), allow_used=True,
                    motherboard=None, use_ml=True, include_candidates=False):
    """Choose compatible offers and report costs, minimum spend and ranking changes.

    Budget and reserve are whole PKR. Set reserve=None for an adaptive reserve
    or reserve=0 for a parts-only budget. An empty parts mapping means the
    budget is below the compatible minimum. Missing eligible inventory or
    an invalid request raises ValueError. ML cannot raise the parts subtotal.
    """
    automatic = reserve is None
    if type(budget) is not int or budget < 1 or (
            not automatic and (type(reserve) is not int or not 0 <= reserve < budget)):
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

    if automatic:
        reserve = min(50000, budget // 6)
    target_reserve = reserve
    baseline, minimum = _optimize(pools, budget, reserve, False)
    if automatic and not baseline:
        # Protect the cheapest compatible set before allocating unpriced extras.
        parts_floor = minimum - reserve
        reserve = max(0, budget - parts_floor)
        minimum = parts_floor + reserve
        if parts_floor <= budget:
            baseline, minimum = _optimize(pools, budget, reserve, False)
    # Keep the true minimum for budget messages. Once a larger drive fits,
    # both rankings must use that tier, even if a smaller drive frees GPU money.
    if baseline and profile.preferred_storage:
        larger = [s for s in pools["ssd"] if int(s.specs["capacity_gb"]) >= profile.preferred_storage]
        if larger:
            preferred = dict(pools, ssd=larger)
            upgraded, _ = _optimize(preferred, budget, reserve, False)
            if upgraded:
                pools, baseline = preferred, upgraded
    baseline_cost = sum(p.price for p in baseline.values())
    chosen = baseline
    assisted = baseline
    if (use_ml or include_candidates) and baseline:
        assisted, _ = _optimize(pools, baseline_cost + reserve, reserve, True)
    chosen = assisted if use_ml else baseline
    result = dict(parts=chosen, subtotal=sum(p.price for p in chosen.values()), minimum=minimum,
                budget=budget, reserve=reserve, usage=usage, use_ml=use_ml,
                baseline_subtotal=baseline_cost, target_reserve=target_reserve,
                changed=[k for k, p in chosen.items() if p.offer["product_url"] != baseline[k].offer["product_url"]],
                performance_delta=sum(p.utility for p in chosen.values()) - sum(p.utility for p in baseline.values()))
    if include_candidates and baseline:
        from recommendation.shortlist import shortlist
        result.update(baseline=baseline, assisted=assisted, candidates=shortlist(pools, baseline, assisted))
    return result


def _optimize(pools, budget, reserve, use_ml):
    """Return the best affordable set and the minimum compatible cost including reserve."""
    def score(part):
        """Apply the capped price bonus only during the assisted pass."""
        return part.utility + (part.bonus if use_ml else 0)

    # Keep only graphics/storage pairs that improve on every cheaper pair.
    pairs = [(s, g) if g else (s,) for s in pools["ssd"] for g in pools.get("gpu", [None])]
    frontier, costs = [], []
    best = float("-inf")
    for pair in sorted(pairs, key=lambda p: sum(x.price for x in p)):
        pair_score = sum(score(x) for x in pair)
        if pair_score > best:
            frontier.append(pair)
            costs.append(sum(x.price for x in pair))
            best = pair_score

    minimum, winner = None, None
    boards = sorted(pools["motherboard"], key=lambda part: part.price)
    for cpu in pools["cpu"]:
        # In assisted mode a higher price can buy a better estimated value.
        # Retain only compatible boards that improve on all cheaper ones.
        options = {ddr: [] for ddr in MEMORY[cpu.specs["socket"]]}
        for board in boards:
            ddr = board.specs["ddr"]
            if ddr not in options or not supports(board.specs, cpu.specs, ddr):
                continue
            choices = options[ddr]
            if not choices or score(board) > score(choices[-1]):
                choices.append(board)
        for ram in pools["ram"]:
            for board in options.get(ram.specs["ddr"], ()):
                fixed = cpu.price + board.price + ram.price + reserve
                minimum = min(minimum or fixed + costs[0], fixed + costs[0])
                index = bisect_right(costs, budget - fixed) - 1
                if index < 0:
                    continue
                parts = (cpu, board, ram, *frontier[index])
                rank = (sum(score(x) for x in parts), -sum(x.price for x in parts))
                if winner is None or rank > winner[0]:
                    winner = rank, parts
    if minimum is None:
        raise ValueError("No eligible motherboard matches both CPU and desktop memory.")
    chosen = {p.kind: p for p in winner[1]} if winner else {}
    return chosen, minimum
