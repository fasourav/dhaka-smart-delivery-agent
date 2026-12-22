# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/conftest.py - Shared pytest fixtures
# Loads Fardin's data_io and Taha's map graph
# ------------------------------------------------------------

"""Shared fixtures. The Agg backend lets plot tests run without a window."""

import matplotlib

matplotlib.use("Agg")

import pytest

from agent.data_io import load_config, load_orders, load_riders, load_slots
from modules.graph.map_graph import load_graph


@pytest.fixture(scope="session")
def graph():
    return load_graph()


@pytest.fixture(scope="session")
def config():
    return load_config()


@pytest.fixture
def dashboard_orders():
    return load_orders()


@pytest.fixture
def dashboard_riders():
    return load_riders()


@pytest.fixture
def slots():
    return load_slots()
