"""Bounded, repeatable sampling from the builder's already filtered pools."""
from bisect import bisect_right
from collections import defaultdict
from random import Random

from recommendation.motherboard import supports


def cost(parts):
    return sum(p.price for p in parts.values())


def identity(parts):
    return tuple(parts[k].offer["product_url"] for k in sorted(parts))


def shortlist(pools, baseline, assisted, limit=200):
    """Retain both controls and sample different platforms and spending trade-offs.

    Never materialize the full product. Within each platform use price-sorted
    prefixes so every random choice leaves enough for the cheapest remaining parts.
    """
    from recommendation.build import MEMORY

    rng = Random(91)
    cap = cost(baseline)
    found = {}

    def keep(parts):
        if len(found) < limit and cost(parts) <= cap:
            found.setdefault(identity(parts), parts)

    keep(baseline)
    keep(assisted)
    ordered = {k: sorted(v, key=lambda p: (p.price, p.offer["model"])) for k, v in pools.items()}
    memory = defaultdict(list)
    for r in ordered["ram"]:
        memory[r.specs["ddr"]].append(r)
    platforms = []
    extras = {k: ordered[k] for k in ("ssd", "gpu") if k in ordered}
    for cpu in ordered["cpu"]:
        by_ddr = defaultdict(list)
        for board in ordered["motherboard"]:
            ddr = board.specs["ddr"]
            if (ddr in memory and ddr in MEMORY[cpu.specs["socket"]]
                    and supports(board.specs, cpu.specs, ddr)):
                by_ddr[ddr].append(board)
        for ddr, boards in by_ddr.items():
            options = dict(extras, ram=memory[ddr], motherboard=boards)
            floor = cpu.price + sum(v[0].price for v in options.values())
            if floor <= cap:
                platforms.append((cpu, options, floor))

    # Rotate which category gets first choice. Alternate economy and higher
    # specification options rather than ordering everything by the old utility.
    rng.shuffle(platforms)
    for attempt in range(limit * 4):
        if not platforms or len(found) >= limit:
            break
        cpu, options, floor = platforms[attempt % len(platforms)]
        parts, slack = {"cpu": cpu}, cap - floor
        keys = list(options)
        rng.shuffle(keys)
        for k in keys:
            items = options[k]
            end = bisect_right(items, slack + items[0].price, key=lambda p: p.price)
            choose_low = rng.random() < (0.85 if k == "motherboard" else 0.40)
            part = items[0] if choose_low else items[rng.randrange(end)]
            parts[k] = part
            slack -= part.price - items[0].price
        keep(parts)

    # Sparse budgets can have only a few options. Search one-part swaps too.
    if len(found) < 5:
        for original in list(found.values()):
            for k, items in ordered.items():
                for part in items:
                    trial = dict(original, **{k: part})
                    cpu, board = trial["cpu"].specs, trial["motherboard"].specs
                    ddr = trial["ram"].specs["ddr"]
                    if ddr in MEMORY[cpu["socket"]] and supports(board, cpu, ddr):
                        keep(trial)
                    if len(found) >= limit:
                        return list(found.values())
    return list(found.values())
