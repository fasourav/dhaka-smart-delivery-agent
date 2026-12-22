# ------------------------------------------------------------
# Owner: Taha (Part 1 - Map, Search, Routing & Launching)
# File: scripts/refresh_roads.py - Fill data/roads.csv with driving kilometres
# ------------------------------------------------------------

"""Fill data/roads.csv with driving kilometres.

Tries the public OSRM demo server (no API key). One table request covers every
pair of landmarks. Each road is rounded to 0.1 km and, if that would be shorter
than the straight-line haversine distance, raised to the straight line so A*
stays admissible.

If the network call fails, the script writes haversine times 1.35 (rounded up
to 0.1 km) and sets the source column to haversine_x1.35_YYYY-MM-DD. The
source column records which one you got.

Usage (from the project folder):

    python scripts/refresh_roads.py
"""

from __future__ import annotations

import csv
import json
import math
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.graph.map_graph import haversine_km  # noqa: E402
from modules.rng_util import round1  # noqa: E402

AREAS = ROOT / "data" / "areas.csv"
ROADS = ROOT / "data" / "roads.csv"
OSRM = "https://router.project-osrm.org/table/v1/driving/"


def _read_areas() -> list[dict]:
    with AREAS.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _read_edges() -> list[tuple[str, str]]:
    with ROADS.open(newline="", encoding="utf-8") as handle:
        return [(row["from"].strip(), row["to"].strip()) for row in csv.DictReader(handle)]


def _ceil_tenth(km: float) -> float:
    """Round up to 0.1 km so we never store a value below the measurement."""
    return math.ceil(km * 10.0 - 1e-9) / 10.0


def _osrm_table(areas: list[dict]) -> dict[tuple[str, str], float] | None:
    names = [row["name"] for row in areas]
    loc = ";".join(f"{row['lon']},{row['lat']}" for row in areas)
    url = OSRM + loc + "?annotations=distance"
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            payload = json.loads(response.read().decode())
    except Exception as exc:  # network, timeout, HTTP error
        print(f"OSRM request failed: {exc}")
        return None
    if payload.get("code") != "Ok":
        print(f"OSRM status: {payload.get('code')}")
        return None
    matrix = payload["distances"]
    out: dict[tuple[str, str], float] = {}
    for i, left in enumerate(names):
        for j, right in enumerate(names):
            meters = matrix[i][j]
            if meters is None:
                continue
            out[(left, right)] = meters / 1000.0
            out[(right, left)] = meters / 1000.0
    return out


def main() -> None:
    areas = _read_areas()
    by_name = {row["name"]: row for row in areas}
    edges = _read_edges()
    today = date.today().isoformat()
    table = _osrm_table(areas)
    source = f"osrm_{today}" if table is not None else f"haversine_x1.35_{today}"
    rows = []
    for start, end in edges:
        a = by_name[start]
        b = by_name[end]
        straight = haversine_km(float(a["lat"]), float(a["lon"]), float(b["lat"]), float(b["lon"]))
        if table is not None and (start, end) in table:
            km = round1(table[(start, end)])
            used = source
        else:
            km = _ceil_tenth(straight * 1.35)
            used = f"haversine_x1.35_{today}"
        if km + 1e-9 < straight:
            km = _ceil_tenth(straight)
        rows.append({"from": start, "to": end, "km": f"{km:.1f}", "source": used})
    with ROADS.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["from", "to", "km", "source"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} roads. Source example: {rows[0]['source']}")


if __name__ == "__main__":
    main()
