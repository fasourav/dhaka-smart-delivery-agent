# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/pages/04_Informed_Search.py - Informed Search page
# Runs Taha's informed search
# ------------------------------------------------------------

"""Greedy best-first, A*, and hill climbing."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd
import streamlit as st

from app.common import area_names, boot, graph, show_figure
from app.widgets import think_player
from modules.search.playback import search_frames
from modules.graph.map_graph import straight_km
from modules.search.informed import astar, check_admissible, greedy_best_first, hill_climbing
from modules.search.uninformed import bfs, dfs, ids, ucs
from modules.viz.plots import draw_graph

boot(
    "Informed Search",
    "Greedy and A* use the straight-line distance as a hint. "
    "A* adds the kilometres already travelled, so it still finds the shortest road. "
    "Hill climbing only looks at the neighbours of the current area and can get stuck.",
)

if "i_start" not in st.session_state:
    st.session_state.i_start = "Mohammadpur"
    st.session_state.i_goal = "Bashundhara"

if st.button("Load demo example"):
    st.session_state.i_start = "Mohammadpur"
    st.session_state.i_goal = "Bashundhara"
    st.rerun()

names = area_names()
c1, c2 = st.columns(2)
start = c1.selectbox("From", names, key="i_start")
goal = c2.selectbox("To", names, key="i_goal")
g = graph()
h_value = straight_km(g, start, goal)
st.write(
    f"Straight-line hint h(start) = **{h_value:.2f} km**. Admissible on this map: **{check_admissible(g)}**."
)

runners = {
    "Greedy": greedy_best_first,
    "A*": astar,
    "Hill climbing": hill_climbing,
    "BFS": bfs,
    "DFS": dfs,
    "UCS": ucs,
    "IDS": ids,
}
rows = []
results = {}
for name, function in runners.items():
    result = function(g, start, goal)
    results[name] = result
    rows.append(
        {
            "algorithm": name,
            "km": None if not result.found else result.cost_km,
            "expanded": result.expanded,
            "optimal": (
                result.found and abs(result.cost_km - results.get("UCS", result).cost_km) < 0.05
                if "UCS" in results or name == "UCS"
                else None
            ),
        }
    )
# Recompute the optimal flag now that UCS is known.
optimal = results["UCS"].cost_km
for row, name in zip(rows, runners):
    result = results[name]
    row["optimal"] = bool(result.found and abs(result.cost_km - optimal) < 0.05)

st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


def _km(result) -> str:
    if not result.found:
        return "no path"
    return f"{result.cost_km:.1f} km ({result.expanded} expansions)"


greedy = results["Greedy"]
star = results["A*"]
hill = results["Hill climbing"]
caption = f"This pair: greedy {_km(greedy)}, A* {_km(star)}, hill climbing {_km(hill)}."
if start == "Mohammadpur" and goal == "Bashundhara":
    caption += (
        " On these driving distances greedy happens to match A*. "
        "Pick Karwan Bazar → Mirpur 10 to see greedy take a much longer road (20.2 km vs 8.4 km)."
    )
st.caption(caption)
st.subheader("Watch A* think")
st.caption(
    "Each step is one expansion. Frontier is who is still waiting. "
    "Explored is who is finished. f = g + h is why A* picked this node."
)
think_player(search_frames(results["A*"]), "informed_astar", "search")

choice = st.selectbox("Show this route on the map", list(runners))
chosen = results[choice]
if chosen.found:
    st.write(" → ".join(chosen.path))
show_figure(draw_graph(g, chosen.path if chosen.found else None, choice))
if choice == "A*" and chosen.trace:
    with st.expander("A* expansion trace (g, h, f)"):
        st.dataframe(
            pd.DataFrame(chosen.trace)[["node", "g", "h", "f"]], hide_index=True, width="stretch"
        )
