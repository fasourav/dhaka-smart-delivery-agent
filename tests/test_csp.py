# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_csp.py - CSP test cases
# ------------------------------------------------------------

"""M05. Backtrack counts from the worked example."""

import random

from modules.csp.rider_scheduler import (
    build_domains,
    demo_orders,
    demo_riders,
    is_valid_schedule,
    solve_schedule,
)

SLOTS = ["10:00–12:00", "12:00–14:00", "14:00–16:00", "16:00–18:00"]


def _solve(orders, mrv, fc):
    return solve_schedule(orders, demo_riders(), SLOTS, use_mrv=mrv, use_forward_checking=fc)


def test_default_instance_backtracks():
    orders = demo_orders()
    plain = _solve(orders, False, False)
    mrv = _solve(orders, True, False)
    fc = _solve(orders, False, True)
    both = _solve(orders, True, True)
    assert plain.backtracks == 522
    assert mrv.backtracks == 0
    assert fc.backtracks == 77
    assert both.backtracks == 0
    assert all(result.assignment is not None for result in (plain, mrv, fc, both))
    assert is_valid_schedule(both.assignment, orders, demo_riders()) == []
    # The rider-and-slot schedule from the worked example.
    expected = {
        "O3": ("Rahim", 0),
        "O8": ("Sumi", 0),
        "O5": ("Rahim", 1),
        "O7": ("Sumi", 1),
        "O2": ("Karim", 0),
        "O9": ("Rahim", 2),
        "O10": ("Rahim", 3),
        "O1": ("Sumi", 2),
        "O4": ("Karim", 1),
        "O6": ("Karim", 2),
    }
    assert both.assignment == expected


def test_impossible_instance():
    orders = demo_orders(impossible=True)
    counts = {
        (False, False): 3678,
        (True, False): 34,
        (False, True): 1152,
        (True, True): 4,
    }
    for (mrv, fc), backtracks in counts.items():
        result = _solve(orders, mrv, fc)
        assert result.assignment is None
        assert result.backtracks == backtracks


def test_domain_of_a_tight_order():
    domains = build_domains(demo_orders(), demo_riders(), SLOTS)
    # O3 is North, slot 0 only. Karim does not cover North.
    assert domains["O3"] == [("Rahim", 0), ("Sumi", 0)]


def test_four_settings_agree_on_solvable():
    for orders in (demo_orders(), demo_orders(True)):
        flags = [
            result.assignment is not None
            for result in (
                _solve(orders, True, True),
                _solve(orders, True, False),
                _solve(orders, False, True),
                _solve(orders, False, False),
            )
        ]
        assert len(set(flags)) == 1


def test_random_solutions_pass_the_validator():
    rng = random.Random(1)
    zones = ["North", "Central", "South"]
    for index in range(50):
        orders = []
        for n in range(rng.randint(1, 8)):
            start = rng.randint(0, 3)
            end = rng.randint(start, 3)
            from agent.models import Order

            orders.append(
                Order(
                    f"R{index}_{n}",
                    zones[n % 3],
                    "parcel",
                    window=(start, end),
                    zone=rng.choice(zones),
                )
            )
        result = solve_schedule(orders, demo_riders(), SLOTS)
        if result.assignment is not None:
            assert is_valid_schedule(result.assignment, orders, demo_riders()) == []


def test_empty_orders_and_empty_domain():
    empty = solve_schedule([], demo_riders(), SLOTS)
    assert empty.assignment == {}
    from agent.models import Order

    stuck = [Order("Z", "North", "parcel", window=(0, 0), zone="North", vehicle="car")]
    # No car rider covers North in the demo rider list (Karim is Central/South).
    result = solve_schedule(stuck, demo_riders(), SLOTS)
    assert result.assignment is None
    assert "Z" in result.message
