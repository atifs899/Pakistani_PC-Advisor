"""Compare the audit's grouped count with direct enumeration on a small catalog."""
from itertools import product
from types import SimpleNamespace

import pytest

from research.ranking_audit import count_builds, pair_prices, platform_costs


def item(price, **specs):
    return SimpleNamespace(price=price, specs=specs)


@pytest.mark.parametrize("gpu", [False, True])
@pytest.mark.parametrize("minimum", [0, 512, 1024])
def test_counts_preserve_ties_and_exclude_wrong_platforms(gpu, minimum):
    pools = dict(cpu=[item(30, socket="AM5"), item(40, socket="AM5")],
                 motherboard=[item(10, socket="AM5", ddr="DDR5", chipset="B650"),
                              item(5, socket="AM4", ddr="DDR4", chipset="B450")],
                 ram=[item(5, ddr="DDR4"), item(10, ddr="DDR5"), item(10, ddr="DDR5")],
                 ssd=[item(5, capacity_gb=256), item(10, capacity_gb=512)])
    if gpu:
        pools["gpu"] = [item(20), item(30)]
    costs = platform_costs(pools)
    prices = pair_prices(pools, minimum)
    expected = [cpu + 10 + ram + price + card
                for cpu, ram, (size, price), card in product(
                    [30, 40], [10, 10], [(256, 5), (512, 10)], [20, 30] if gpu else [0])
                if size >= minimum]
    for budget in range(110):
        assert count_builds(costs, prices, budget) == sum(x <= budget for x in expected)
