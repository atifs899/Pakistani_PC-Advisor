import pytest

from preprocessing.ssd import conflict, enrich, integrate, normalize, parse


@pytest.mark.parametrize("title", ["Samsung 990 PRO SSD NVMe", "Samsung 990 PRO USB 1TB",
                                   "Lexar NM620 512GB 1TB M.2", "WD SN850X enclosure 1TB",
                                   "Transcend 300S 128GB microSDXC", "Lexar NS100 SATA 6GB/s"])
def test_reject_ambiguous_or_non_drive(title):
    assert not parse(title)


def test_drive_identity():
    name = "Samsung 990 EVO PLUS 1TB NVMe M.2 2280"
    assert normalize("Samsung 990 EVO Plus 1TB SSD PCIe Gen4 x4 M.2 2280") == name
    assert normalize(name) == name
    assert not conflict(name, name.replace(" 2280", ""))
    assert conflict(name, name.replace("1TB", "2TB"))
    assert conflict(name, name.replace("EVO PLUS", "PRO"))
    assert normalize("Western Digital Blue SN5000 1TB NVMe") == "WD SN5000 1TB NVMe Unspecified"


def test_series_evidence_and_price_exclusions():
    def row(title, price, flags=""):
        return dict(raw_product_name=title, model=normalize(title), price_pkr=price,
                    flags=flags, store="a", condition="unknown", status="exclude" if flags else "candidate")
    rows = [row("Lexar NM620 1TB NVMe M.2 2280", 100),
            row("Lexar NM620 1TB SSD", 200, "unresolved"),
            row("Lexar NM620 1TB SSD", 5, "unresolved|out_of_stock")]
    enrich(rows)
    record, = integrate(rows)
    assert record["market_price_pkr"] == 150
    assert "form_factor" in rows[1]["inferred"]
