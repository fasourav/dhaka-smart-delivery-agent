# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/pages/01_Agent_PEAS.py - Agent PEAS page
# ------------------------------------------------------------

"""What kind of agent this is, in the PEAS table from the textbook."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st

from app.common import boot

boot(
    "Agent and PEAS",
    "A utility-based agent does not only ask 'did I reach the goal?'. "
    "It scores each plan and keeps the one with the highest score.",
)

if st.button("Load demo example"):
    st.rerun()

a, b, c, d = st.columns(4)
a.info("**P — Performance**\n\nShort routes, on-time deliveries, urgent orders first.")
b.info(
    "**E — Environment**\n\n20 Dhaka areas, orders, traffic, rain, riders. Partly hidden and random."
)
c.info("**A — Actuators**\n\nA route, a vehicle, a priority, a rider and a time slot.")
d.info("**S — Sensors**\n\nThe order form, a traffic slider, the clock, and a rain checkbox.")

st.subheader("One cycle")
st.write(
    "Percepts (orders, traffic, weather) → update what we believe → "
    "score the options with U → output the actions. The actions change the world, "
    "so the next batch of orders is a new cycle."
)
st.latex(r"U = \sum_i w(priority_i)\,(1 - P(late_i)) \;-\; 0.5 \times \text{total km}")
st.caption("Weights: URGENT 4, HIGH 3, NORMAL 2, LOW 1. These live in config.yaml.")

st.subheader("Environment properties")
st.table(
    {
        "Property": ["Observable", "Deterministic", "Episodic", "Static", "Discrete", "Agents"],
        "This project": [
            "Partially",
            "Stochastic",
            "Sequential",
            "Dynamic",
            "Discrete (a graph)",
            "Multi-agent only in the game",
        ],
        "Why": [
            "Tomorrow's traffic is not known exactly",
            "The same road can take a different time",
            "The route you pick changes the later stops",
            "Traffic changes while you are planning",
            "Areas are nodes and roads are edges",
            "The rival-courier game has two players",
        ],
    }
)

st.subheader("Which technique is used where")
st.table(
    {
        "Topic": [
            "Uninformed search",
            "Informed search",
            "TSP and genetic algorithm",
            "Constraint satisfaction",
            "First-order logic",
            "Expert system",
            "Bayes",
            "Fuzzy logic",
            "Machine learning",
            "Adversarial search",
        ],
        "Module": ["M02", "M03", "M04", "M05", "M06", "M07", "M08", "M09", "M10", "M11"],
        "Page": [
            "Uninformed Search",
            "Informed Search",
            "TSP GA",
            "CSP",
            "First Order Logic",
            "Expert System",
            "Uncertainty",
            "Fuzzy Logic",
            "Machine Learning",
            "Game Search",
        ],
    }
)
