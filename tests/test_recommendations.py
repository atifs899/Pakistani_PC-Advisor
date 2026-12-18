import pytest

from ml.predict import UnknownModel
from recommendation.engine import CpuAdvisor


CPU = "AMD Ryzen 5 5600"


def listing(price, name=CPU, **changes):
    return dict({"model": name, "price_pkr": str(price), "status": "candidate",
                 "product_url": f"https://example.org/{price}", "store": "shop",
                 "availability": "in_stock", "condition": "unknown"}, **changes)


def test_estimate_gaps_and_fallback():
    rows = [listing(i) for i in (32000, 33000, 35000, 38000)]
    advisor = CpuAdvisor(rows, lambda cpu: 36000)
    offers = advisor.recommend("Ryzen 5 5600", unavailable=[rows[0]["product_url"]])["exact"]
    assert [r["below_estimate_pkr"] for r in offers] == [3000, 1000, -2000]
    assert len(advisor.recommend(CPU, budget=33000)["exact"]) == 2
    assert "below_estimate_pkr" not in rows[0]
    with pytest.raises(ValueError):
        advisor.recommend(CPU, budget=-1)


def test_missing_prediction_keeps_exact_matches():
    def missing(cpu):
        raise UnknownModel(cpu)

    result = CpuAdvisor([listing(20000, condition="used")], missing).recommend(CPU)
    assert result["predicted_pkr"] is None
    assert result["exact"][0]["below_estimate_pkr"] is None
    with pytest.raises(ValueError):
        CpuAdvisor([listing(20000)], missing).recommend(CPU + "X")
