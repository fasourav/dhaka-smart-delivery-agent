# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/pages/11_Machine_Learning.py - Machine Learning page
# Runs Hamim's classifiers
# ------------------------------------------------------------

"""Decision tree, Naive Bayes and the small neural network."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd
import streamlit as st

from app.common import boot, show_figure
from modules.ml.simulate_history import simulate_history
from modules.ml.predict import predict_late_proba
from modules.ml.train import train_and_evaluate, tree_text
from modules.uncertainty.bayes import is_rush_hour
from modules.viz.plots import plot_confusion

boot(
    "Machine Learning",
    "Three classifiers learn from 1,200 synthetic deliveries: will this one be late? "
    "The rows are fake. Distance is the real shortest-road km from Karwan Bazar to a "
    "random area, plus traffic, weather, hour and a coin-flip for bike or car. "
    "Seed 2026. The test set is 20% of the file. This is not company data.",
)


@st.cache_resource
def lab():
    frame = simulate_history(1200, 2026, path=None)
    metrics = train_and_evaluate(frame, seed=7)
    return frame, metrics


if st.button("Load demo example"):
    st.session_state.pr_d = 18.0
    st.session_state.pr_t = 90
    st.session_state.pr_w = 2
    st.session_state.pr_h = 18
    st.session_state.pr_p = 0
    st.rerun()

frame, metrics = lab()
st.write(
    f"{int(frame['late'].sum())} of {len(frame)} rows are late ({frame['late'].mean() * 100:.0f}%)."
)
show = metrics.drop(columns=["key"]).copy()
for column in ("accuracy", "precision_late", "recall_late", "f1_late"):
    show[column] = show[column].map(lambda value: round(float(value), 3))
st.dataframe(show, hide_index=True, width="stretch")

cols = st.columns(3)
for column, key, title in zip(
    cols, ("dt", "nb", "nn"), ("Decision tree", "Naive Bayes", "Neural network")
):
    row = metrics.set_index("key").loc[key]
    matrix = np.array([[row["tp"], row["fn"]], [row["fp"], row["tn"]]])
    with column:
        show_figure(plot_confusion(matrix, ["late", "on time"], title))

st.subheader("Predict one delivery")
c1, c2, c3, c4, c5 = st.columns(5)
distance = c1.number_input("Distance km", 0.0, 25.0, 12.0, key="pr_d")
traffic = c2.number_input("Traffic %", 0, 100, 70, key="pr_t")
weather = c3.selectbox(
    "Weather", [0, 1, 2], format_func=lambda w: ["clear", "rain", "storm"][w], key="pr_w"
)
hour = c4.number_input("Hour", 0, 23, 18, key="pr_h")
priority = c5.selectbox("Priority high?", [0, 1], key="pr_p")
features = {
    "distance": distance,
    "traffic": traffic,
    "weather": int(weather),
    "hour": int(hour),
    "rush": int(is_rush_hour(hour)),
    "priority": int(priority),
}
st.write(f"Neural net P(late) = **{predict_late_proba(features, 'nn'):.3f}**")
st.caption(f"Rush hour = {'yes' if features['rush'] else 'no'}.")

tree = metrics.attrs.get("models", {}).get("tree")
if tree:
    with st.expander("Decision tree (text)"):
        st.code(tree_text(tree))
with st.expander("First 12 rows of the synthetic data"):
    st.dataframe(frame.head(12), hide_index=True, width="stretch")
