# ------------------------------------------------------------
# Owner: Taha (Part 1 - Map, Search, Routing & Launching)
# File: modules/search/playback.py - Search playback frames for step and play
# ------------------------------------------------------------

"""Turn a finished search into a list of frames a page can step through.

The frames are data only. The Streamlit page draws them. The same search
always produces the same frames, because the search itself is deterministic.
"""

from __future__ import annotations

from agent.models import SearchResult


def search_frames(result: SearchResult) -> list[dict]:
    """One frame per node the search expands.

    Each frame records the node, g, h, f, the frontier still waiting, and the
    nodes already explored. For A*, f is g + h.
    """
    frames: list[dict] = []
    for index, step in enumerate(result.trace):
        g_value = step.get("g")
        h_value = step.get("h")
        f_value = step.get("f")
        frames.append(
            {
                "step": index + 1,
                "node": step.get("node"),
                "g": g_value,
                "h": h_value,
                "f": f_value,
                "frontier": list(step.get("frontier") or []),
                "explored": list(step.get("explored") or []),
                "equation": _equation(g_value, h_value, f_value),
            }
        )
    return frames


def tour_frames(path: list[str]) -> list[dict]:
    """One frame per stop added to a tour, from the depot outward."""
    frames = []
    for index in range(len(path)):
        frames.append({"step": index + 1, "built": list(path[: index + 1])})
    return frames


def format_search_frame(frame: dict) -> str:
    """Plain text for one search frame. The page can drop this into st.empty."""
    frontier = frame.get("frontier") or []
    waiting = ", ".join(f"{item['n']} (f={item['f']})" for item in frontier) or "(empty)"
    explored = ", ".join(frame.get("explored") or []) or "(none yet)"
    equation = frame.get("equation") or ""
    line = f"Step {frame['step']}: expand {frame['node']}."
    if equation:
        line += " " + equation
    return f"{line}\nFrontier: {waiting}\nExplored: {explored}"


def format_tour_frame(frame: dict) -> str:
    built = " → ".join(frame.get("built") or [])
    return f"Step {frame['step']}: tour so far {built}"


def _equation(g_value, h_value, f_value) -> str:
    if g_value is None or h_value is None or f_value is None:
        return ""
    return f"f = g + h = {g_value} + {h_value} = {f_value}"
