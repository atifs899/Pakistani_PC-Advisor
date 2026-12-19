from ml.components.ssd import family
from ml.ssd_hybrid import routes, tier


def test_holdout_removes_related_drives_from_support():
    drives = ["Samsung 990 PRO 1TB NVMe M.2 2280", "Samsung 990 PRO 2TB NVMe M.2 2280",
              "Samsung 980 1TB NVMe M.2 2280", "Samsung 980 500GB NVMe M.2 2280",
              "Samsung 9100 PRO 4TB NVMe M.2 2280"]
    assert family(drives[0]) == family(drives[2])
    assert tier(drives[0], routes(drives)) == "ssd_series"
    assert tier(drives[0], routes(drives, family(drives[0]))) == "ssd_brand"
    assert tier(drives[0], routes(drives[:3], family(drives[0]))) == "ssd"
