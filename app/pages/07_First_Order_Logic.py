# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/pages/07_First_Order_Logic.py - First-Order Logic page
# Runs Joty's Prolog bridge and fallback rules
# ------------------------------------------------------------

"""Editable Prolog-style knowledge base and a backward-chaining proof."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd
import streamlit as st

from app.common import boot
from modules.logic.fallback_rules import parse_kb, prove
from modules.logic.prolog_bridge import PrologRules

SAMPLE = """needsCar(X) :- fragile(X), far(X).
needsCar(X) :- heavy(X).
needsCar(X) :- bulky(X).
needsColdBox(X) :- perishable(X), far(X).
useBike(X) :- order(X), not needsCar(X).
canCarry(R, X) :- rider(R), hasCar(R), needsCar(X).
canCarry(R, X) :- rider(R), order(X), not needsCar(X).

order(o1). order(o2). order(o3). order(o4).
fragile(o1). far(o1).
heavy(o2).
perishable(o3). far(o3).
fragile(o4).
rider(rahim). rider(karim). hasCar(karim).
"""

boot(
    "First-Order Logic",
    "Rules like needsCar(X) :- fragile(X), far(X) mean: for every X, "
    "if X is fragile and far, then X needs a car. The engine starts from your question "
    "and works backwards to the facts. 'not' means 'cannot be proved'.",
)

if "fol_kb" not in st.session_state:
    st.session_state.fol_kb = SAMPLE
    st.session_state.fol_q = "needsCar(X)"

if st.button("Load demo example"):
    st.session_state.fol_kb = SAMPLE
    st.session_state.fol_q = "canCarry(R, o1)"
    st.rerun()

kb_text = st.text_area("Knowledge base", height=280, key="fol_kb")
query = st.text_input("Question", key="fol_q")
examples = ["needsCar(X)", "useBike(X)", "needsColdBox(X)", "canCarry(R, o1)", "canCarry(rahim, X)"]
st.caption("Try: " + ", ".join(examples))

clauses, errors = parse_kb(kb_text)
if errors:
    st.error(" ; ".join(errors))
else:
    result = prove(clauses, query or "needsCar(X)")
    if result["yes"]:
        st.success("YES")
        if result["solutions"] and result["solutions"] != [{}]:
            st.dataframe(pd.DataFrame(result["solutions"]), hide_index=True, width="stretch")
    else:
        st.error("NO — cannot be proved from this knowledge base.")
    with st.expander("Proof trace"):
        st.code("\n".join(result["trace"][:80]) or "(empty)")

engine = PrologRules()
st.caption(
    "The agent uses "
    + ("SWI-Prolog" if engine.engine_name == "prolog" else "the Python fallback")
    + " for the vehicle decision. This page always shows the Python proof so you can edit the text."
)
