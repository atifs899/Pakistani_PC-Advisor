"""CPU recommendations from audited retailer offers and local model estimates."""
from collections import defaultdict

from ml.predict import UnknownModel, load_predictor
from preprocessing.audit_cpu import model
from preprocessing.training import PROCESSED, read
from recommendation.cpu import top_three


class CpuAdvisor:
    def __init__(self, listings, predict, coverage=()):
        self.listings = listings
        self.predict = predict
        self.names = {row["model"] for row in listings if row["model"]}
        self.specs = {r["model"]: r for r in coverage}

    @classmethod
    def load(cls):
        coverage = PROCESSED / "cpu_coverage.csv"
        try:
            predict = load_predictor("cpu")
        except FileNotFoundError:
            predict = None
        return cls(read(PROCESSED / "cpu_audit.csv"), predict,
                   read(coverage) if coverage.exists() else ())

    def _score(self, cpu, reference):
        row = self.specs.get(cpu, {})
        if (not reference.get("socket") or not reference.get("blender_version")
                or row.get("socket") != reference["socket"]
                or row.get("blender_version") != reference["blender_version"]
                or int(row.get("runs") or 0) < 3):
            return None
        score = float(row.get("blender_score") or 0)
        return score if score > 0 else None

    def recommend(self, name, *, unavailable=(), budget=None):
        cpu = model(name)
        if cpu not in self.names:
            raise ValueError(f"No exact CPU in the audited catalog for {name!r}")
        if budget is not None and (type(budget) is not int or budget <= 0):
            raise ValueError("Budget must be a positive whole number of PKR")

        groups = defaultdict(list)
        for offer in top_three(self.listings, unavailable):
            price = int(offer["price_pkr"])
            if budget is None or price <= budget:
                groups[offer["model"]].append(dict(offer, price_pkr=price))

        try:
            estimate = self.predict(cpu) if self.predict else None
        except UnknownModel:
            estimate = None
        exact = groups[cpu]
        for offer in exact:
            offer["below_estimate_pkr"] = None if estimate is None else estimate - offer["price_pkr"]
        reference = self.specs.get(cpu, {})
        score = self._score(cpu, reference)
        cap = budget or estimate or (exact[0]["price_pkr"] if exact else None)
        similar, value = [], []
        if score:
            for offer in exact:
                offer["score_per_1000_pkr"] = score * 1000 / offer["price_pkr"]
            for other, offers in groups.items():
                if other == cpu or not offers:
                    continue
                other_score = self._score(other, reference)
                if not other_score or other_score * 100 < 90 * score:
                    continue
                best = offers[0]
                item = dict(best, blender_score=other_score,
                            performance_change_pct=100 * (other_score - score) / score,
                            score_per_1000_pkr=other_score * 1000 / best["price_pkr"])
                if other_score * 100 <= 110 * score:
                    similar.append(item)
                if cap and best["price_pkr"] <= cap:
                    value.append(item)

        def ranked(items, key):
            return [dict(row, rank=i) for i, row in enumerate(sorted(items, key=key)[:3], 1)]

        return dict(model=cpu, predicted_pkr=estimate, budget_pkr=budget, exact=exact,
                    socket=reference.get("socket"), blender_score=score, value_cap_pkr=cap,
                    similar=ranked(similar, lambda r: (abs(r["performance_change_pct"]),
                                                       r["price_pkr"], r["model"])),
                    value=ranked(value, lambda r: (-r["score_per_1000_pkr"],
                                                   r["price_pkr"], r["model"])))
