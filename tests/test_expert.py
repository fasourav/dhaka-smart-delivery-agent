# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_expert.py - Expert system test cases
# ------------------------------------------------------------

"""M07. Forward chaining. Salience unless the test says otherwise."""

from modules.expert.priority_rules import forward_chain, load_rules


def fired(facts, strategy="salience"):
    memory, trace = forward_chain(facts, load_rules(), strategy)
    return memory["priority"], [step["chosen"] for step in trace]


def test_rule_cases():
    assert fired({"type": "medicine", "distance": 3}) == ("URGENT", ["R1"])
    assert fired({"type": "food", "distance": 12}) == ("HIGH", ["R2", "R3", "R4"])
    assert fired({"type": "food", "distance": 12}, "specificity") == ("NORMAL", ["R2", "R7", "R3"])
    assert fired({"type": "food", "distance": 12}, "recency") == ("NORMAL", ["R2", "R7", "R3"])
    assert fired({"type": "food", "distance": 4}) == ("NORMAL", ["R2", "R7"])
    assert fired({"type": "food", "distance": 4, "express": True, "vip": True}) == (
        "HIGH",
        ["R5", "R2"],
    )
    assert fired({"type": "parcel", "distance": 6}) == ("LOW", ["R9"])
    assert fired({"type": "parcel", "distance": 6, "express": True}) == ("HIGH", ["R6"])
    assert fired({"type": "document", "distance": 9}) == ("NORMAL", ["R3", "R8"])
    assert fired({"type": "electronics", "distance": 10, "fragile": True}) == (
        "NORMAL",
        ["R3", "R10", "R11"],
    )


def test_always_stops_within_11_cycles():
    samples = [
        {"type": "food", "distance": 12, "express": True, "vip": True, "fragile": True},
        {"type": "medicine", "distance": 20, "fragile": True},
        {"type": "parcel", "distance": 1},
        {},
    ]
    rules = load_rules()
    for facts in samples:
        _memory, trace = forward_chain(facts, rules, "salience")
        assert len(trace) <= 11
