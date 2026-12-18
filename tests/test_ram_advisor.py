from preprocessing.ram import profile
from recommendation.engine import RamAdvisor


def test_memory_recommendations():
    kit = "DDR5 32GB 6000 MT/s DIMM (2x16GB) CL30"
    faster = kit.replace("6000", "6400")
    names = [kit] * 4 + [faster, kit.replace("DIMM", "SO-DIMM"), kit.replace("DDR5", "DDR4"),
                         kit.replace("2x16", "1x32"), kit.replace("DIMM", "Unspecified"),
                         kit.replace("32GB", "64GB").replace("2x16", "2x32")]
    offers = [dict(model=name, store="a", product_url=str(i), price_pkr=100 + i,
                   status="candidate", availability="in_stock") for i, name in enumerate(names)]
    advisor = RamAdvisor(offers, lambda name: 110, map(profile, names))
    result = advisor.recommend(kit, unavailable=["0"])
    assert [r["price_pkr"] for r in result["exact"]] == [101, 102, 103]
    assert result["exact"][0]["below_estimate_pkr"] == 9
    assert "blender_score" not in result
    for section in ("similar", "value"):
        assert [r["model"] for r in result[section]] == [faster]
        assert result[section][0]["speed_mt"] == 6400
    assert not advisor.recommend(kit, budget=103)["similar"]
    assert not advisor.recommend(names[-2])["similar"]
