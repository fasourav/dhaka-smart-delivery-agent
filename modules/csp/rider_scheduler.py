# ------------------------------------------------------------
# Owner: Joty (Part 2 - Scheduling, Logic, Priority Rules & Live Editing)
# File: modules/csp/rider_scheduler.py - Rider and time-slot assignment with backtracking
# Uses Fardin's Order and Rider types
# ------------------------------------------------------------

"""M05. Rider scheduling as a constraint satisfaction problem.

Variables: one per order.
Values: a pair (rider, time slot).
Constraints, applied in this order:
  C1. The slot is inside the order's window.
  C2. The rider's zones include the order's zone.
  C3. A car-only order (vehicle == 'car') is given to a car rider.
  C4. A rider cannot take more orders in one slot than their capacity.

C1-C3 are unary: they just shrink the domain before search (node consistency).
C4 is checked during search.

Search is backtracking. Two optional speed-ups from the textbook
(Russell and Norvig; Haralick and Elliott, 1980):
  MRV: pick the order that has the fewest values left (tie: earlier in the list).
  Forward checking: when a (rider, slot) is full, delete that value from every
  order that is not assigned yet. If a domain becomes empty, undo immediately.

The value order is rider-list order, then the earliest slot. That order, plus
the counting rule below, reproduces the published backtrack counts.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

from agent.models import CSPResult, Order, Rider


@dataclass
class _Stats:
    assignments: int = 0
    backtracks: int = 0
    fc_prunes: int = 0


def parse_slot_hours(label: str) -> tuple[int, int] | None:
    """'10:00–12:00' -> (10, 12). None when the label is not a clock range."""
    text = str(label).replace("–", "-").replace("—", "-")
    parts = text.split("-")
    if len(parts) != 2:
        return None
    try:
        start = int(parts[0].strip().split(":")[0])
        end = int(parts[1].strip().split(":")[0])
    except ValueError:
        return None
    return start, end


def slot_inside_shift(label: str, rider: Rider) -> bool:
    """True when the slot sits inside the rider's shift, or the label has no hours."""
    bounds = parse_slot_hours(label)
    if bounds is None:
        return True
    start, end = bounds
    return start >= rider.shift_start and end <= rider.shift_end


def demo_riders() -> list[Rider]:
    """The three riders on the CSP tab of the UI prototype (not the dashboard four)."""
    return [
        Rider("Rahim", "bike", 1, ["North", "Central"]),
        Rider("Karim", "car", 2, ["Central", "South"]),
        Rider("Sumi", "bike", 1, ["North", "South"]),
    ]


def demo_orders(impossible: bool = False) -> list[Order]:
    """O1-O10 from the worked example. The impossible example adds O11 and O12."""
    rows = [
        ("O1", 0, 3, "North"),
        ("O2", 0, 1, "Central"),
        ("O3", 0, 0, "North"),
        ("O4", 1, 2, "South"),
        ("O5", 0, 1, "North"),
        ("O6", 2, 3, "South"),
        ("O7", 1, 1, "North"),
        ("O8", 0, 0, "North"),
        ("O9", 2, 2, "North"),
        ("O10", 3, 3, "North"),
    ]
    orders = [
        Order(order_id=name, area=zone, type="parcel", window=(start, end), zone=zone)
        for name, start, end, zone in rows
    ]
    if impossible:
        orders.append(Order("O11", "North", "parcel", window=(0, 0), zone="North"))
        orders.append(Order("O12", "North", "parcel", window=(0, 0), zone="North"))
    return orders


def build_domains(
    orders: list[Order], riders: list[Rider], slots: list[str]
) -> dict[str, list[tuple[str, int]]]:
    """Legal (rider, slot index) pairs after the unary constraints C1-C3."""
    domains: dict[str, list[tuple[str, int]]] = {}
    for order in orders:
        values: list[tuple[str, int]] = []
        start, end = order.window
        for rider in riders:
            if order.vehicle == "car" and rider.vehicle != "car":
                continue
            if order.zone and rider.zones and order.zone not in rider.zones:
                continue
            for slot in range(start, end + 1):
                label = slots[slot] if 0 <= slot < len(slots) else ""
                if label and not slot_inside_shift(label, rider):
                    continue
                values.append((rider.rider_id, slot))
        domains[order.order_id] = values
    return domains


