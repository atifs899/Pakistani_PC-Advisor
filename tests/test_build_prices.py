from ml.predict import UnknownModel
from recommendation.engine import CpuAdvisor, RamAdvisor
from recommendation.ssd import SsdAdvisor


def test_build_uses_the_matching_price_pipeline():
    ram = RamAdvisor([], lambda name: 100)
    ram.brand_predict = lambda key: 130
    ram.brand_predict.family_mape_pct = 11.36
    name = "DDR4 16GB 3200 MT/s DIMM"
    assert ram.build_estimate(name, "Lexar") == (130, "brand", 11.36)
    assert ram.build_estimate(name) == (100, "general", None)
    ssd = SsdAdvisor([], None)
    ssd.series_predict = lambda name: 400
    assert ssd.build_estimate("Drive")[1] == "series"


def test_build_estimates_can_fall_back_or_be_missing():
    def missing(name):
        raise UnknownModel(name)

    ssd = SsdAdvisor([], None)
    ssd.series_predict = missing
    ssd.brand_predict = lambda name: 310
    assert ssd.build_estimate("Drive") == (310, "brand", None)
    assert CpuAdvisor([], missing).build_estimate("CPU") == (None, "unavailable", None)
    assert CpuAdvisor([], None).build_estimate("CPU") == (None, "unavailable", None)
