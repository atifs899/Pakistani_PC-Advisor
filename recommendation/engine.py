"""Component recommendations from audited retailer offers and local model estimates."""
from collections import defaultdict
from functools import lru_cache

from ml.components.ram import brand_key
from ml.predict import UnknownModel, load_predictor
from preprocessing.audit_cpu import model
from preprocessing.gpu import gpu_model
from preprocessing.ram import ram_model
from preprocessing.training import PROCESSED, read
from recommendation.cpu import top_three


class Advisor:
    """Share offer ranking across categories while delegating compatibility and scoring."""
    score_field = "blender_score"

    def __init__(self, listings, predict, coverage=()):
        """Index coverage by model and bind the optional predictor to this catalog."""
        self.listings = listings
        self.predict = predict
        self.names = {row["model"] for row in listings if row["model"]}
        self.specs = {r["model"]: r for r in coverage}
        # Cache only stable catalog estimates, never a user's price, budget or exclusions.
        self.build_estimate = lru_cache(maxsize=2048)(self._build_estimate)

    def _build_estimate(self, model, brand=None):
        """Reuse component search routing, including RAM and SSD fallbacks."""
        try:
            amount, source = self._estimate(model, brand)
        except (ValueError, OverflowError):
            return None, "unavailable", None
        if not amount or amount <= 0:
            return None, "unavailable", None
        predictor = self.predict if source == "general" else getattr(self, source + "_predict")
        return amount, source, getattr(predictor, "family_mape_pct", None)

    @classmethod
    def load(cls):
        """Load audited listings even when coverage or a fitted model is missing."""
        coverage = PROCESSED / f"{cls.component}_coverage.csv"
        try:
            predict = load_predictor(cls.component)
        except FileNotFoundError:
            predict = None
        return cls(read(PROCESSED / f"{cls.component}_audit.csv"), predict,
                   read(coverage) if coverage.exists() else ())

    def _score(self, name, reference):
        """Return a benchmark score only for comparable hardware and benchmark releases."""
        row = self.specs.get(name, {})
        if (not self.compatible(row, reference) or not reference.get("blender_version")
                or row.get("blender_version") != reference["blender_version"]
                or int(row.get("runs") or 0) < 3):
            return None
        score = float(row.get("blender_score") or 0)
        return score if score > 0 else None

    def recommend(self, name, *, unavailable=(), budget=None):
        """Validate the normalized selection and optional whole-PKR spending limit."""
        selected = self.normalize(name)
        if selected not in self.names:
            raise ValueError(f"No exact {self.component.upper()} in the audited catalog for {name!r}")
        if budget is not None and (type(budget) is not int or budget <= 0):
            raise ValueError("Budget must be a positive whole number of PKR")

        return self._rank(selected, unavailable, budget)

    def _rank(self, selected, unavailable, budget, brand=None):
        """Build separate exact, similar and value lists after hidden links and budget filters."""
        groups = defaultdict(list)
        listings = self.listings
        if brand:
            # Split before taking three so cheaper brands cannot displace exact matches.
            listings = (dict(r, model=(r["model"], r.get("brand", ""))) for r in listings if r["model"])
        for offer in top_three(listings, unavailable):
            price = int(offer["price_pkr"])
            if budget is None or price <= budget:
                key = offer["model"]
                groups[key].append(dict(offer, model=key[0] if brand else key, price_pkr=price))

        estimate, source = self._estimate(selected, brand)
        target = (selected, brand) if brand else selected
        exact = groups[target]
        for offer in exact:
            offer["below_estimate_pkr"] = None if estimate is None else estimate - offer["price_pkr"]
        reference = self.specs.get(selected, {})
        score = self._score(selected, reference)
        cap = budget or estimate or (exact[0]["price_pkr"] if exact else None)
        similar, value = [], []
        if score:
            for offer in exact:
                offer["score_per_1000_pkr"] = score * 1000 / offer["price_pkr"]
            for other, offers in groups.items():
                if other == target or not offers:
                    continue
                other_score = self._score(offers[0]["model"], reference)
                if not other_score or other_score * 100 < 90 * score:
                    continue
                best = offers[0]
                item = dict(best, **{self.score_field: other_score},
                            performance_change_pct=100 * (other_score - score) / score,
                            score_per_1000_pkr=other_score * 1000 / best["price_pkr"])
                if other_score * 100 <= 110 * score and (not brand or other[1] and other[1] != brand):
                    similar.append(item)
                if cap and best["price_pkr"] <= cap:
                    value.append(item)

        def ranked(items, key):
            """Sort an alternative group and assign display ranks to its first three entries."""
            return [dict(row, rank=i) for i, row in enumerate(sorted(items, key=key)[:3], 1)]

        return dict(model=selected, predicted_pkr=estimate, budget_pkr=budget,
                    estimate_source=source, brand=brand, exact=exact,
                    socket=reference.get("socket"), **{self.score_field: score}, value_cap_pkr=cap,
                    similar=ranked(similar, lambda r: (abs(r["performance_change_pct"]),
                                                       r["price_pkr"], r["model"])),
                    value=ranked(value, lambda r: (-r["score_per_1000_pkr"],
                                                   r["price_pkr"], r["model"])))


    def _estimate(self, selected, brand):
        """Keep store offers usable when the catalog lacks an estimate for this model."""
        if self.predict:
            try:
                return self.predict(selected), "general"
            except UnknownModel:
                pass
        return None, "unavailable"


