# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/pages/03_Uninformed_Search.py - Uninformed Search page
# Runs Taha's uninformed search
# ------------------------------------------------------------

"""BFS, DFS, UCS, DLS and IDS, with a step trace."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd
import streamlit as st

from app.common import area_names, boot, graph, show_figure
from modules.search.uninformed import SEARCHERS, dls
from modules.viz.plots import draw_graph

boot(
    "Uninformed Search",
    "These algorithms do not know which direction the goal is. "
    "BFS uses the fewest roads, UCS uses the fewest kilometres, "
    "DFS dives deep, and IDS repeats a depth limit of 0, 1, 2, ...",
)

if "u_start" not in st.session_state:
    st.session_state.u_start = "Mohammadpur"
    st.session_state.u_goal = "Bashundhara"
    st.session_state.u_algo = "UCS"

if st.button("Load demo example"):
    st.session_state.u_start = "Mohammadpur"
    st.session_state.u_goal = "Bashundhara"
    st.session_state.u_algo = "UCS"
    st.rerun()

names = area_names()
c1, c2, c3, c4 = st.columns(4)
start = c1.selectbox("From", names, key="u_start")
goal = c2.selectbox("To", names, key="u_goal")
algo = c3.selectbox("Algorithm", list(SEARCHERS) + ["DLS"], key="u_algo")
limit = c4.number_input("DLS depth limit", 0, 19, 3)

g = graph()
if algo == "DLS":
    result = dls(g, start, goal, int(limit))
else:
    result = SEARCHERS[algo](g, start, goal)

m1, m2, m3 = st.columns(3)
m1.metric("Cost", "no path" if not result.found else f"{result.cost_km:.1f} km")
m2.metric("Nodes expanded", result.expanded)
m3.metric("Roads", 0 if not result.found else len(result.path) - 1)
if result.found:
    st.write(" → ".join(result.path))
else:
    st.warning("No path. For DLS, raise the depth limit. For a missing road, check the map.")

show_figure(draw_graph(g, result.path if result.found else None, result.algorithm))

st.subheader("Compare all uninformed algorithms")
rows = []
for name, function in SEARCHERS.items():
    other = function(g, start, goal)
    rows.append(
        {
            "algorithm": name,
            "km": None if not other.found else other.cost_km,
            "expanded": other.expanded,
            "roads": None if not other.found else len(other.path) - 1,
        }
    )
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

with st.expander("Step trace (each row is one expansion)"):
    st.dataframe(pd.DataFrame(result.trace).head(40), hide_index=True, width="stretch")
