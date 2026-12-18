import json
import sys

import pytest

from ml.predict import UnknownModel
from recommendation.engine import CpuAdvisor, GpuAdvisor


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


def spec(name, score, socket="AM4", version="4.5.0", runs=10):
    return dict(model=name, blender_score=score, socket=socket, blender_version=version, runs=runs)


def test_value_and_similarity_are_distinct_and_respect_budget():
    catalog = [spec(CPU, 100), spec("a", 90), spec("b", 110), spec("c", 150),
               spec("d", 99, "AM5"), spec("e", 100, version="4.4.0"),
               spec("f", 89), spec("g", 100, runs=1)]
    rows = [listing(30000), listing(17000, "a"), listing(18000, "a"),
            listing(21000, "b"), listing(25000, "c")]
    rows += [listing(1000, key) for key in "defg"]
    advisor = CpuAdvisor(rows, lambda cpu: 26000, catalog)
    result = advisor.recommend(CPU)
    assert [x["model"] for x in result["similar"]] == ["a", "b"]
    assert [x["model"] for x in result["value"]] == ["c", "a", "b"]
    assert result["value"][0]["score_per_1000_pkr"] == 6
    assert result["exact"][0]["price_pkr"] == 30000
    result = advisor.recommend(CPU, budget=21000, unavailable=[rows[1]["product_url"]])
    assert not result["exact"]
    assert [x["price_pkr"] for x in result["value"]] == [21000, 18000]
    assert not advisor.recommend(CPU, budget=16000)["similar"]


def test_missing_benchmark_never_implies_similar_performance():
    result = CpuAdvisor([listing(32000), listing(20000, "a")], lambda cpu: 35000,
                        [spec(CPU, ""), spec("a", 100)]).recommend(CPU)
    assert result["exact"] and not result["value"] and not result["similar"]


def test_gpu_respects_capacity_and_suffixes():
    names = ["RTX 5060 TI 16GB", "RTX 5060 TI 8GB", "RTX 4060 TI 16GB"]
    rows = [listing(price, name) for price, name in zip([200000, 150000, 170000], names)]
    specs = [dict(spec(name, 100), vram_gb=gb) for name, gb in zip(names, [16, 8, 16])]
    advisor = GpuAdvisor(rows, lambda name: 190000, specs)
    result = advisor.recommend("NVIDIA RTX 5060 Ti 16GB")
    assert [r["price_pkr"] for r in result["exact"]] == [200000]
    for key in ("similar", "value"):
        assert [r["model"] for r in result[key]] == ["RTX 4060 TI 16GB"]
    with pytest.raises(ValueError):
        advisor.recommend("RTX 5060 Ti")


def test_json_cli_with_budget_and_skipped_url(monkeypatch, capsys):
    from recommendation.cpu import main

    rows = [listing(i) for i in (32000, 33000, 35000)]
    monkeypatch.setattr(CpuAdvisor, "load", lambda: CpuAdvisor(rows, None))
    monkeypatch.setattr(sys, "argv", ["cpu", CPU, "--skip", rows[0]["product_url"],
                                      "--budget", "34000", "--json"])
    main()
    result = json.loads(capsys.readouterr().out)
    assert result["predicted_pkr"] is None
    assert [o["product_url"] for o in result["exact"]] == [rows[1]["product_url"]]
