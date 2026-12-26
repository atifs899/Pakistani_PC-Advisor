"""CPU-specific feature definitions and variant grouping."""
import re

from ml.base import Component
from ml.eda import load
from preprocessing.audit_cpu import model


def family(name):
    """Hold out suffix variants such as 5600, 5600X and 5600G together."""
    return re.sub(r"(?<=\d)[A-Z][A-Z0-9 ]*$", "", name)


CPU = Component(
    name="cpu",
    numeric=("blender_score", "cores", "threads", "boost_ghz", "release_year"),
    categorical=("brand", "socket"),
    load_rows=load,
    normalize=model,
    family=family,
)
