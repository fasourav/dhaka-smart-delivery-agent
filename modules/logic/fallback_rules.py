# ------------------------------------------------------------
# Owner: Joty (Part 2 - Scheduling, Logic, Priority Rules & Live Editing)
# File: modules/logic/fallback_rules.py - Pure-Python backward chaining for the delivery rules
# ------------------------------------------------------------

"""Pure-Python backward chaining for the delivery rules.

This is the fallback for laptops without SWI-Prolog, and it is also what the
First-Order Logic page uses, because you can edit the text and see a
proof. It is ordinary SLD resolution with negation as failure (Russell and
Norvig, AIMA): start from the question, find a rule whose head matches, and
try to prove the body. "not P" succeeds only when P cannot be proved.

The control flow matches the HTML mockup, so the sample queries
(needsCar(X), useBike(X), canCarry(R, o1)) return the same answers.
"""

from __future__ import annotations

import re


def _is_var(token: str) -> bool:
    return bool(token) and (token[0].isupper() or token[0] == "_")


def _split_top(body: str) -> list[str]:
    """Split on commas that are not inside parentheses."""
    parts: list[str] = []
    depth = 0
    current = ""
    for char in body:
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        if char == "," and depth == 0:
            parts.append(current)
            current = ""
        else:
            current += char
    if current.strip():
        parts.append(current)
    return parts


def parse_term(text: str) -> dict:
    """Parse 'not needsCar(X)' or 'fragile(o1)' into {neg, pred, args}."""
    raw = text.strip()
    negative = False
    if re.match(r"^(not\s+|\\\+\s*)", raw):
        negative = True
        raw = re.sub(r"^(not\s+|\\\+\s*)", "", raw).strip()
    match = re.match(r"^([a-z][A-Za-z0-9_]*)\s*(?:\((.*)\))?$", raw)
    if not match:
        raise ValueError(f"Cannot parse: {text}")
    args = []
    if match.group(2):
        args = [part.strip() for part in _split_top(match.group(2)) if part.strip()]
    return {"neg": negative, "pred": match.group(1), "args": args}


def parse_kb(text: str) -> tuple[list[dict], list[str]]:
    """Parse a Prolog-style knowledge base. Returns (clauses, error messages)."""
    clauses: list[dict] = []
    errors: list[str] = []
    stripped = [re.sub(r"%.*$", "", line) for line in text.splitlines()]
    pieces = re.split(r"\.(?=\s|$)", "\n".join(stripped))
    index = 0
    for piece in pieces:
        line = re.sub(r"\s+", " ", piece).strip().rstrip(".").strip()
        if not line or line.startswith(":-"):
            continue
        index += 1
        try:
            if ":-" in line:
                head_text, body_text = line.split(":-", 1)
                head = parse_term(head_text)
                body = [parse_term(part) for part in _split_top(body_text)]
            else:
                head = parse_term(line)
                body = []
            if head["neg"]:
                raise ValueError("A rule head cannot be negated")
            clauses.append(
                {"pred": head["pred"], "args": head["args"], "body": body, "src": line + "."}
            )
        except ValueError as exc:
            errors.append(f"clause {index}: {exc}")
    return clauses, errors


def _walk(token: str, subst: dict) -> str:
    while _is_var(token) and token in subst:
        token = subst[token]
    return token


def _unify(left: dict, right: dict, subst: dict) -> dict | None:
    if left["pred"] != right["pred"] or len(left["args"]) != len(right["args"]):
        return None
    updated = dict(subst)
    for a_token, b_token in zip(left["args"], right["args"]):
        a_bound = _walk(a_token, updated)
        b_bound = _walk(b_token, updated)
        if a_bound == b_bound:
            continue
        if _is_var(a_bound):
            updated[a_bound] = b_bound
        elif _is_var(b_bound):
            updated[b_bound] = a_bound
        else:
            return None
    return updated


def _show(term: dict, subst: dict | None = None) -> str:
    args = [_walk(arg, subst) if subst is not None else arg for arg in term["args"]]
    if not args:
        return term["pred"]
    return term["pred"] + "(" + ", ".join(args) + ")"


