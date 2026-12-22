# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_logic.py - Prolog and fallback logic test cases
# ------------------------------------------------------------

"""M06. Sample knowledge base, with Prolog and with the Python fallback."""

import shutil

import pytest

from modules.logic.fallback_rules import parse_kb, prove
from modules.logic.prolog_bridge import PrologRules

FACTS = """
order(o1). order(o2). order(o3). order(o4).
fragile(o1). far(o1).
heavy(o2).
perishable(o3). far(o3).
fragile(o4).
rider(rahim). rider(karim). hasCar(karim).
"""

RULES = """
needsCar(X) :- fragile(X), far(X).
needsCar(X) :- heavy(X).
needsCar(X) :- bulky(X).
needsColdBox(X) :- perishable(X), far(X).
useBike(X) :- order(X), not needsCar(X).
canCarry(R, X) :- rider(R), hasCar(R), needsCar(X).
canCarry(R, X) :- rider(R), order(X), not needsCar(X).
"""


def _values(solutions, var):
    return [row[var] for row in solutions]


def test_python_engine_sample_queries():
    clauses, errors = parse_kb(RULES + "\n" + FACTS)
    assert errors == []

    def ask(goal):
        return prove(clauses, goal)["solutions"]

    assert _values(ask("needsCar(X)"), "X") == ["o1", "o2"]
    assert _values(ask("useBike(X)"), "X") == ["o3", "o4"]
    assert _values(ask("needsColdBox(X)"), "X") == ["o3"]
    assert _values(ask("canCarry(rahim, X)"), "X") == ["o3", "o4"]
    assert _values(ask("canCarry(karim, X)"), "X") == ["o1", "o2", "o3", "o4"]
    assert _values(ask("canCarry(R, o1)"), "R") == ["karim"]
    assert prove(clauses, "needsCar(o3)")["yes"] is False


def test_boundary_exactly_8_km_is_not_far():
    from agent.models import Order

    rules = PrologRules(engine="python")
    order = Order("o9", "Old Dhaka", "electronics", fragile=True)
    rules.load_order_facts([order], {"Old Dhaka": 8.0})
    vehicle, _proof = rules.vehicle("o9")
    assert vehicle == "bike"
    rules.reset_facts()
    # A later query must not still see o9.
    assert rules.query("order(o9)") == []


def test_facts_do_not_leak_between_runs():
    rules = PrologRules(engine="python")
    rules.assert_facts(["order(o1)", "fragile(o1)", "far(o1)"])
    assert rules.vehicle("o1")[0] == "car"
    rules.reset_facts()
    assert rules.vehicle("o1")[0] == "bike"


@pytest.mark.skipif(shutil.which("swipl") is None, reason="SWI-Prolog is not installed")
def test_swi_prolog_matches_the_python_engine():
    prolog = PrologRules(engine="prolog")
    python = PrologRules(engine="python")
    prolog.reset_facts()
    facts = [
        "order(o1)",
        "order(o2)",
        "order(o3)",
        "order(o4)",
        "fragile(o1)",
        "far(o1)",
        "heavy(o2)",
        "perishable(o3)",
        "far(o3)",
        "fragile(o4)",
        "rider(rahim)",
        "rider(karim)",
        "hasCar(karim)",
    ]
    prolog.assert_facts(facts)
    python.assert_facts(facts)
    for goal, var in (
        ("needsCar(X)", "X"),
        ("useBike(X)", "X"),
        ("needsColdBox(X)", "X"),
        ("canCarry(rahim, X)", "X"),
        ("canCarry(karim, X)", "X"),
        ("canCarry(R, o1)", "R"),
    ):
        assert _values(prolog.query(goal), var) == _values(python.query(goal), var)
    assert prolog.vehicle("o1")[0] == "car"
    assert prolog.vehicle("o4")[0] == "bike"
    prolog.reset_facts()
    assert prolog.query("fragile(o1)") == []
