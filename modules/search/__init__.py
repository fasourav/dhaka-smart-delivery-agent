# ------------------------------------------------------------
# Owner: Taha (Part 1 - Map, Search, Routing & Launching)
# File: modules/search/__init__.py - Search algorithms package
# ------------------------------------------------------------

"""Search algorithms (M02 and M03)."""

from modules.search.informed import astar, check_admissible, greedy_best_first, hill_climbing
from modules.search.uninformed import SEARCHERS, bfs, dfs, dls, ids, ucs

__all__ = [
    "SEARCHERS",
    "astar",
    "bfs",
    "check_admissible",
    "dfs",
    "dls",
    "greedy_best_first",
    "hill_climbing",
    "ids",
    "ucs",
]
