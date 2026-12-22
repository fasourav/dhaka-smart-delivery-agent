# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/pages/10_Fuzzy_Logic.py - Fuzzy Logic page
# Runs Hamim's fuzzy delay system
# ------------------------------------------------------------

"""Mamdani fuzzy delay: traffic and hour to minutes."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd
import streamlit as st

from app.common import boot, show_figure
from modules.fuzzy.delay_fis import DelayFIS
from modules.viz.plots import plot_memberships

boot(
    "Fuzzy Logic",
    "40% traffic is not fully 'low' and not fully 'high'. It is 0.5 'medium'. "
    "Each rule takes the minimum of its inputs, the outputs are clipped and stacked with max, "
    "and the centroid of that shape is the delay in minutes.",
)

fis = DelayFIS()
if "fz_t" not in st.session_state:
    st.session_state.fz_t = 40
    st.session_state.fz_h = 8.0

if st.button("Load demo example"):
    st.session_state.fz_t = 40
    st.session_state.fz_h = 8.0
    st.rerun()

traffic = st.slider("Traffic %", 0, 100, key="fz_t")
hour = st.slider("Hour", 0.0, 24.0, key="fz_h", step=0.5)
detail = fis.explain(traffic, hour)
st.metric("Estimated extra delay", f"{detail['delay']:.1f} min")
st.caption(
    "Worked example in the plan: traffic 40 at 08:00 is about 36.7 min. Dashboard default 55% at 11:00 is about 22.4 min."
)
show_figure(plot_memberships(fis, {"traffic": traffic, "hour": hour, "delay": detail["delay"]}))
fired = [rule for rule in detail["fired"] if rule["strength"] > 0]
st.subheader("Rules that fired")
st.dataframe(pd.DataFrame(fired), hide_index=True, width="stretch")
st.write(
    "Output clip (max strength of each delay word):",
    {k: round(v, 3) for k, v in detail["clip"].items()},
)
