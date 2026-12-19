from ml.predict import UnknownModel
from preprocessing.ram import profile
from recommendation.engine import RamAdvisor


def test_brand_before_ranking_and_cross_brand_alternatives():
    kit = "DDR4 16GB 3200 MT/s DIMM"
    rows = [dict(model=kit, brand=b, price_pkr=i, product_url=str(i), store="a",
                 availability="in_stock", status="candidate")
            for i, b in enumerate(["Ease"] * 3 + ["Lexar"] * 4, 1)]
    advisor = RamAdvisor(rows, lambda name: 5, [profile(kit)])
    advisor.brand_predict = lambda name: 8
    result = advisor.recommend(kit, brand="Lexar", unavailable=["4"], budget=6)
    assert [o["price_pkr"] for o in result["exact"]] == [5, 6]
    assert result["exact"][0]["below_estimate_pkr"] == 3
    assert result["estimate_source"] == "brand"
    assert result["similar"][0]["brand"] == result["value"][0]["brand"] == "Ease"
    assert advisor.recommend(kit)["predicted_pkr"] == 5

    def sparse(name):
        raise UnknownModel(name)

    advisor.brand_predict = sparse
    assert advisor.recommend(kit, brand="Lexar")["estimate_source"] == "general"
    assert not advisor.recommend(kit, brand="Lexar", budget=2)["exact"]
