from preprocessing.motherboard import parse
from recommendation.motherboard import BoardAdvisor, supports


def test_platform_limits():
    cpu = dict(socket="AM4", model="AMD Ryzen 5 2600")
    assert not supports(parse("MSI B550M PRO"), cpu, "DDR4")
    assert supports(parse("MSI B450M PRO"), cpu, "DDR4")
    intel = dict(socket="LGA1700", model="Intel Core i5-12400")
    assert not supports(parse("ASUS PRIME B760M K DDR5"), intel, "DDR4")
    assert not supports(parse("ASUS PRIME B760M K"), intel, "DDR5")
    assert supports(parse("ASUS PRIME B760M K DDR4"), intel, "DDR4")


def test_board_alternatives():
    specs = [parse(n) for n in ("MSI PRO B760M A DDR4", "ASUS PRIME B760M K D4",
                                "MSI B760M DDR5", "MSI H610M DDR4", "MSI B450M PRO")]
    rows = [dict(model=s["model"], price_pkr=100 + i, product_url=str(i),
                 availability="in_stock", store="a", status="candidate")
            for i, s in enumerate(specs)]
    advisor = BoardAdvisor(rows, lambda name: 110, specs)
    result = advisor.recommend(rows[0]["model"])
    assert [r["price_pkr"] for r in result["similar"]] == [101]
    assert [r["price_pkr"] for r in result["value"]] == [101, 103]
    assert not advisor.recommend(rows[0]["model"], budget=100)["value"]
