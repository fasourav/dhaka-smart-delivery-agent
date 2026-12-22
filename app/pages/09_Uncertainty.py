# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/pages/09_Uncertainty.py - Uncertainty page
# Runs Hamim's Bayes module
# ------------------------------------------------------------

"""Bayes' rule and certainty factors."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd
import streamlit as st

from app.common import boot
from modules.uncertainty.bayes import cf_combine, load_params, posterior_late

boot(
    "Uncertainty",
    "We do not know if a delivery will be late. Bayes' rule updates the 30% prior "
    "when we see rain and rush hour. With both, the chance rises to 75%.",
)

params = load_params()
if st.button("Load demo example"):
    st.session_state.by_rain = "yes"
    st.session_state.by_rush = "yes"
    st.rerun()

st.write(
    f"Defaults: P(late)={params['late']}, "
    f"P(rain|late)={params['rain_given_late']}, P(rain|on time)={params['rain_given_ontime']}, "
    f"P(rush|late)={params['rush_given_late']}, P(rush|on time)={params['rush_given_ontime']}."
)
c1, c2 = st.columns(2)
rain_label = c1.selectbox("Rain", ["yes", "no", "unknown"], key="by_rain")
rush_label = c2.selectbox("Rush hour", ["yes", "no", "unknown"], key="by_rush")
rain = None if rain_label == "unknown" else rain_label == "yes"
rush = None if rush_label == "unknown" else rush_label == "yes"
result = posterior_late(params, rain, rush)
st.metric("P(late | evidence)", f"{result['posterior'] * 100:.1f}%")
st.code(
    f"late term  = {result['numerator']:.4f}\n"
    f"on-time term = {result['on_time_term']:.4f}\n"
    f"P(evidence) = {result['evidence']:.4f}\n"
    f"posterior = {result['numerator']:.4f} / {result['evidence']:.4f} = {result['posterior']:.4f}"
)

rows = []
for rain_value, rush_value in ((True, True), (True, False), (False, True), (False, False)):
    rows.append(
        {
            "rain": rain_value,
            "rush": rush_value,
            "P(late)": round(posterior_late(params, rain_value, rush_value)["posterior"], 4),
        }
    )
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

st.subheader("Certainty factors")
a = st.slider("CF of the first piece of advice", -1.0, 1.0, 0.6)
b = st.slider("CF of the second piece of advice", -1.0, 1.0, 0.5)
st.write(f"Combined CF = **{cf_combine(a, b):.3f}**")
st.caption(
    "Both positive: a + b(1-a). Both negative: a + b(1+a). Mixed: (a+b) / (1 - min(|a|,|b|))."
)
