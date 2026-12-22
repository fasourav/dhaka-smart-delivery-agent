# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/pages/15_Algorithm_Comparison.py - Algorithm Comparison page
# Runs Taha's search comparison and plots
# ------------------------------------------------------------

"""Every search algorithm, on one pair and across the whole map."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd
import streamlit as st

from app.common import area_names, boot, graph, show_figure
from modules.search.compare import compare_all_pairs, compare_pair, summarise
from modules.viz.plots import plot_bars

boot(
    "Compare algorithms",
    "Pick two areas, or ask for every ordered pair. The table shows kilometres, "
    "nodes expanded, time, and whether the route matches UCS (the shortest road). "
    "Hill climbing can fail, so its kilometres are blank when it gets stuck.",
)

names = area_names()
if "cmp_start" not in st.session_state:
    st.session_state.cmp_start = "Mohammadpur"
    st.session_state.cmp_goal = "Bashundhara"

if st.button("Load demo example"):
    st.session_state.cmp_start = "Mohammadpur"
    st.session_state.cmp_goal = "Bashundhara"
    st.rerun()

c1, c2 = st.columns(2)
start = c1.selectbox("From", names, key="cmp_start")
goal = c2.selectbox("To", names, key="cmp_goal")
g = graph()

if start == goal:
    st.warning("Pick two different areas.")
else:
    pair = compare_pair(g, start, goal)
    st.subheader(f"{start} → {goal}")
    st.dataframe(pd.DataFrame(pair), hide_index=True, width="stretch")
    show_figure(plot_bars(pair, "expanded", "Nodes expanded on this pair", "nodes"))
    show_figure(plot_bars(pair, "km", "Kilometres on this pair (0 means no path)", "km"))

if st.button("Compare every pair"):
    st.session_state.cmp_all = summarise(compare_all_pairs(g))

if st.session_state.get("cmp_all"):
    st.subheader("Every ordered pair")
    st.caption(
        f"{len(g.adj) * (len(g.adj) - 1)} directed pairs, seven algorithms. "
        "optimal_rate is the share of pairs where the kilometres match UCS."
    )
    frame = pd.DataFrame(st.session_state.cmp_all)
    st.dataframe(frame, hide_index=True, width="stretch")
    show_figure(
        plot_bars(st.session_state.cmp_all, "mean_expanded", "Mean nodes expanded", "nodes")
    )
    show_figure(
        plot_bars(st.session_state.cmp_all, "optimal_rate", "Share of optimal routes", "rate")
    )
