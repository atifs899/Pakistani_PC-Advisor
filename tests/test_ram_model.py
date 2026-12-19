import pytest

from ml.components import COMPONENTS
from ml.components import ram
from preprocessing.ram import profile
from ml.ram_hybrid import supported


def test_brand_support_counts_distinct_training_families():
    names = ["Lexar | DDR4 8GB 3200 MT/s DIMM", "Lexar | DDR4 8GB 3200 MT/s SO-DIMM",
             "Lexar | DDR4 16GB 3200 MT/s DIMM", "Lexar | DDR5 16GB 5600 MT/s DIMM"]
    assert supported(names) == {"Lexar"}
    assert not supported(names, "DDR5 16GB 5600")
    spec = COMPONENTS["ram_brand"]
    assert spec.family(names[0]) == spec.family(names[0].replace("Lexar", "Ease"))
    assert spec.normalize(names[0]) == names[0]


def test_ram_groups_and_features(monkeypatch):
    spec = COMPONENTS["ram"]
    name = "DDR5 32GB 6000 MT/s DIMM (2x16GB) CL36"
    assert spec.family(name) == spec.family("DDR5 32GB 6000 MT/s SO-DIMM")
    assert spec.family(name) != spec.family(name.replace("6000", "6400"))
    row = {key: str(value) for key, value in profile(name).items()}
    row.update(stores="1", market_price_pkr="50000", exclusion="")
    monkeypatch.setattr(ram, "read", lambda path: [row])
    assert spec.matrix(spec.load_rows()).tolist() == [[32, 5, 6000, "DDR5", "DIMM", "2", "CL36"]]
    row["capacity_gb"] = "64"
    with pytest.raises(ValueError, match="Invalid RAM"):
        spec.load_rows()
