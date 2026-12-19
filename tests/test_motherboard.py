from preprocessing.motherboard import conflict, normalize, parse


def test_retail_suffix_and_platform():
    name = "GIGABYTE A520M K V2 DDR4"
    assert normalize("Gigabyte A520M-K V2 Motherboard, AMD A520, AM4") == name
    assert normalize(name) == name
    assert parse(name)["socket"] == "AM4"
    assert parse("MSI MAG X870E Tomahawk Wi-Fi")["wireless"] == 1
    assert not normalize("MSI B550M DDR5")
    assert not normalize("MSI B650M AM4")
    assert not normalize("MSI B650M combo Ryzen 7600")


def test_intel_ddr_variants():
    board = "ASUS PRIME B760M-K"
    assert parse(board)["ddr"] == "Unknown"
    assert normalize(board + " D4") == normalize(board + " DDR4")
    assert conflict(normalize(board + " D4"), normalize(board + " DDR5"))
    assert normalize("MSI PRO H610M-S DDR4 II") != normalize("MSI PRO H610M-S DDR4")