def solve_schedule(
    orders: list[Order],
    riders: list[Rider],
    slots: list[str],
    use_mrv: bool = True,
    use_forward_checking: bool = True,
) -> CSPResult:
    """Assign every order a (rider, slot), or return assignment=None."""
    started = time.perf_counter()
    if not orders:
        return CSPResult({}, 0, 0, 0, _ms(started), "No orders. Empty schedule is valid.")
    if not riders:
        return CSPResult(None, 0, 0, 0, _ms(started), "No riders, so no schedule is possible.")

    domains = build_domains(orders, riders, slots)
    empty = [order.order_id for order in orders if not domains[order.order_id]]
    if empty:
        names = ", ".join(empty)
        return CSPResult(
            None,
            0,
            0,
            0,
            _ms(started),
            "No values in the domain for: "
            + names
            + ". "
            + " ".join(
                _why_empty(order, riders, slots) for order in orders if not domains[order.order_id]
            ),
        )

    limited = [rider for rider in riders if rider.max_items is not None]
    if limited and len(limited) == len(riders):
        room = sum(rider.max_items or 0 for rider in riders)
        if room < len(orders):
            return CSPResult(
                None,
                0,
                0,
                0,
                _ms(started),
                f"Impossible: riders can carry {room} items in a shift, but there are {len(orders)} orders.",
            )

    capacity = {rider.rider_id: rider.capacity for rider in riders}
    max_items = {rider.rider_id: rider.max_items for rider in riders}
    order_ids = [order.order_id for order in orders]
    assignment: dict[str, tuple[str, int]] = {}
    stats = _Stats()

    def used(value: tuple[str, int]) -> int:
        return sum(1 for current in assignment.values() if current == value)

    def rider_total(rider_id: str) -> int:
        return sum(1 for current in assignment.values() if current[0] == rider_id)

    def search(dom: dict[str, list[tuple[str, int]]]) -> bool:
        unassigned = [name for name in order_ids if name not in assignment]
        if not unassigned:
            return True
        chosen = unassigned[0]
        if use_mrv:
            for name in unassigned:
                if len(dom[name]) < len(dom[chosen]):
                    chosen = name
        for value in dom[chosen]:
            if used(value) >= capacity[value[0]]:
                continue
            cap_total = max_items[value[0]]
            if cap_total is not None and rider_total(value[0]) >= cap_total:
                continue
            assignment[chosen] = value
            stats.assignments += 1
            next_dom = dom
            ok = True
            if use_forward_checking:
                next_dom = {name: list(values) for name, values in dom.items()}
                if used(value) >= capacity[value[0]]:
                    for name in order_ids:
                        if name in assignment:
                            continue
                        if value in next_dom[name]:
                            next_dom[name] = [item for item in next_dom[name] if item != value]
                            stats.fc_prunes += 1
                            if not next_dom[name]:
                                ok = False
                                break
                cap_total = max_items[value[0]]
                if ok and cap_total is not None and rider_total(value[0]) >= cap_total:
                    for name in order_ids:
                        if name in assignment or not ok:
                            continue
                        before = next_dom[name]
                        next_dom[name] = [item for item in before if item[0] != value[0]]
                        stats.fc_prunes += len(before) - len(next_dom[name])
                        if not next_dom[name]:
                            ok = False
            if ok and search(next_dom):
                return True
            del assignment[chosen]
            stats.backtracks += 1
        return False

    solved = search(domains)
    if solved:
        return CSPResult(
            dict(assignment),
            stats.assignments,
            stats.backtracks,
            stats.fc_prunes,
            _ms(started),
            "Solved.",
        )
    return CSPResult(
        None,
        stats.assignments,
        stats.backtracks,
        stats.fc_prunes,
        _ms(started),
        "No assignment satisfies every constraint. "
        + _limit_sentence(riders)
        + " Check the delivery window, zone, vehicle, shift hours, per-slot capacity, and max items.",
    )


def is_valid_schedule(
    assignment: dict | None,
    orders: list[Order],
    riders: list[Rider],
    slots: list[str] | None = None,
) -> list[str]:
    """Return a list of violations. An empty list means the schedule is legal."""
    if assignment is None:
        return ["No assignment to check."]
    by_id = {rider.rider_id: rider for rider in riders}
    orders_by_id = {order.order_id: order for order in orders}
    errors: list[str] = []
    load: dict[tuple[str, int], int] = {}
    totals: dict[str, int] = {}
    for order in orders:
        value = assignment.get(order.order_id)
        if value is None:
            errors.append(f"{order.order_id} unassigned")
            continue
        rider_id, slot = value
        rider = by_id.get(rider_id)
        if rider is None:
            errors.append(f"{order.order_id} assigned to unknown rider {rider_id}")
            continue
        start, end = order.window
        if slot < start or slot > end:
            errors.append(f"{order.order_id} is outside its time window")
        if order.vehicle == "car" and rider.vehicle != "car":
            errors.append(f"{order.order_id} needs a car")
        if order.zone and rider.zones and order.zone not in rider.zones:
            errors.append(f"{order.order_id} is outside {rider_id}'s zones")
        key = (rider_id, slot)
        load[key] = load.get(key, 0) + 1
        if load[key] > rider.capacity:
            errors.append(f"{rider_id} slot {slot} is over capacity")
        totals[rider_id] = totals.get(rider_id, 0) + 1
        if rider.max_items is not None and totals[rider_id] > rider.max_items:
            errors.append(
                f"{rider_id} is over the shift maximum of {rider.max_items} items "
                f"({order.order_id} does not fit)"
            )
        if (
            slots is not None
            and 0 <= slot < len(slots)
            and not slot_inside_shift(slots[slot], rider)
        ):
            errors.append(
                f"{order.order_id} is in {slots[slot]}, outside {rider_id}'s shift "
                f"{rider.shift_start}:00–{rider.shift_end}:00"
            )
    # Catch assignments for ids that are not in the order list.
    for order_id in assignment:
        if order_id not in orders_by_id:
            errors.append(f"Unknown order {order_id} in the assignment")
    return errors


