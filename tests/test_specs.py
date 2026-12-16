from preprocessing import specs


def test_vendor_names_preserve_suffix():
    assert specs.spec_model("Intel® Core™ i7 processor 14700KF") == "Intel Core i7-14700KF"
    assert specs.spec_model("AMD Ryzen™ 5 5600XT") == "AMD Ryzen 5 5600XT"


def test_specs_exact_join(monkeypatch):
    def table(vendor):
        if vendor == "intel":
            yield {"CpuName": "Intel Core i5-12400F Processor", "Total Cores": "6",
                   "Total Threads": "12", "Max Turbo Frequency": "4.40 GHz",
                   "Sockets Supported": "FCLGA1700", "Launch Date": "Q1'22"}

    monkeypatch.setattr(specs, "table", table)
    records = specs.specs({"Intel Core i5-12400", "Intel Core i5-12400F"})
    assert list(records) == ["Intel Core i5-12400F"]
    row = records["Intel Core i5-12400F"]
    assert (row["release_year"], row["boost_ghz"], row["socket"]) == (2022, 4.4, "LGA1700")
