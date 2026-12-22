# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/pages/08_Expert_System.py - Expert System page
# Runs Joty's priority expert system
# ------------------------------------------------------------

"""Forward chaining and four conflict-resolution strategies."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd
import streamlit as st

from app.common import boot
from modules.expert.priority_rules import forward_chain, load_rules

boot(
    "Expert System",
    "IF-THEN rules decide the priority. When several rules match, a strategy picks one. "
    "Try a food order 12 km away: salience says HIGH, specificity says NORMAL. "
    "Same rules, different answer.",
)

if "es_type" not in st.session_state:
    st.session_state.es_type = "food"
    st.session_state.es_dist = 12.0
    st.session_state.es_strategy = "salience"

if st.button("Load demo example"):
    st.session_state.es_type = "food"
    st.session_state.es_dist = 12.0
    st.session_state.es_express = False
    st.session_state.es_vip = False
    st.session_state.es_fragile = False
    st.session_state.es_strategy = "salience"
    st.rerun()

rules = load_rules()
c1, c2, c3 = st.columns(3)
kind = c1.selectbox(
    "Type", ["food", "medicine", "document", "parcel", "electronics"], key="es_type"
)
distance = c2.number_input("Distance from depot (km)", 0.0, 40.0, key="es_dist", step=0.5)
strategy = c3.selectbox(
    "Conflict resolution", ["salience", "specificity", "recency", "order"], key="es_strategy"
)
express = st.checkbox("express", key="es_express")
vip = st.checkbox("VIP", key="es_vip")
fragile = st.checkbox("fragile", key="es_fragile")

facts = {"type": kind, "distance": float(distance)}
if express:
    facts["express"] = True
if vip:
    facts["vip"] = True
if fragile:
    facts["fragile"] = True
memory, trace = forward_chain(facts, rules, strategy)
st.metric("Priority", memory.get("priority", "—"))
st.write("Working memory:", memory)
st.dataframe(pd.DataFrame(trace), hide_index=True, width="stretch")

st.subheader("The 11 rules")
st.dataframe(
    pd.DataFrame(
        [
            {
                "id": rule.id,
                "if": " AND ".join(rule.conditions),
                "then": rule.then,
                "salience": rule.salience,
            }
            for rule in rules
        ]
    ),
    hide_index=True,
    width="stretch",
)
