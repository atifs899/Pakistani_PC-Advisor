from ml.components import COMPONENTS
from ml.components import motherboard
from preprocessing.motherboard import parse


def test_board_features_and_grouping(monkeypatch):
    board = COMPONENTS["motherboard"]
    name = "ASUS PRIME B760M K DDR4"
    assert board.family(name) == board.family("MSI PRO B760M A WIFI DDR5")
    row = {k: str(v) for k, v in parse(name).items()}
    row.update(stores="2", market_price_pkr="35000", exclusion="")
    monkeypatch.setattr(motherboard, "read", lambda path: [row])
    assert board.matrix(board.load_rows()).tolist() == [
        [7, 0, 1, 0, "ASUS", "PRIME", "LGA1700", "DDR4", "B", "B760"]]
