# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/pages/13_Day_and_Learning.py - Day and Learning page
# Runs Fardin's simulated day and Hamim's learning store
# ------------------------------------------------------------

"""Simulated day: events, re-planning, then a retrain on the day's outcomes."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd
import streamlit as st

from agent.controller import DeliveryAgent
from agent.models import Conditions
from app.common import boot, config, graph, orders, riders, slots
from modules.learning.history import accuracy_over_days, append_day, outcomes_from_plan
from modules.learning.store import list_days, reset_history, save_day
from modules.ml.simulate_history import simulate_history
from modules.replan.day import simulate_day

boot(
    "Day and learning",
    "A pretend working day. At 08:00 the agent plans. Later a new order arrives, "
    "rain starts, a road is blocked, and a rider goes home. Only the steps that "
    "the event affects are run again. At the end of the day the pretend outcomes "
    "are added to the history and the decision tree and Naive Bayes are retrained.",
)

if st.button("Load demo example"):
    st.session_state.day_ready = True
    st.session_state.day_token = st.session_state.get("day_token", 0) + 1
    st.rerun()

if st.button("Reset history"):
    reset_history()
    st.session_state.saved_token = None
    st.rerun()

if st.session_state.get("day_ready"):
    agent = DeliveryAgent(graph(), config())
    timeline = simulate_day(agent, orders(), riders(), slots(), Conditions(40, 8, False))
    rows = [
        {
            "time": moment["time"],
            "what changed": moment["event"],
            "steps re-run": ", ".join(moment["steps"]),
            "km": moment["total_km"],
            "orders": moment["n_orders"],
            "utility": round(moment["utility"], 2),
        }
        for moment in timeline
    ]
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    for moment in timeline:
        with st.expander(moment["time"]):
            for line in moment["changes"]:
                st.write(line)
    history = simulate_history(1200, 2026, path=None)
    last = timeline[-1]["plan"]
    day_rows = outcomes_from_plan(last, Conditions(80, 12, True), seed=11)
    grown = append_day(history, day_rows)
    scores = accuracy_over_days(grown, day_size=len(day_rows), seed=7)
    latest = scores[-1] if scores else {}
    if st.session_state.get("saved_token") != st.session_state.get("day_token"):
        day_rows = day_rows.copy()
        day_rows["p_late"] = [
            order.p_late_nn if order.p_late_nn is not None else order.p_late_bayes
            for order in last.orders
        ]
        save_day(day_rows, latest, label="simulated day")
        st.session_state.saved_token = st.session_state.day_token
    st.subheader("Accuracy after the day is added")
    st.dataframe(pd.DataFrame(scores), hide_index=True, width="stretch")
    st.caption(
        "Outcomes are a seeded coin-flip at each order's P(late). "
        "They are not real rider reports. The neural net is retrained on the Machine Learning page."
    )
else:
    st.info("Press Load demo example to run the day. It takes a few seconds.")

stored = list_days()
st.subheader("Days remembered on this computer")
if stored:
    st.dataframe(pd.DataFrame(stored), hide_index=True, width="stretch")
else:
    st.write("No days stored yet. Load the demo to write the first one.")
st.caption(
    "These rows live in data/agent_history.db and survive a restart. Reset history clears them."
)
