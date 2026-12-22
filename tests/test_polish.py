# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_polish.py - Dashboard, playback, shifts, exports, day database
# ------------------------------------------------------------

"""Dashboard cards, playback, shifts, exports, and the day database."""

from agent.models import Order, Rider
from modules.csp.rider_scheduler import (
    build_domains,
    legal_assignment,
    parse_slot_hours,
    solve_schedule,
    slot_inside_shift,
)
from modules.export.sheets import plan_csv, rider_sheet_pdf
from modules.graph.map_graph import load_graph
from modules.learning.store import list_days, reset_history, save_day
from modules.plan.summary import dashboard_numbers, on_time_percent, what_if
from modules.search.compare import compare_all_pairs, compare_pair, summarise
from modules.search.informed import astar
from modules.search.playback import format_search_frame, search_frames, tour_frames
from modules.viz.plots import plot_bars
from modules.viz.real_map import area_briefs

SLOTS = ["10:00–12:00", "12:00–14:00", "14:00–16:00", "16:00–18:00"]


def test_slot_hours_and_shift():
    assert parse_slot_hours("10:00–12:00") == (10, 12)
    early = Rider("A", "bike", 1, ["North"], shift_start=8, shift_end=12)
    late = Rider("B", "bike", 1, ["North"], shift_start=14, shift_end=18)
    assert slot_inside_shift("10:00–12:00", early)
    assert not slot_inside_shift("16:00–18:00", early)
    assert slot_inside_shift("16:00–18:00", late)


def test_shift_makes_the_domain_empty_and_says_why():
    orders = [Order("o1", "North", "parcel", window=(3, 3), zone="North")]
    riders = [Rider("Rahim", "bike", 1, ["North"], shift_start=8, shift_end=12)]
    domains = build_domains(orders, riders, SLOTS)
    assert domains["o1"] == []
    result = solve_schedule(orders, riders, SLOTS)
    assert result.assignment is None
    assert "off shift" in result.message


def test_max_items_reports_why_it_is_impossible():
    orders = [
        Order("o1", "North", "parcel", window=(0, 0), zone="North"),
        Order("o2", "North", "parcel", window=(1, 1), zone="North"),
    ]
    riders = [Rider("Rahim", "bike", 1, ["North"], max_items=1)]
    result = solve_schedule(orders, riders, SLOTS)
    assert result.assignment is None
    assert "max" in result.message.lower() or "carry" in result.message.lower()
    assert "2 orders" in result.message


def test_max_items_during_search_names_the_limit():
    # Two north orders, one north rider with room in two slots but a shift cap of 1.
    # A south rider cannot take them. The sum of caps is 3, so search has to notice.
    orders = [
        Order("o1", "North", "parcel", window=(0, 0), zone="North"),
        Order("o2", "North", "parcel", window=(1, 1), zone="North"),
    ]
    riders = [
        Rider("Rahim", "bike", 1, ["North"], max_items=1),
        Rider("Karim", "car", 1, ["South"], max_items=2),
    ]
    result = solve_schedule(orders, riders, SLOTS)
    assert result.assignment is None
    assert "max" in result.message.lower()


def test_legal_assignment_drops_the_order_past_the_cap():
    orders = [
        Order("o1", "North", "parcel", window=(0, 0), zone="North"),
        Order("o2", "North", "parcel", window=(1, 1), zone="North"),
    ]
    riders = [Rider("Rahim", "bike", 1, ["North"], max_items=1)]
    kept, notes = legal_assignment(orders, riders, {"o1": ("Rahim", 0), "o2": ("Rahim", 1)}, SLOTS)
    assert kept == {"o1": ("Rahim", 0)}
    assert any("o2" in note for note in notes)


def test_search_frames_show_f_equals_g_plus_h():
    graph = load_graph()
    result = astar(graph, "Mohammadpur", "Bashundhara")
    frames = search_frames(result)
    assert frames
    assert frames[0]["node"] == "Mohammadpur"
    assert "f = g + h" in frames[0]["equation"]
    assert frames == search_frames(result)
    text = format_search_frame(frames[0])
    assert "Frontier" in text and "Explored" in text
    assert result.cost_km == 18.5


