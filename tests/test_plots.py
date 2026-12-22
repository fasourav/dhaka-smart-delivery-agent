# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_plots.py - Plot helper test cases
# ------------------------------------------------------------

"""M13. Plot helpers return a figure and do not raise."""

import numpy as np

from modules.fuzzy.delay_fis import DelayFIS
from modules.graph.map_graph import load_graph
from modules.viz.plots import draw_graph, plot_confusion, plot_convergence, plot_memberships


def test_plot_functions_return_figures():
    graph = load_graph()
    assert draw_graph(graph, ["Karwan Bazar", "Dhanmondi", "Old Dhaka"]).get_axes()
    assert plot_convergence([70.2, 69.0, 67.9, 67.9]).get_axes()
    fis = DelayFIS()
    assert plot_memberships(fis, {"traffic": 40, "hour": 8, "delay": 36.7}).get_axes()
    matrix = np.array([[19, 4], [9, 28]])
    assert plot_confusion(matrix, ["late", "on time"], "tree").get_axes()
