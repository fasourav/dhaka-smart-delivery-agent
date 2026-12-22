# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/pages/05_TSP_GA.py - TSP and genetic algorithm page
# Runs Taha's TSP solvers
# ------------------------------------------------------------

"""Nearest neighbour, brute force and the genetic algorithm."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st

from app.common import area_names, boot, graph, show_figure
from modules.tsp.brute_force import brute_force
from modules.tsp.ga import genetic_algorithm
from modules.tsp.nearest_neighbour import nearest_neighbour
from modules.viz.plots import draw_graph, plot_convergence

DEMO = ["Gulshan 1", "Uttara", "Dhanmondi", "Old Dhaka", "Mirpur 10", "Bashundhara"]

boot(
    "TSP and Genetic Algorithm",
    "One rider leaves the depot, visits every chosen stop once, and comes back. "
    "Nearest neighbour is quick. Brute force tries every order (only up to 8 stops). "
    "The genetic algorithm evolves a population of orders.",
)

if "tsp_depot" not in st.session_state:
    st.session_state.tsp_depot = "Karwan Bazar"
    st.session_state.tsp_stops = DEMO

if st.button("Load demo example"):
    st.session_state.tsp_depot = "Karwan Bazar"
    st.session_state.tsp_stops = DEMO
    st.rerun()

g = graph()
depot = st.selectbox("Depot", area_names(), key="tsp_depot")
stops = st.multiselect(
    "Stops",
    [name for name in area_names() if name != depot],
    key="tsp_stops",
)

if len(stops) < 1:
    st.info("Pick at least one stop.")
    st.stop()

nn = nearest_neighbour(g, depot, stops)
ga = genetic_algorithm(g, depot, stops, seed=42)
exact = None
if len(stops) <= 8:
    exact = brute_force(g, depot, stops)

rows = [
    {"method": "Nearest neighbour", "km": nn.cost_km},
    {"method": "Genetic algorithm (seed 42)", "km": ga.cost_km},
]
if exact:
    rows.append({"method": "Brute force (optimal)", "km": exact.cost_km})
else:
    st.warning("More than 8 stops, so brute force is skipped.")
st.dataframe(rows, hide_index=True, width="stretch")
st.write("GA tour: " + " → ".join([depot, *ga.order, depot]))
st.write("Nearest neighbour: " + " → ".join([depot, *nn.order, depot]))
if exact:
    st.write("Optimal: " + " → ".join([depot, *exact.order, depot]))

show_figure(plot_convergence(ga.history))
show_figure(draw_graph(g, ga.full_path, "GA tour"))
