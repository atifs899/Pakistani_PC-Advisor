"""CPU recommendations from audited retailer offers and local model estimates."""
from collections import defaultdict

from ml.predict import UnknownModel, load_predictor
from preprocessing.audit_cpu import model
from preprocessing.training import PROCESSED, read
from recommendation.cpu import top_three


class CpuAdvisor:
    def __init__(self, listings, predict):
        self.listings = listings
        self.predict = predict
        self.names = {row["model"] for row in listings if row["model"]}

    @classmethod
    def load(cls):
        return cls(read(PROCESSED / "cpu_audit.csv"), load_predictor("cpu"))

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
            estimate = self.predict(cpu)
        except UnknownModel:
            estimate = None
        exact = groups[cpu]
        for offer in exact:
            offer["below_estimate_pkr"] = None if estimate is None else estimate - offer["price_pkr"]
        return dict(model=cpu, predicted_pkr=estimate, budget_pkr=budget, exact=exact)
