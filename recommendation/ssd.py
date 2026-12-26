"""Compare capacity per rupee within the same drive interface and format."""
from ml.predict import UnknownModel, load_predictor
from preprocessing.ssd import normalize
from recommendation.engine import Advisor


class SsdAdvisor(Advisor):
    """Compare storage capacity among drives with matching physical interfaces."""
    component = "ssd"
    normalize = staticmethod(normalize)
    score_field = "capacity_gb"
    series_predict = None
    brand_predict = None

    @classmethod
    def load(cls):
        """Attach any available specialist predictors to the general drive advisor."""
        advisor = super().load()
        for level in ("series", "brand"):
            try:
                setattr(advisor, level + "_predict", load_predictor("ssd_" + level))
            except FileNotFoundError:
                pass
        return advisor

    def _estimate(self, selected, brand):
        """Try the series and brand predictors in order before using the general estimate."""
        for source, predict in (("series", self.series_predict), ("brand", self.brand_predict)):
            if predict:
                try:
                    return predict(selected), source
                except UnknownModel:
                    pass
        return super()._estimate(selected, brand)

    def _score(self, name, reference):
        """Return capacity only for matching interfaces and sufficiently specific drive formats."""
        row = self.specs.get(name, {})
        if (reference.get("form_factor") in (None, "", "Unspecified", "M.2")
                or not reference.get("interface")
                or any(row.get(k) != reference[k] for k in ("form_factor", "interface"))):
            return None
        return int(row.get("capacity_gb") or 0) or None
