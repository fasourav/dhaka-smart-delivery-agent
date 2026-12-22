# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/common.py - Shared helpers for the Streamlit pages
# Loads Fardin's data_io and Taha's map graph
# ------------------------------------------------------------

"""Shared helpers for the Streamlit pages. No algorithms live here."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st

from agent.data_io import load_config, load_orders, load_riders, load_slots
from modules.graph.map_graph import load_graph


def boot(title: str, lead: str) -> None:
    """Page title plus one plain-English sentence about the page."""
    # Home.py already calls set_page_config before st.navigation. A second
    # call from a module page is ignored so the wide layout stays.
    try:
        st.set_page_config(page_title=title, page_icon="🛵", layout="wide")
    except st.errors.StreamlitAPIException:
        pass
    st.title(title)
    st.caption("Dhaka Smart Delivery Agent · AI route planning and dispatch")
    st.write(lead)


@st.cache_resource
def graph():
    return load_graph()


@st.cache_resource
def config():
    return load_config()


@st.cache_data
def orders():
    return load_orders()


@st.cache_data
def riders():
    return load_riders()


@st.cache_data
def slots():
    return load_slots()


def area_names():
    return list(graph().adj)


def show_figure(fig):
    st.pyplot(fig, clear_figure=True)


def orders_frame(order_list) -> pd.DataFrame:
    rows = []
    for order in order_list:
        rows.append(
            {
                "id": order.order_id,
                "area": order.area,
                "type": order.type,
                "priority": order.priority or "",
                "vehicle": order.vehicle or "",
                "cold box": order.cold_box,
                "window": f"{order.window[0]}–{order.window[1]}",
                "ETA min": None if order.eta_min is None else round(order.eta_min, 1),
                "P(late) Bayes": (
                    None if order.p_late_bayes is None else round(order.p_late_bayes, 3)
                ),
                "P(late) NN": None if order.p_late_nn is None else round(order.p_late_nn, 3),
            }
        )
    return pd.DataFrame(rows)