def prove(clauses: list[dict], query: str, max_solutions: int = 50) -> dict:
    """Backward chain. solutions is a list of {Variable: value} bindings."""
    goals = [parse_term(part) for part in _split_top(query.strip().rstrip("."))]
    query_vars: list[str] = []
    for goal in goals:
        for arg in goal["args"]:
            if _is_var(arg) and arg not in query_vars:
                query_vars.append(arg)
    trace: list[str] = []
    solutions: list[dict] = []
    counter = {"n": 0}

    def rename(clause: dict) -> dict:
        counter["n"] += 1
        suffix = counter["n"]
        mapping: dict[str, str] = {}

        def rename_token(token: str) -> str:
            if not _is_var(token):
                return token
            mapping.setdefault(token, f"{token}_{suffix}")
            return mapping[token]

        return {
            "pred": clause["pred"],
            "args": [rename_token(arg) for arg in clause["args"]],
            "body": [
                {
                    "neg": part["neg"],
                    "pred": part["pred"],
                    "args": [rename_token(arg) for arg in part["args"]],
                }
                for part in clause["body"]
            ],
            "src": clause["src"],
        }

    def record(subst: dict) -> bool:
        binding = {var: _walk(var, subst) for var in query_vars}
        if binding not in solutions:
            solutions.append(binding)
            if query_vars:
                shown = ", ".join(f"{var} = {binding[var]}" for var in query_vars)
            else:
                shown = "true"
            trace.append(f"  => solution: {shown}")
        # False means "keep looking for more answers". True means "stop".
        return len(solutions) >= max_solutions

    def can_prove(goal: dict, subst: dict, depth: int) -> bool:
        """True if the positive goal has any proof. Used by negation as failure."""
        if depth > 40:
            return False

        def silent(pending: list[dict], subst_now: dict, depth_now: int) -> bool:
            if depth_now > 40:
                return False
            if not pending:
                return True
            current, *rest = pending
            if current["neg"]:
                if can_prove(
                    {"neg": False, "pred": current["pred"], "args": current["args"]},
                    subst_now,
                    depth_now + 1,
                ):
                    return False
                return silent(rest, subst_now, depth_now)
            for clause in clauses:
                renamed = rename(clause)
                updated = _unify(
                    {
                        "pred": current["pred"],
                        "args": [_walk(arg, subst_now) for arg in current["args"]],
                    },
                    {"pred": renamed["pred"], "args": renamed["args"]},
                    subst_now,
                )
                if updated is not None and silent(renamed["body"] + rest, updated, depth_now + 1):
                    return True
            return False

        return silent([goal], subst, depth)

    def search(pending: list[dict], subst: dict, depth: int) -> bool:
        if depth > 40 or len(trace) > 3000:
            return False
        if not pending:
            return record(subst)
        goal, *rest = pending
        pad = "  " * depth
        if goal["neg"]:
            positive = {"neg": False, "pred": goal["pred"], "args": goal["args"]}
            trace.append(pad + "Goal: not " + _show(positive, subst) + "  (negation as failure)")
            if can_prove(positive, subst, depth + 1):
                trace.append(pad + "  x " + _show(positive, subst) + " is provable, so not fails")
                return False
            trace.append(
                pad + "  ok " + _show(positive, subst) + " cannot be proved, so not succeeds"
            )
            return search(rest, subst, depth)

        trace.append(pad + "Goal: " + _show(goal, subst))
        matched = False
        for clause in clauses:
            renamed = rename(clause)
            updated = _unify(
                {"pred": goal["pred"], "args": [_walk(arg, subst) for arg in goal["args"]]},
                {"pred": renamed["pred"], "args": renamed["args"]},
                subst,
            )
            if updated is None:
                continue
            matched = True
            if renamed["body"]:
                trace.append(pad + "  try rule: " + renamed["src"])
            else:
                trace.append(pad + "  matches fact: " + renamed["src"])
            if search(renamed["body"] + rest, updated, depth + 1):
                return True
        if not matched:
            trace.append(pad + "  x no fact or rule matches")
        return False

    search(goals, {}, 0)
    return {"solutions": solutions, "trace": trace, "yes": bool(solutions), "vars": query_vars}
