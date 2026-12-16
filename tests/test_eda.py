import pytest

from ml.eda import PRICE, leave_one_out, price_bounds, summary, load


def test_held_out_price_never_enters_fit():
    scores = [1, 2, 3, 4]
    estimates, baseline = leave_one_out(scores, [10, 20, 30, 900])
    assert estimates[-1] == pytest.approx(40)
    assert baseline[-1] == 20


def test_exact_line():
    rows = [{"blender_score": x, PRICE: 5 + x*2} for x in range(1, 8)]
    result = summary(rows)
    assert result["r2"] == pytest.approx(1)
    assert result["mae"] == pytest.approx(0)
    assert result["baseline"] > 0


def test_outlier_fences():
    assert price_bounds([1, 2, 3, 4, 100]) == (-1, 7)


def test_mismatched_snapshots_rejected(tmp_path):
    (tmp_path / "cpu_training.csv").write_text("model\na\n")
    (tmp_path / "cpu_coverage.csv").write_text("model,exclusion\nb,\n")
    with pytest.raises(ValueError, match="same unique"):
        load(tmp_path)


def test_report_includes_every_observation_and_escapes_names():
    from bs4 import BeautifulSoup
    from ml.report import render

    rows = [dict(model=f"AMD <test> {i}", brand="AMD", cores=i, threads=2*i,
                 boost_ghz=4, socket="AM4", release_year=2020, runs=8,
                 stores=2, confirmed_stores=1, blender_score=i*45, market_price_pkr=i*5000)
            for i in range(1, 6)]
    page = BeautifulSoup(render(rows), "html.parser")
    assert len(page.select("circle")) == 5
    assert len(page.select("details tr")) == 6
    assert page.find("test") is None
    assert sum(int(m["value"]) for m in page.select("meter")) == 5