def test_tour_frames_grow_one_stop_at_a_time():
    frames = tour_frames(["Karwan Bazar", "Dhanmondi", "Karwan Bazar"])
    assert [frame["built"] for frame in frames] == [
        ["Karwan Bazar"],
        ["Karwan Bazar", "Dhanmondi"],
        ["Karwan Bazar", "Dhanmondi", "Karwan Bazar"],
    ]


def test_compare_pair_matches_the_worked_example():
    graph = load_graph()
    rows = compare_pair(graph, "Mohammadpur", "Bashundhara")
    by_name = {row["algorithm"]: row for row in rows}
    assert by_name["A*"]["km"] == 18.5
    assert by_name["A*"]["expanded"] == 10
    assert by_name["A*"]["optimal"] is True
    assert by_name["BFS"]["km"] == 26.1
    assert by_name["BFS"]["optimal"] is False
    assert by_name["UCS"]["optimal"] is True
    figure = plot_bars(rows, "expanded", "nodes", "nodes")
    assert figure.axes


def test_compare_all_pairs_covers_the_map():
    graph = load_graph()
    rows = compare_all_pairs(graph)
    areas = len(graph.adj)
    assert len(rows) == areas * (areas - 1) * 7
    summary = summarise(rows)
    assert {row["algorithm"] for row in summary} == {
        "BFS",
        "DFS",
        "UCS",
        "IDS",
        "Greedy",
        "A*",
        "Hill climbing",
    }
    astar_row = next(row for row in summary if row["algorithm"] == "A*")
    ucs_row = next(row for row in summary if row["algorithm"] == "UCS")
    assert astar_row["optimal_rate"] == 1.0
    assert ucs_row["optimal_rate"] == 1.0


def test_what_if_delta_is_zero_against_itself(config, dashboard_orders, dashboard_riders, slots):
    from agent.controller import DeliveryAgent
    from agent.models import Conditions

    agent = DeliveryAgent(load_graph(), config)
    plan = agent.run(dashboard_orders, dashboard_riders, slots, Conditions(55, 11, True))
    numbers = dashboard_numbers(plan)
    assert numbers["total_km"] == 96.7
    assert numbers["urgent"] >= 1
    assert numbers["riders_busy"] == 3
    diff = what_if(plan, plan)
    assert diff["km_delta"] == 0
    assert diff["route_same"] is True
    assert 0 <= on_time_percent(plan) <= 100


def test_csv_and_pdf_exports(config, dashboard_orders, dashboard_riders, slots):
    from agent.controller import DeliveryAgent
    from agent.models import Conditions

    plan = DeliveryAgent(load_graph(), config).run(
        dashboard_orders, dashboard_riders, slots, Conditions(55, 11, True)
    )
    text = plan_csv(plan, slots)
    assert "order_id" in text.splitlines()[0]
    assert "o1" in text
    pdf = rider_sheet_pdf(plan, slots)
    assert pdf.startswith(b"%PDF")
    assert b"Rahim" in pdf
    assert b"Delivery sheet" in pdf
    briefs = area_briefs(plan, slots)
    assert "Gulshan 1" in briefs
    assert briefs["Gulshan 1"]["priority"] == "URGENT"
    assert "o1" in briefs["Gulshan 1"]["html"]
    assert briefs["Gulshan 1"]["colour"] == "#dc2626"


def test_history_database_round_trip(tmp_path):
    import pandas as pd

    path = str(tmp_path / "agent_history.db")
    frame = pd.DataFrame(
        [
            {"order_id": "o1", "area": "Banani", "late": 1, "p_late": 0.4},
            {"order_id": "o2", "area": "Uttara", "late": 0, "p_late": 0.1},
        ]
    )
    day_id = save_day(frame, {"tree": 0.8, "nb": 0.85, "rows": 1202}, label="day 1", path=path)
    assert day_id == 1
    rows = list_days(path)
    assert rows[0]["n_late"] == 1
    assert rows[0]["n_orders"] == 2
    assert rows[0]["tree_accuracy"] == 0.8
    reset_history(path)
    assert list_days(path) == []
