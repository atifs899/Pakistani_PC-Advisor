"""Separate local blind review app. Run streamlit run review_builds.py."""
import csv
from io import StringIO
import json
from random import Random
import re

import streamlit as st

from ml.ranking_data import OUT

st.set_page_config(page_title="PC Advisor review", layout="wide")
st.title("Which PC would you recommend?")
source = OUT / "groups.jsonl"
if not source.exists():
    st.info("Run python -m ml.ranking_data to prepare the review lists.")
    st.stop()


@st.cache_data
def pilot(version):
    with source.open(encoding="utf-8") as f:
        return {g["scenario"]: g for line in f if (g := json.loads(line))["pilot"]}


groups = pilot(source.stat().st_mtime_ns)
if not groups:
    st.warning("No feasible pilot scenarios in this snapshot.")
    st.stop()
reviewer = st.text_input("Anonymous reviewer code", help="Use a different code for each reviewer.")
if not re.fullmatch("[A-Za-z0-9_]{2,32}", reviewer):
    st.caption("Enter 2–32 letters, digits or underscores to start. Please omit personal details.")
    st.stop()
votes = st.session_state.setdefault(("votes_" + reviewer + str(source.stat().st_mtime_ns)), {})
sid = st.selectbox("Scenario", sorted(groups))
g = groups[sid]
st.subheader(f"{g['usage']} PC for Rs. {g['budget']:,}")
st.write(f"Reserve Rs. {g['reserve']:,} for the case, power supply, cooling and fees. Used parts are allowed.")
st.caption("Rate suitability from 0 (very poor) through 2 (acceptable) to 4 (excellent). "
           "Equal scores are fine. Leave a rating blank to abstain. Check for compatibility concerns.")
rows = g["rows"][:]
Random(reviewer + sid).shuffle(rows)
with st.form(f"{reviewer}_{sid}"):
    ratings = {}
    for i, r in enumerate(rows, 1):
        st.markdown(f"**Build {i} · Rs. {r['cost'] + g['reserve']:,} including reserve**")
        st.table([{"Part": k.upper(), "Model": v[0], "Brand": v[1], "PKR": v[2],
                   "Condition": v[3], "Stock": v[4], "Store": v[5], "Date": v[6][:10]}
                  for k, v in r["offers"].items()])
        key = r["id"]
        ratings[key] = st.radio(f"Build {i} rating", range(5), horizontal=True,
                                index=votes.get(sid, {}).get(key), key=f"{reviewer}_{sid}_{key}")
    if st.form_submit_button("Save scenario in this session"):
        votes[sid] = {k: v for k, v in ratings.items() if v is not None}
        st.success("Ratings saved in this tab. Download the CSV before closing.")
buffer = StringIO()
writer = csv.writer(buffer)
writer.writerow(["reviewer", "scenario", "build", "rating"])
for scenario, values in votes.items():
    for key, value in values.items():
        writer.writerow([reviewer, scenario, key, value])
st.download_button(f"Download {sum(map(len, votes.values()))} ratings", buffer.getvalue(),
                   f"ratings_{reviewer}.csv", "text/csv")
