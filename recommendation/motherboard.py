"""Board comparisons by platform, without assigning performance scores."""
from preprocessing.motherboard import normalize
from recommendation.cpu import top_three
from recommendation.engine import Advisor


def supports(board, cpu, ddr):
    """Platform screening only. BIOS and the vendor CPU list still need checking."""
    if board["socket"] != cpu["socket"] or ddr not in {"DDR4", "DDR5"} or board["ddr"] != ddr:
        return False
    chip = board["chipset"]
    if cpu["socket"] == "AM4":
        generation = cpu["model"].split()[-1][0]
        if chip in {"A320", "B350", "X370"}:
            return False
        if generation in {"1", "2"}:
            return chip in {"B450", "X470"}
        if "3200G" in cpu["model"] or "3400G" in cpu["model"]:
            return chip not in {"A520", "B550"}
    if chip in {"H410", "B460"} and "-11" in cpu["model"]:
        return False
    return True


class BoardAdvisor(Advisor):
    """Rank boards by price within socket and memory constraints."""
    component = "motherboard"
    normalize = staticmethod(normalize)

    def recommend(self, name, *, unavailable=(), budget=None):
        """Rank same-chipset and budget-limited platform alternatives separately."""
        result = super().recommend(name, unavailable=unavailable, budget=budget)
        ref = self.specs.get(result["model"], {})
        if ref.get("ddr") not in {"DDR4", "DDR5"}:
            return result
        choices = []
        for row in top_three(self.listings, unavailable):
            spec = self.specs.get(row["model"], {})
            price = int(row["price_pkr"])
            if (row["rank"] != 1 or row["model"] == result["model"]
                    or spec.get("socket") != ref["socket"] or spec.get("ddr") != ref["ddr"]
                    or (budget is not None and price > budget)):
                continue
            choices.append(dict(row, price_pkr=price, chipset=spec["chipset"]))
        for item in sorted(choices, key=lambda r: (r["price_pkr"], r["model"])):
            for section, match in (("similar", item["chipset"] == ref["chipset"]),
                                   ("value", item["price_pkr"] <= (result["value_cap_pkr"] or 0))):
                group = result[section]
                if match and len(group) < 3:
                    group.append(dict(item, rank=len(group) + 1))
        return result

    def _score(self, name, reference):
        """Disable the shared benchmark ranking because boards use platform and price."""
        return None
