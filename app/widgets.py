# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/widgets.py - Streamlit pieces shared by Agent Run and the search pages
# Shared UI for Agent Run and Taha's search pages
# ------------------------------------------------------------

"""Streamlit pieces shared by Agent Run and the search pages.

Algorithms stay in modules/. This file only draws.
"""

from __future__ import annotations

import time

import pandas as pd
import streamlit as st

from modules.plan.summary import PRIORITY_COLOUR, priority_mark, vehicle_mark
from modules.search.playback import format_search_frame, format_tour_frame


def style_orders(frame: pd.DataFrame):
    """Colour the priority column and put a bike or car icon on the vehicle."""
    shown = frame.copy()
    if "vehicle" in shown.columns:
        shown["vehicle"] = [vehicle_mark(value) or value for value in shown["vehicle"]]
    if "priority" not in shown.columns:
        return shown

    def paint(value: str) -> str:
        colour = PRIORITY_COLOUR.get(str(value), "")
        if not colour:
            return ""
        return f"background-color: {colour}; color: white; font-weight: 600"

    return shown.style.map(paint, subset=["priority"])


def why_title(card: dict) -> str:
    """Header line for one Why? expander."""
    return (
        f"{priority_mark(card.get('priority'))} {card.get('order_id')} — "
        f"{card.get('priority')}, {vehicle_mark(card.get('vehicle'))}, rider {card.get('rider')}"
    )


def think_player(frames: list[dict], key: str, kind: str = "search") -> None:
    """Step slider plus Play. Play walks the frames in an st.empty loop.

    `kind` is 'search' (frontier and f=g+h) or 'tour' (the path growing).
    """
    if not frames:
        st.info("Nothing to play yet.")
        return
    last = len(frames) - 1
    formatter = format_tour_frame if kind == "tour" else format_search_frame
    if last <= 0:
        st.text(formatter(frames[0]))
        return
    step_key = f"{key}_step"
    if step_key not in st.session_state:
        st.session_state[step_key] = 0

    def _nudge(delta: int) -> None:
        current = int(st.session_state.get(step_key, 0))
        st.session_state[step_key] = max(0, min(last, current + delta))

    step = st.slider("Step", 0, last, key=step_key)
    left, right = st.columns(2)
    left.button("Step", key=f"{key}_next", on_click=_nudge, args=(1,))
    if right.button("Play", key=f"{key}_play"):
        box = st.empty()
        start = int(step)
        for index in range(start, len(frames)):
            box.text(formatter(frames[index]))
            time.sleep(0.04)
        return
    st.text(formatter(frames[int(step)]))