class CpuAdvisor(Advisor):
    """Compare processors on a known shared socket."""
    component = "cpu"
    normalize = staticmethod(model)

    @staticmethod
    def compatible(row, reference):
        """Require a confirmed socket on the reference processor and a matching candidate."""
        return bool(reference.get("socket")) and row.get("socket") == reference["socket"]


class GpuAdvisor(Advisor):
    """Compare graphics cards without reducing the selected memory capacity."""
    component = "gpu"
    normalize = staticmethod(gpu_model)

    @staticmethod
    def compatible(row, reference):
        """Require known VRAM and at least the reference card's capacity."""
        return int(row.get("vram_gb") or 0) >= int(reference.get("vram_gb") or 0) > 0


class RamAdvisor(Advisor):
    """Rank comparable memory configurations with optional brand-specific offers."""
    component = "ram"
    normalize = staticmethod(ram_model)
    score_field = "speed_mt"
    brand_predict = None

    @classmethod
    def load(cls):
        """Attach the brand predictor when available, keeping the general fallback."""
        advisor = super().load()
        try:
            advisor.brand_predict = load_predictor("ram_brand")
        except FileNotFoundError:
            pass
        return advisor

    def configurations(self, brand=None):
        """Return listing keys optionally restricted to one retailer-reported brand."""
        return {r["model"] for r in self.listings if r["model"] and
                (not brand or r.get("brand") == brand)}

    def recommend(self, name, *, unavailable=(), budget=None, brand=None):
        """Validate a brand and configuration together before ranking offers."""
        if not brand:
            return super().recommend(name, unavailable=unavailable, budget=budget)
        selected = self.normalize(name)
        if selected not in self.configurations(brand):
            raise ValueError("Unknown RAM brand and configuration combination")
        if budget is not None and (type(budget) is not int or budget <= 0):
            raise ValueError("Budget must be a positive whole number of PKR")
        return self._rank(selected, unavailable, budget, brand)

    def _estimate(self, selected, brand):
        """Use pooled prices when the brand has insufficient training support."""
        if brand and self.brand_predict:
            try:
                return self.brand_predict(brand_key(selected, brand)), "brand"
            except UnknownModel:
                pass
        return super()._estimate(selected, brand)

    def _score(self, name, reference):
        """Compare transfer rates only for matching generation, capacity, format and kit layout."""
        row = self.specs.get(name, {})
        if reference.get("form_factor") not in {"DIMM", "SO-DIMM"}:
            return None
        fields = ("ddr", "capacity_gb", "form_factor", "modules")
        if any(not reference.get(k) or row.get(k) != reference[k] for k in fields):
            return None
        return int(row.get("speed_mt") or 0) or None
