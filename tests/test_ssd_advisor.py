from ml.predict import UnknownModel
from preprocessing.ssd import parse
from recommendation.ssd import SsdAdvisor


def test_ssd_prices_and_compatible_alternatives():
    drive = "Samsung 990 PRO 1TB NVMe M.2 2280"
    other = "Kingston NV3 1TB NVMe M.2 2280"
    names = [drive] * 4 + [other, other.replace("2280", "2230"), "Lexar NS100 1TB SATA 2.5in",
                           other.replace("1TB", "2TB"), other.replace(" 2280", "")]
    rows = [dict(model=name, store="a", product_url=str(i), price_pkr=100 + i,
                 status="candidate", availability="in_stock") for i, name in enumerate(names)]
    advisor = SsdAdvisor(rows, lambda n: 110, [dict(parse(n), model=n) for n in names])
    advisor.series_predict = lambda n: 115
    result = advisor.recommend(drive, unavailable=["0"])
    assert [r["price_pkr"] for r in result["exact"]] == [101, 102, 103]
    assert result["estimate_source"] == "series"
    assert [r["model"] for r in result["similar"]] == [other]
    assert result["value"][0]["capacity_gb"] == 2000
    assert not advisor.recommend(drive, budget=103)["value"]
    assert not advisor.recommend(names[-1])["similar"]

    def sparse(name):
        raise UnknownModel(name)

    advisor.series_predict = sparse
    advisor.brand_predict = lambda n: 112
    assert advisor.recommend(drive)["estimate_source"] == "brand"
    advisor.brand_predict = sparse
    assert advisor.recommend(drive)["estimate_source"] == "general"
    advisor.predict = None
    assert advisor.recommend(drive)["predicted_pkr"] is None
