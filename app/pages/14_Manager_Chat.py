# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/pages/14_Manager_Chat.py - Manager Chat page
# Runs Hamim's chat parser
# ------------------------------------------------------------

"""The same chat box as Agent Run, on its own page so it is easy to demo."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st

from agent.controller import DeliveryAgent
from agent.models import Conditions
from app.common import boot, config, graph, orders, riders, slots
from modules.chat.parser import HELP, apply_chat

boot(
    "Manager chat",
    "Type a short command. A small pattern matcher (not a language model) "
    "turns it into an agent action. Unknown sentences get the help text.",
)

if "mgr_state" not in st.session_state:
    agent = DeliveryAgent(graph(), config())
    condition = Conditions(55, 11, False)
    plan = agent.run(orders(), riders(), slots(), condition)
    st.session_state.mgr_state = {
        "orders": orders(),
        "conditions": condition,
        "blocked": [],
        "areas": list(graph().adj),
        "plan": plan,
        "graph": graph(),
    }
    st.session_state.mgr_log = []

if st.button("Load demo example"):
    st.session_state.mgr_text = "why is o1 urgent?"
    st.rerun()

st.text_input("Message", key="mgr_text", placeholder="add an urgent medicine order to Banani")
if st.button("Send"):
    reply, new_state = apply_chat(
        st.session_state.mgr_text,
        st.session_state.mgr_state,
        DeliveryAgent(graph(), config()),
        riders(),
        slots(),
    )
    st.session_state.mgr_state = new_state
    st.session_state.mgr_log.append((st.session_state.mgr_text, reply))

if not st.session_state.mgr_log:
    st.code(HELP)
for message, reply in st.session_state.mgr_log[-8:]:
    st.markdown(f"**You:** {message}")
    st.text(reply)

plan = st.session_state.mgr_state.get("plan")
if plan is not None:
    st.metric("Current total km", f"{plan.total_km:.1f}")
