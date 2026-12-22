# ------------------------------------------------------------
# Owner: Taha (Part 1 - Map, Search, Routing & Launching)
# File: modules/viz/plots.py - Charts for the Streamlit pages
# ------------------------------------------------------------

"""Charts for the Streamlit pages.

These functions only draw. They do not search, schedule or train anything.
North is up: the file stores y as kilometres south of Uttara, so the plot
uses -y.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

from agent.models import Graph
from modules.fuzzy.delay_fis import DelayFIS, trap, tri
from modules.graph.map_graph import to_networkx


def draw_graph(
    g: Graph,
    path: list[str] | None = None,
    title: str = "",
    blocked: list[tuple[str, str]] | None = None,
) -> plt.Figure:
    """Draw the 20 areas. `path` edges are drawn in indigo. Blocked roads are dashed red."""
    built = to_networkx(g)
    pos = {name: (xy[0], -xy[1]) for name, xy in g.pos.items()}
    fig, ax = plt.subplots(figsize=(8, 9))
    nx.draw_networkx_edges(built, pos, ax=ax, edge_color="#cbd5e1", width=1.6)
    if path and len(path) >= 2:
        highlight = list(zip(path, path[1:]))
        nx.draw_networkx_edges(
            built, pos, edgelist=highlight, ax=ax, edge_color="#4f46e5", width=3.2
        )
    if blocked:
        closed = []
        for start, end in blocked:
            if start in pos and end in pos:
                closed.append((start, end))
        if closed:
            nx.draw_networkx_edges(
                built,
                pos,
                edgelist=closed,
                ax=ax,
                edge_color="#dc2626",
                width=2.4,
                style="dashed",
            )
    colors = []
    for name in built.nodes:
        if path and name in path:
            colors.append("#4f46e5")
        elif g.zone[name] == "North":
            colors.append("#38bdf8")
        elif g.zone[name] == "Central":
            colors.append("#fbbf24")
        else:
            colors.append("#fb7185")
    nx.draw_networkx_nodes(
        built, pos, ax=ax, node_color=colors, node_size=280, edgecolors="#0f172a"
    )
    nx.draw_networkx_labels(built, pos, ax=ax, font_size=7, font_color="#0f172a")
    ax.set_title(title or "Dhaka areas (planning distances)")
    ax.set_axis_off()
    fig.tight_layout()
    return fig


def plot_convergence(history: list[float]) -> plt.Figure:
    """Best tour length after each GA generation."""
    fig, ax = plt.subplots(figsize=(7, 3.5))
    ax.plot(range(len(history)), history, color="#4f46e5", linewidth=2)
    ax.set_xlabel("generation")
    ax.set_ylabel("best tour (km)")
    ax.set_title("Genetic algorithm: best tour so far")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return fig


def plot_memberships(fis: DelayFIS, inputs: dict | None = None) -> plt.Figure:
    """Traffic, time-of-day and delay membership curves. inputs may set the markers."""
    inputs = inputs or {}
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4))
    traffic_x = np.linspace(0, 100, 201)
    for name, color in (("low", "#10b981"), ("medium", "#f59e0b"), ("high", "#dc2626")):
        spec = fis.config["traffic"][name]
        curve = [
            (
                tri(float(x), *spec["params"])
                if spec["shape"] == "tri"
                else trap(float(x), *spec["params"])
            )
            for x in traffic_x
        ]
        axes[0].plot(traffic_x, curve, color=color, label=name)
    axes[0].set_title("Traffic")
    axes[0].set_xlabel("%")
    hour_x = np.linspace(0, 24, 241)
    for name, color in (("night", "#6366f1"), ("normal", "#10b981"), ("rush", "#dc2626")):
        curve = [fis._hour_membership(float(x))[name] for x in hour_x]
        axes[1].plot(hour_x, curve, color=color, label=name)
    axes[1].set_title("Time of day")
    axes[1].set_xlabel("hour")
    delay_x = np.linspace(0, 60, 241)
    for name, color in (("short", "#10b981"), ("medium", "#f59e0b"), ("long", "#dc2626")):
        spec = fis.config["delay"][name]
        curve = [
            (
                tri(float(x), *spec["params"])
                if spec["shape"] == "tri"
                else trap(float(x), *spec["params"])
            )
            for x in delay_x
        ]
        axes[2].plot(delay_x, curve, color=color, label=name)
    axes[2].set_title("Delay")
    axes[2].set_xlabel("minutes")
    if "traffic" in inputs:
        axes[0].axvline(inputs["traffic"], color="#0f172a", linestyle="--", linewidth=1)
    if "hour" in inputs:
        axes[1].axvline(inputs["hour"], color="#0f172a", linestyle="--", linewidth=1)
    if "delay" in inputs:
        axes[2].axvline(inputs["delay"], color="#dc2626", linestyle="--", linewidth=1.4)
    for ax in axes:
        ax.set_ylim(-0.05, 1.05)
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.25)
    fig.tight_layout()
    return fig


def plot_confusion(cm: np.ndarray, labels: list[str], title: str) -> plt.Figure:
    """A 2x2 confusion matrix. cm rows are actual, columns are predicted."""
    fig, ax = plt.subplots(figsize=(3.6, 3.2))
    image = ax.imshow(cm, cmap="Blues")
    ax.set_xticks([0, 1], labels)
    ax.set_yticks([0, 1], labels)
    ax.set_xlabel("predicted")
    ax.set_ylabel("actual")
    ax.set_title(title)
    for row in range(cm.shape[0]):
        for col in range(cm.shape[1]):
            ax.text(col, row, str(int(cm[row, col])), ha="center", va="center", color="#0f172a")
    fig.colorbar(image, ax=ax, fraction=0.046)
    fig.tight_layout()
    return fig


def plot_bars(rows: list[dict], field: str, title: str, ylabel: str) -> plt.Figure:
    """One bar per algorithm. Missing numbers are drawn as zero."""
    fig, ax = plt.subplots(figsize=(8, 3.6))
    names = [row["algorithm"] for row in rows]
    values = [0 if row.get(field) is None else row[field] for row in rows]
    ax.bar(names, values, color="#4f46e5")
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    fig.tight_layout()
    return fig
