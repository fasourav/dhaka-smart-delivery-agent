# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: agent/data_io.py - Load CSV and JSON files from data/
# ------------------------------------------------------------

"""Read the CSV and JSON files in data/. The UI and the tests use these loaders."""

from __future__ import annotations

import csv
import json

import yaml

from agent.models import Order, Rider
from modules.paths import resolve_path


def _yes(value: str) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def load_orders(path: str = "data/orders.csv") -> list[Order]:
    file_path = resolve_path(path)
    orders = []
    with file_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            orders.append(
                Order(
                    order_id=row["order_id"].strip(),
                    area=row["area"].strip(),
                    type=row["type"].strip(),
                    fragile=_yes(row.get("fragile", "")),
                    heavy=_yes(row.get("heavy", "")),
                    bulky=_yes(row.get("bulky", "")),
                    express=_yes(row.get("express", "")),
                    vip=_yes(row.get("vip", "")),
                    window=(int(row["window_start"]), int(row["window_end"])),
                )
            )
    return orders


def load_riders(path: str = "data/riders.csv") -> list[Rider]:
    file_path = resolve_path(path)
    riders = []
    with file_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            zones = [part.strip() for part in row["zones"].split(";") if part.strip()]
            max_raw = (row.get("max_items") or "").strip()
            start_raw = (row.get("shift_start") or "").strip()
            end_raw = (row.get("shift_end") or "").strip()
            riders.append(
                Rider(
                    rider_id=row["rider_id"].strip(),
                    vehicle=row["vehicle"].strip(),  # type: ignore[arg-type]
                    capacity=int(row["capacity_per_slot"]),
                    zones=zones,  # type: ignore[arg-type]
                    max_items=int(max_raw) if max_raw else None,
                    shift_start=int(start_raw) if start_raw else 0,
                    shift_end=int(end_raw) if end_raw else 24,
                )
            )
    return riders


def load_slots(path: str = "data/slots.json") -> list[str]:
    return list(json.loads(resolve_path(path).read_text(encoding="utf-8")))


def load_config(path: str = "config.yaml") -> dict:
    return yaml.safe_load(resolve_path(path).read_text(encoding="utf-8"))
