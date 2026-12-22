# ------------------------------------------------------------
# Owner: Joty (Part 2 - Scheduling, Logic, Priority Rules & Live Editing)
# File: modules/logic/prolog_bridge.py - First-order logic bridge to Prolog or the Python fallback
# ------------------------------------------------------------

"""M06. Delivery rules in first-order logic.

The knowledge base is modules/logic/rules.pl. When SWI-Prolog is installed,
queries go through pyswip (real backward chaining). When it is not, or when
engine='python', the same questions are answered by fallback_rules.py.

Both engines see the same rules. Facts such as fragile(o4) are asserted per
run and cleared by reset_facts(), so one run cannot leak into the next.

'not' in these rules is negation as failure: if we cannot prove needsCar(X),
we treat it as false and allow a bike. That is not the same as classical
"it is false that".
"""

from __future__ import annotations

import re
from pathlib import Path

from agent.models import Order
from modules.logic.fallback_rules import parse_kb, prove
from modules.paths import resolve_path

_DYNAMIC = ["order", "fragile", "heavy", "bulky", "perishable", "far", "rider", "hasCar"]


def prolog_atom(name: str) -> str:
    """A Prolog atom. Capitalised names are quoted so they are not variables."""
    if re.match(r"^[a-z][A-Za-z0-9_]*$", name):
        return name
    escaped = name.replace("'", "\\'")
    return f"'{escaped}'"


class PrologRules:
    """Ask needsCar / useBike / canCarry. engine is 'auto', 'prolog' or 'python'."""

    _prolog = None
    _consulted: str | None = None

    def __init__(
        self, rules_path: str = "modules/logic/rules.pl", engine: str | None = None
    ) -> None:
        path = resolve_path(rules_path)
        if not path.is_file():
            raise FileNotFoundError(f"Cannot find Prolog rules: {rules_path}")
        self.rules_path = str(path.resolve())
        text = Path(self.rules_path).read_text(encoding="utf-8")
        clauses, errors = parse_kb(text)
        if errors:
            raise ValueError("Could not parse rules.pl: " + "; ".join(errors))
        self._rule_clauses = clauses
        self._facts: list[str] = []
        self.engine_name = self._choose_engine(engine)
        self.warning = ""
        if self.engine_name == "python":
            self.warning = "SWI-Prolog is not available, so the Python fallback rules were used."

    def _choose_engine(self, engine: str | None) -> str:
        if engine == "python":
            return "python"
        if engine == "prolog":
            self._ensure_prolog()
            return "prolog"
        try:
            self._ensure_prolog()
            return "prolog"
        except Exception:
            return "python"

    def _ensure_prolog(self) -> None:
        from pyswip import Prolog

        if PrologRules._prolog is None:
            PrologRules._prolog = Prolog()
        if PrologRules._consulted != self.rules_path:
            # Forward slashes so the path is safe on Windows too.
            PrologRules._prolog.consult(Path(self.rules_path).as_posix())
            PrologRules._consulted = self.rules_path

    def reset_facts(self) -> None:
        """Remove every fact asserted by a previous order batch."""
        self._facts = []
        if self.engine_name == "prolog" and PrologRules._prolog is not None:
            for name in _DYNAMIC:
                list(PrologRules._prolog.query(f"retractall({name}(_))"))

    def assert_facts(self, facts: list[str]) -> None:
        """Add ground facts such as 'fragile(o1)' (a trailing dot is optional)."""
        for fact in facts:
            clean = fact.strip().rstrip(".").strip()
            if not clean:
                continue
            self._facts.append(clean)
            if self.engine_name == "prolog":
                PrologRules._prolog.assertz(clean)

    def load_order_facts(self, orders: list[Order], depot_km: dict[str, float]) -> None:
        """Assert one batch of order facts. far means strictly more than 8 km."""
        self.reset_facts()
        facts: list[str] = []
        for order in orders:
            atom = prolog_atom(order.order_id)
            facts.append(f"order({atom})")
            if order.fragile:
                facts.append(f"fragile({atom})")
            if order.heavy:
                facts.append(f"heavy({atom})")
            if order.bulky:
                facts.append(f"bulky({atom})")
            if order.type == "food":
                facts.append(f"perishable({atom})")
            distance = depot_km.get(order.order_id, depot_km.get(order.area))
            if distance is None:
                distance = order.distance_km
            if distance is not None and float(distance) > 8:
                facts.append(f"far({atom})")
        self.assert_facts(facts)

    def _python_clauses(self) -> list[dict]:
        fact_text = "\n".join(fact + "." for fact in self._facts)
        extra, errors = parse_kb(fact_text)
        if errors:
            raise ValueError("Bad fact: " + "; ".join(errors))
        return [*self._rule_clauses, *extra]

    def query(self, goal: str) -> list[dict]:
        """Answers for a goal. Each dict maps a variable name to a value.

        A ground goal that succeeds returns [{}]. Failure returns [].
        """
        goal = goal.strip().rstrip(".").strip()
        if self.engine_name == "python":
            return prove(self._python_clauses(), goal)["solutions"]
        rows = []
        seen = set()
        for row in PrologRules._prolog.query(goal):
            clean = {}
            for key, value in row.items():
                if isinstance(value, bytes):
                    value = value.decode()
                clean[str(key)] = str(value)
            marker = tuple(sorted(clean.items()))
            if marker not in seen:
                seen.add(marker)
                rows.append(clean)
        return rows

    def _proof(self, goal: str) -> tuple[bool, list[str]]:
        python_result = prove(self._python_clauses(), goal)
        if self.engine_name == "python":
            note = "Python fallback (SWI-Prolog not used for this answer)."
            return python_result["yes"], [note, *python_result["trace"][:40]]
        prolog_yes = len(self.query(goal)) > 0
        if prolog_yes == python_result["yes"]:
            note = "SWI-Prolog agrees with this backward-chaining proof."
        else:
            note = "WARNING: SWI-Prolog and the Python fallback disagreed."
        return prolog_yes, [note, *python_result["trace"][:40]]

    def vehicle(self, order_id: str) -> tuple[str, list[str]]:
        """('car'|'bike', proof lines). Car when needsCar(order) can be proved."""
        yes, proof = self._proof(f"needsCar({prolog_atom(order_id)})")
        if yes:
            return "car", proof + [f"So {order_id} needs a car."]
        return "bike", proof + [f"needsCar({order_id}) cannot be proved, so use a bike."]

    def needs_cold_box(self, order_id: str) -> bool:
        yes, _proof = self._proof(f"needsColdBox({prolog_atom(order_id)})")
        return yes
