"""End-to-end safeguards for the experimental PC builder."""
import csv

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

from ml.ranking import choices, features, score
from ml.train_ranker import metrics, rated, split
from research.review_results import report
from recommendation.build import USAGES, recommend_build
from recommendation.motherboard import supports
from recommendation.shortlist import cost, identity
from ui.catalog import CATEGORIES


@pytest.fixture(scope="module")
def advisors():
    return {k: v.loader() for k, v in CATEGORIES.items()}


@pytest.mark.parametrize("usage", USAGES)
def test_ranker_safety(advisors, usage):
    result = recommend_build(advisors, 300000, usage, reserve=None, allow_used=False,
                             include_candidates=True)
    options = result["candidates"]
    assert 3 <= len(options) <= 200
    assert len(set(map(identity, options))) == len(options)
    for parts in options:
        assert cost(parts) <= result["baseline_subtotal"] <= 300000 - result["reserve"]
        assert supports(parts["motherboard"].specs, parts["cpu"].specs, parts["ram"].specs["ddr"])
        assert all(p.offer["condition"] != "used" for p in parts.values())
        assert ("gpu" in parts) == bool(USAGES[usage].min_vram)
        if USAGES[usage].preferred_storage:
            assert int(parts["ssd"].specs["capacity_gb"]) >= 512
    assert choices(result, "rules")[0]["parts"] == result["baseline"]
    assert choices(result, "assisted")[0]["parts"] == result["assisted"]
    scores, source = score(result)
    best = choices(result, "learned")
    assert len(best) == 3 and source == "simulated"
    assert scores[options.index(best[0]["parts"])] == max(scores)
    assert not {"utility", "proxy", "rules", "assisted"} & features(options[0], usage, 300000).keys()


def test_pinned_hidden_and_missing_model(advisors, tmp_path):
    base = recommend_build(advisors, 300000, "Gaming")
    excluded = base["parts"]["ssd"].offer["product_url"]
    board = base["parts"]["motherboard"].offer["model"]
    result = recommend_build(advisors, 300000, "Gaming", hidden=[excluded],
                             motherboard=board, include_candidates=True)
    for parts in result["candidates"]:
        assert excluded not in identity(parts)
        assert parts["motherboard"].offer["model"] == board
    for content in (None, "{"):
        file = tmp_path / "broken.json"
        if content:
            file.write_text(content)
        first = choices(result, "learned", file)[0]
        assert first["warning"] and first["parts"] == result["assisted"]


def test_sparse_and_infeasible(advisors):
    low = recommend_build(advisors, 50000, "Gaming", reserve=None, include_candidates=True)
    assert not low["parts"] and "candidates" not in low
    minimum = recommend_build(advisors, low["minimum"], "Gaming", include_candidates=True)
    assert 1 <= len(choices(minimum, "learned")) <= 3


def test_metrics_and_partition():
    assert metrics(np.array([4, 2, 0]), [0, 1, 2]) == (1, 1, 1)
    assert metrics(np.array([0, 0]), [0, 1]) == (None, 1, None)
    groups = [dict(budget=b, pilot=False, rows=[dict(hardware=[i]) for i in ids])
              for b, ids in [(200000, [1, 2, 3]), (320000, [3, 4])]]
    train, test = split(groups)
    assert len(test) == len(train) == 1
    assert [r["hardware"] for r in train[0]["rows"]] == [[1], [2]]


def test_blinded_votes(tmp_path):
    groups = [dict(scenario="S001", rows=[dict(id="x"), dict(id="y")])]
    file = tmp_path / "ratings.csv"
    with file.open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["reviewer", "scenario", "build", "rating"])
        for user in ("aa", "bb", "cc"):
            writer.writerows([[user, "S001", "x", 4], [user, "S001", "y", 1]])
    assert next(rated(groups, [file]))["y"].tolist() == [4, 1]
    with pytest.raises(ValueError):
        list(rated(groups, [file, file]))


def test_real_builder_interface():
    app = AppTest.from_file("../app.py", default_timeout=45).run()
    app.selectbox(key="ranking_mode").select("Learned ranking (experimental)").run()
    assert not app.exception and len(app.table[0].value) == 3
    assert any("Simulated ratings" in c.value for c in app.caption)
    assert len(app.radio[0].options) == 3
    app.radio[0].set_value(app.radio[0].options[1]).run()
    assert not app.exception and len(app.get("link_button")) == 5
    app.button(key="replace_gpu").click().run()
    assert not app.exception and app.session_state["build_hidden"]
    app.button(key="restore_build").click().run()
    app.number_input(key="build_budget").set_value(135000).run()
    assert not app.exception
    assert any("Largest contributions" in c.value for c in app.caption)


def test_review_ui(tmp_path, monkeypatch):
    import json
    import ml.ranking_data as data
    monkeypatch.setattr(data, "OUT", tmp_path)
    rows = [dict(id=k, cost=100, offers={"cpu": ["model", "", 100, "unknown", "in_stock", "store", "date"]})
            for k in ("x", "y")]
    group = dict(scenario="S001", pilot=True, usage="Gaming", budget=150, reserve=50, rows=rows)
    (tmp_path / "groups.jsonl").write_text(json.dumps(group))
    app = AppTest.from_file("../review_builds.py", default_timeout=30).run()
    app.text_input[0].set_value("local_test").run()
    app.radio[0].set_value(4)
    app.button[0].click().run()
    assert not app.exception and app.get("download_button")[0].label == "Download 1 ratings"


def test_review_comparison_excludes_incomplete_votes(advisors, tmp_path):
    from ml.ranking_data import encode, review_subset
    result = recommend_build(advisors, 200000, "Gaming", include_candidates=True)
    rows = review_subset(list(encode(result)))
    groups = [dict(scenario="fixture", rows=rows)]
    files = []
    for i in range(3):
        path = tmp_path / f"test{i}.csv"
        files.append(path)
        with path.open("w", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(["reviewer", "scenario", "build", "rating"])
            for grade, row in enumerate(rows):
                writer.writerow([f"test{i}", "fixture", row["id"], grade])
    assert report(groups, files[:2])["groups"] == 0
    result = report(groups, files)
    assert result["groups"] == 1 and result["agreement"] == 1
    assert not result["pilot_gate"] and 0 <= result["ranker"]["ndcg3"] <= 1
