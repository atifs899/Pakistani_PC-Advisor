from preprocessing.training import VERSION, integrate


def offer(store, price, **kwargs):
    return dict({"model": "Test", "store": store, "price_pkr": str(price),
                 "status": "candidate", "condition": "unknown", "flags": "",
                 "availability": "in_stock"}, **kwargs)


def sample(version=VERSION, runs=5):
    return dict(model="Test", samples=runs, blender_score=121, version=version)


def test_one_vote_per_store_and_no_used_or_flagged_prices():
    listings = [offer("a", 100), offer("a", 200), offer("b", 250, flags="verify_stock",
                availability="unknown"), offer("c", 30, condition="used"),
                offer("d", 40, status="exclude"), offer("e", 500, flags="price_gap")]
    row, = integrate(listings, [sample()], {"Test": {"cores": 6}})
    assert row["market_price_pkr"] == 200
    assert row["stores"] == 2 and row["confirmed_stores"] == 1
    assert row["cores"] == 6 and not row["exclusion"]


def test_coverage_keeps_unmatched_and_low_sample_models():
    listing = offer("a", 100)
    row, = integrate([listing], [sample("other")], {})
    assert row["exclusion"] == "missing_benchmark|missing_specs"
    row, = integrate([listing], [sample(runs=2)], {"Test": {}})
    assert row["exclusion"] == "few_runs"
