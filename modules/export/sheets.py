# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: modules/export/sheets.py - Downloadable plan CSV and rider PDF sheets
# Exports Fardin's AgentPlan
# ------------------------------------------------------------

"""Downloadable plan files. CSV for the orders, PDF for each rider's sheet.

No Streamlit here. The page only hands the bytes to a download button.
"""

from __future__ import annotations

import csv
import io

from fpdf import FPDF

from agent.models import AgentPlan


def _pdf_text(value: str) -> str:
    """Helvetica is a Latin-1 font. Swap the en dash used in the slot labels."""
    cleaned = str(value).replace("–", "-").replace("—", "-")
    return cleaned.encode("latin-1", "replace").decode("latin-1")


def plan_csv(plan: AgentPlan, slots: list[str]) -> str:
    """One row per order: priority, vehicle, rider, slot, ETA, lateness."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "order_id",
            "area",
            "type",
            "priority",
            "vehicle",
            "rider",
            "slot",
            "eta_min",
            "p_late_bayes",
            "p_late_nn",
        ]
    )
    assignment = plan.schedule.assignment or {}
    for order in plan.orders:
        rider, slot_name = "", ""
        if order.order_id in assignment:
            rider_id, slot = assignment[order.order_id]
            rider = rider_id
            slot_name = slots[slot] if 0 <= slot < len(slots) else str(slot)
        writer.writerow(
            [
                order.order_id,
                order.area,
                order.type,
                order.priority or "",
                order.vehicle or "",
                rider,
                slot_name,
                "" if order.eta_min is None else round(order.eta_min, 1),
                "" if order.p_late_bayes is None else round(order.p_late_bayes, 3),
                "" if order.p_late_nn is None else round(order.p_late_nn, 3),
            ]
        )
    return buffer.getvalue()


def rider_sheet_pdf(plan: AgentPlan, slots: list[str]) -> bytes:
    """One page per rider: stops in order, kilometres, ETA, and the items."""
    pdf = FPDF()
    pdf.compress = False
    pdf.set_auto_page_break(auto=True, margin=15)
    assignment = plan.schedule.assignment or {}
    by_rider: dict[str, list] = {}
    for order in plan.orders:
        if order.order_id not in assignment:
            continue
        rider_id, slot = assignment[order.order_id]
        by_rider.setdefault(rider_id, []).append((slot, order))

    if not plan.rider_tours:
        pdf.add_page()
        pdf.set_font("Helvetica", size=14)
        pdf.cell(0, 10, "No rider was assigned.", new_x="LMARGIN", new_y="NEXT")
        return bytes(pdf.output())

    for rider_id, tour in plan.rider_tours.items():
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 10, _pdf_text(f"Delivery sheet: {rider_id}"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", size=11)
        pdf.cell(
            0,
            7,
            "Dhaka Smart Delivery Agent - AI route planning and dispatch",
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.set_font("Helvetica", size=12)
        pdf.cell(
            0,
            8,
            _pdf_text(f"Tour {tour.cost_km:.1f} km. Stops: {' -> '.join(tour.order) or '(none)'}"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.cell(
            0,
            8,
            _pdf_text("Road path: " + " -> ".join(tour.full_path)),
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 8, "Items in stop order", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", size=11)
        items = sorted(by_rider.get(rider_id, []), key=lambda pair: (pair[0], pair[1].order_id))
        if not items:
            pdf.cell(0, 7, "No items.", new_x="LMARGIN", new_y="NEXT")
            continue
        for slot, order in items:
            slot_name = slots[slot] if 0 <= slot < len(slots) else str(slot)
            eta = "n/a" if order.eta_min is None else f"{order.eta_min:.0f} min"
            pdf.cell(
                0,
                7,
                _pdf_text(
                    f"{order.order_id}  {order.area}  {order.type}  {order.priority or ''}  "
                    f"{order.vehicle or ''}  {slot_name}  ETA {eta}"
                ),
                new_x="LMARGIN",
                new_y="NEXT",
            )
    return bytes(pdf.output())