def legal_assignment(
    orders: list[Order],
    riders: list[Rider],
    assignment: dict[str, tuple[str, int]] | None,
    slots: list[str] | None = None,
) -> tuple[dict[str, tuple[str, int]], list[str]]:
    """Keep only pairs that still obey shift, per-slot capacity, and max items.

    A schedule the CSP already accepted comes back unchanged, with no notes.
    """
    if not assignment:
        return {}, ["No assignment, so nothing was given to a rider."]
    by_id = {rider.rider_id: rider for rider in riders}
    kept: dict[str, tuple[str, int]] = {}
    notes: list[str] = []
    slot_load: dict[tuple[str, int], int] = {}
    totals: dict[str, int] = {}
    for order in orders:
        value = assignment.get(order.order_id)
        if value is None:
            notes.append(f"{order.order_id} was not assigned.")
            continue
        rider_id, slot = value
        rider = by_id.get(rider_id)
        if rider is None:
            notes.append(f"{order.order_id} left out: unknown rider {rider_id}.")
            continue
        problem = _pair_problem(order, rider, slot, slots, slot_load, totals)
        if problem:
            notes.append(f"{order.order_id} left out: {problem}")
            continue
        kept[order.order_id] = value
        slot_load[(rider_id, slot)] = slot_load.get((rider_id, slot), 0) + 1
        totals[rider_id] = totals.get(rider_id, 0) + 1
    return kept, notes


def _pair_problem(
    order: Order,
    rider: Rider,
    slot: int,
    slots: list[str] | None,
    slot_load: dict[tuple[str, int], int],
    totals: dict[str, int],
) -> str | None:
    start, end = order.window
    if slot < start or slot > end:
        return "the slot is outside the delivery window."
    if order.vehicle == "car" and rider.vehicle != "car":
        return f"{rider.rider_id} has a bike and this order needs a car."
    if order.zone and rider.zones and order.zone not in rider.zones:
        return f"{rider.rider_id} does not cover the {order.zone} zone."
    if slots is not None and 0 <= slot < len(slots) and not slot_inside_shift(slots[slot], rider):
        return (
            f"{slots[slot]} is outside {rider.rider_id}'s shift "
            f"{rider.shift_start}:00–{rider.shift_end}:00."
        )
    if slot_load.get((rider.rider_id, slot), 0) >= rider.capacity:
        return f"{rider.rider_id} is already at capacity {rider.capacity} in that slot."
    if rider.max_items is not None and totals.get(rider.rider_id, 0) >= rider.max_items:
        return f"{rider.rider_id} is already at the shift maximum of {rider.max_items} items."
    return None


def _why_empty(order: Order, riders: list[Rider], slots: list[str]) -> str:
    """One sentence for an order whose domain is empty."""
    start, end = order.window
    window_labels = [slots[slot] for slot in range(start, end + 1) if 0 <= slot < len(slots)]
    saw_rider = False
    shift_block = False
    for rider in riders:
        if order.vehicle == "car" and rider.vehicle != "car":
            continue
        if order.zone and rider.zones and order.zone not in rider.zones:
            continue
        saw_rider = True
        open_slot = False
        for slot in range(start, end + 1):
            label = slots[slot] if 0 <= slot < len(slots) else ""
            if not label or slot_inside_shift(label, rider):
                open_slot = True
                break
        if open_slot:
            shift_block = False
            break
        shift_block = True
    if saw_rider and shift_block:
        return (
            f"{order.order_id}: every rider who covers this zone is off shift during "
            f"{', '.join(window_labels) or 'the window'}."
        )
    return f"{order.order_id}: the window, the zone, or the vehicle leaves no rider."


def _limit_sentence(riders: list[Rider]) -> str:
    parts = [
        f"{rider.rider_id} max {rider.max_items if rider.max_items is not None else 'any'} items, "
        f"shift {rider.shift_start}:00–{rider.shift_end}:00, {rider.capacity}/slot"
        for rider in riders
    ]
    return "Limits: " + "; ".join(parts) + "."


def _ms(started: float) -> float:
    return (time.perf_counter() - started) * 1000.0
