"""Run with python -m streamlit run app.py."""
from pathlib import Path

import streamlit as st

from ui.catalog import CATEGORIES
from ui.builder import builder
from ui.views import controls, header, hero, results

st.set_page_config(page_title="PC Search Adviser", page_icon=":material/memory:", layout="wide")
st.html(Path(__file__).parent / "ui/styles.css")


@st.cache_resource(show_spinner=False)
def load_advisor(category, revision):
    """Cache one advisor per category and file revision across Streamlit reruns."""
    return CATEGORIES[category].loader()


def current_advisor(key):
    """Invalidate cached listings and predictors when any registered input changes."""
    sources = CATEGORIES[key].sources
    revision = tuple(p.stat().st_mtime_ns if p.exists() else None for p in sources)
    return load_advisor(key, revision)


def main():
    """Dispatch the current session to PC Builder or a single component search."""
    key = st.session_state.setdefault("category", "build")
    try:
        if key == "build":
            builder(current_advisor)
            return
        advisor = current_advisor(key)
        header(advisor)
        name, budget = controls(key, advisor)
        hidden = st.session_state.setdefault(f"hidden_{key}", set())
        filters = {"brand": st.session_state.ram_brand} if key == "ram" else {}
        result = advisor.recommend(name, budget=budget, unavailable=hidden, **filters)
        if budget and not result["exact"]:
            unrestricted = advisor.recommend(name, unavailable=hidden, **filters)["exact"]
            if unrestricted:
                result["lowest_outside_budget"] = int(unrestricted[0]["price_pkr"])
    except FileNotFoundError:
        st.error("No audited offers found. Run the collection and audit steps in README.md.")
        for code, category in CATEGORIES.items():
            if code != key and category.loader and category.sources[0].exists():
                if st.button(f"Switch to {category.label}"):
                    st.session_state.category = code
                    st.rerun()
        return
    except ValueError as exc:
        st.error(str(exc))
        return
    hero(key, advisor, result)
    results(key, result, hidden)
    st.caption("Confirm stock, condition and checkout prices with each store.")


main()
