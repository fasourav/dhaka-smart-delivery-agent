# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/pages/06_CSP.py - CSP scheduling page
# Runs Joty's rider scheduler
# ------------------------------------------------------------

"""Backtracking, MRV and forward checking for rider time slots."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd
import streamlit as st

from app.common import boot, slots
from modules.csp.rider_scheduler import demo_orders, demo_riders, is_valid_schedule, solve_schedule

boot(
    "CSP: Rider Scheduling",
    "Each order needs a rider and a time slot. The slot must be inside the window, "
    "the rider must cover the zone, a car-only order needs a car, the slot must fall "
    "inside the rider's shift, and a rider has a per-slot capacity plus a max for the shift. "
    "MRV picks the hardest order first. Forward checking deletes values that just became impossible.",
)

if "csp_bad" not in st.session_state:
    st.session_state.csp_bad = False

c1, c2 = st.columns(2)
if c1.button("Load demo example"):
    st.session_state.csp_bad = False
    st.rerun()
if c2.button("Load impossible example"):
    st.session_state.csp_bad = True
    st.rerun()

orders = demo_orders(st.session_state.csp_bad)
riders = demo_riders()
labels = slots()
st.write(
    "Riders: "
    + ", ".join(
        f"{r.rider_id} ({r.vehicle}, cap {r.capacity}, {'/'.join(r.zones)})" for r in riders
    )
)

rows = []
for mrv, fc, name in (
    (False, False, "plain backtracking"),
    (True, False, "MRV only"),
    (False, True, "forward checking only"),
    (True, True, "MRV + forward checking"),
):
    result = solve_schedule(orders, riders, labels, use_mrv=mrv, use_forward_checking=fc)
    rows.append(
        {
            "setting": name,
            "result": "solved" if result.assignment else "no solution",
            "backtracks": result.backtracks,
            "assignments tried": result.assignments,
        }
    )
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

best = solve_schedule(orders, riders, labels, True, True)
if best.assignment:
    st.success(
        best.message
        + " "
        + ("valid." if is_valid_schedule(best.assignment, orders, riders) == [] else "INVALID")
    )
    table = []
    for order in orders:
        rider, slot = best.assignment[order.order_id]
        table.append(
            {"order": order.order_id, "zone": order.zone, "rider": rider, "slot": labels[slot]}
        )
    st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch")
else:
    st.error(best.message)
