# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: agent/models.py - Shared data types used by every module
# ------------------------------------------------------------

"""Shared data types. Every module passes these objects around.

The field names are the interface contract shared by every module.
Do not rename them. A new optional field is fine if it has a default value.
"""

from dataclasses import dataclass, field
from typing import Literal, Optional

Priority = Literal["URGENT", "HIGH", "NORMAL", "LOW"]
Vehicle = Literal["bike", "car"]
Zone = Literal["North", "Central", "South"]


@dataclass
class Graph:
    """Undirected road graph. adj[area] is [(neighbour, km)], sorted by name."""

    adj: dict[str, list[tuple[str, float]]]
    pos: dict[str, tuple[float, float]]  # area -> (x_km east, y_km south)
    zone: dict[str, Zone]
    # Real latitude, longitude. The A* heuristic uses these (haversine km).
    latlon: dict[str, tuple[float, float]] = field(default_factory=dict)


@dataclass
class Order:
    order_id: str
    area: str
    type: str
    fragile: bool = False
    heavy: bool = False
    bulky: bool = False
    express: bool = False
    vip: bool = False
    window: tuple[int, int] = (0, 3)  # slot indexes, inclusive
    priority: Optional[Priority] = None
    vehicle: Optional[Vehicle] = None
    cold_box: bool = False
    distance_km: Optional[float] = None
    eta_min: Optional[float] = None
    p_late_bayes: Optional[float] = None
    p_late_nn: Optional[float] = None
    # Set by the controller from the map. CSP demo orders can set it directly.
    zone: Optional[str] = None
    trace: list[str] = field(default_factory=list)


@dataclass
class Rider:
    rider_id: str
    vehicle: Vehicle
    capacity: int  # orders this rider may hold in one time slot
    zones: list[Zone]
    # Max orders across the whole shift. None means "no extra cap" (only `capacity`).
    max_items: Optional[int] = None
    # Hours on a 24-hour clock. A slot is allowed when it sits inside [start, end].
    shift_start: int = 0
    shift_end: int = 24


@dataclass
class Conditions:
    traffic: float  # 0 to 100
    hour: int  # 0 to 23
    rain: bool


@dataclass
class SearchResult:
    path: list[str]
    cost_km: float
    expanded: int
    generated: int
    runtime_ms: float
    found: bool
    algorithm: str
    trace: list[dict] = field(default_factory=list)


@dataclass
class TourResult:
    order: list[str]  # stop names, depot is not included (it is added at both ends)
    cost_km: float
    full_path: list[str]  # depot -> roads -> stops -> depot
    runtime_ms: float
    method: str
    history: list[float] = field(default_factory=list)


@dataclass
class CSPResult:
    # order_id -> (rider_id, slot index). None means no solution.
    assignment: Optional[dict[str, tuple[str, int]]]
    assignments: int
    backtracks: int
    fc_prunes: int
    runtime_ms: float
    message: str = ""


@dataclass
class AgentPlan:
    orders: list[Order]
    tour: TourResult
    schedule: CSPResult
    total_km: float
    fuzzy_delay_min: float
    utility: float
    log: list[str] = field(default_factory=list)
    # One optimised tour per rider who was given at least one stop.
    rider_tours: dict[str, TourResult] = field(default_factory=dict)
    # One plain-language explanation per order (the "Why?" panel).
    explanations: list[dict] = field(default_factory=list)
