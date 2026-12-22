# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/pages/02_Dhaka_Area_Map.py - Dhaka Area Map page
# Shows Taha's map graph and plots
# ------------------------------------------------------------

"""The 20-area graph the search algorithms run on."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd
import streamlit as st

from app.common import boot, graph, show_figure
from modules.graph.map_graph import straight_km, validate_graph
from modules.viz.plots import draw_graph

boot(
    "Dhaka Area Map",
    "Twenty areas and thirty-four roads. The kilometres are driving distances "
    "from the public OSRM router on 10 December 2026, not a survey. "
    "The straight-line check uses real latitude and longitude, so A* stays admissible. "
    "North is up on the sketch. The map under it is OpenStreetMap.",
)

if st.button("Load demo example"):
    st.rerun()

g = graph()
problems = validate_graph(g)
if problems:
    st.error("Graph problems: " + "; ".join(problems))
else:
    st.success(
        "Graph check passed: connected, and every road is at least as long as the straight line."
    )

from modules.viz.real_map import dhaka_map
from streamlit_folium import st_folium

st_folium(dhaka_map(g), height=480, returned_objects=[], key="area_map")
show_figure(draw_graph(g, title="Same areas, schematic layout"))

rows = []
for start, nbrs in g.adj.items():
    for end, km in nbrs:
        if start < end:
            rows.append(
                {
                    "from": start,
                    "to": end,
                    "road km": km,
                    "straight km": round(straight_km(g, start, end), 2),
                    "zone from": g.zone[start],
                }
            )
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
st.caption(
    "Road km is always at least the straight-line km, so the A* heuristic is admissible. "
    "On Agent Run the same map colours each dot by priority and opens a popup when you click it."
)
