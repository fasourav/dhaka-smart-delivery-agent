# ------------------------------------------------------------
# Owner: Hamim (Part 3 - Uncertainty, Learning, Utility, Game Search & Chat)
# File: modules/game/rival_couriers.py - Minimax and alpha-beta pruning
# ------------------------------------------------------------

"""M11. Rival couriers: minimax and alpha-beta pruning.

You (MIN) and an AI courier (MAX) share a 7x7 grid. Orders are worth 1 to 5
points. A move is one step Up, Down, Left or Right. You cannot leave the
board or step onto the other courier. Stepping on an order collects it.
The human moves first in a normal game. The search function below is called
when it is the AI's turn: the root always moves as the AI.

The game ends after 30 plies or when no orders are left.
Terminal score: 10 * (AI score - human score).
Otherwise the same difference, plus a small bonus for being closer (Manhattan
distance) to the remaining orders than the human is.

Alpha-beta visits fewer nodes and returns the same move and value, as long
as both searches try moves in the same order: Up, Down, Left, Right
(Knuth and Moore, 1975).

Node counting matches the prototype: the root counts as one node, and every
recursive call counts as one node. Stops that pruning skips are not counted.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from modules.rng_util import mulberry32

SIZE = 7
# (name, dx, dy). y grows downward, so Up decreases y. This is the prototype's order.
DIRS = (("Up", 0, -1), ("Down", 0, 1), ("Left", -1, 0), ("Right", 1, 0))


@dataclass(frozen=True)
class GameState:
    me: tuple[int, int]
    ai: tuple[int, int]
    orders: frozenset  # (x, y, value)
    score_me: int
    score_ai: int
    ply: int
    max_plies: int = 30
    turn: str = "me"


def new_game(seed: int = 5, n_orders: int = 9, max_plies: int = 30) -> GameState:
    """Place orders with the prototype's random generator. Seed 5 is the demo board."""
    rng = mulberry32(seed)
    forbidden = {(0, 0), (SIZE - 1, SIZE - 1)}
    placed: dict[tuple[int, int], int] = {}
    while len(placed) < n_orders:
        x = int(rng() * SIZE)
        y = int(rng() * SIZE)
        if (x, y) in forbidden or (x, y) in placed:
            continue
        placed[(x, y)] = 1 + int(rng() * 5)
    orders = frozenset((x, y, value) for (x, y), value in placed.items())
    return GameState(
        me=(0, 0),
        ai=(SIZE - 1, SIZE - 1),
        orders=orders,
        score_me=0,
        score_ai=0,
        ply=0,
        max_plies=max_plies,
        turn="me",
    )


def game_over(state: GameState) -> bool:
    return state.ply >= state.max_plies or len(state.orders) == 0


def legal_moves(state: GameState, who: str) -> list[str]:
    """Move names that stay on the board and do not land on the rival."""
    x, y = state.me if who == "me" else state.ai
    other_x, other_y = state.ai if who == "me" else state.me
    names = []
    for name, dx, dy in DIRS:
        next_x, next_y = x + dx, y + dy
        if (
            0 <= next_x < SIZE
            and 0 <= next_y < SIZE
            and not (next_x == other_x and next_y == other_y)
        ):
            names.append(name)
    return names


def _delta(name: str) -> tuple[int, int]:
    for move_name, dx, dy in DIRS:
        if move_name == name:
            return dx, dy
    raise ValueError(f"Unknown move: {name}")


def apply_move(state: GameState, who: str, move: str) -> GameState:
    """Return the new state after `who` takes one step. Does not mutate `state`."""
    dx, dy = _delta(move)
    me_x, me_y = state.me
    ai_x, ai_y = state.ai
    if who == "me":
        me_x, me_y = me_x + dx, me_y + dy
        position = (me_x, me_y)
    elif who == "ai":
        ai_x, ai_y = ai_x + dx, ai_y + dy
        position = (ai_x, ai_y)
    else:
        raise ValueError("who must be 'me' or 'ai'")
    score_me, score_ai = state.score_me, state.score_ai
    orders = set(state.orders)
    collected = None
    for item in orders:
        if (item[0], item[1]) == position:
            collected = item
            break
    if collected is not None:
        orders.remove(collected)
        if who == "me":
            score_me += collected[2]
        else:
            score_ai += collected[2]
    return GameState(
        me=(me_x, me_y),
        ai=(ai_x, ai_y),
        orders=frozenset(orders),
        score_me=score_me,
        score_ai=score_ai,
        ply=state.ply + 1,
        max_plies=state.max_plies,
        turn="ai" if who == "me" else "me",
    )


def evaluate(state: GameState) -> float:
    """Positive is good for the AI. Terminal positions are multiplied by 10, and so is the heuristic."""
    value = float(state.score_ai - state.score_me)
    if game_over(state):
        return value * 10.0
    for x, y, points in state.orders:
        distance_ai = abs(x - state.ai[0]) + abs(y - state.ai[1])
        distance_me = abs(x - state.me[0]) + abs(y - state.me[1])
        value += points * (distance_me - distance_ai) / (distance_me + distance_ai + 1) * 0.5
    return value * 10.0


def minimax(state: GameState, depth: int, alpha_beta: bool = True) -> tuple[str, float, int]:
    """Best move for the AI, its value, and the number of nodes visited.

    The root always moves as the AI, even if state.turn says otherwise.
    That matches the prototype and the system-plan test (AI to move on the
    starting board).
    """
    if depth < 1:
        raise ValueError("depth must be at least 1")
    nodes = 0

    def recurse(current: GameState, remaining: int, alpha: float, beta: float) -> float:
        nonlocal nodes
        nodes += 1
        if remaining == 0 or game_over(current):
            return evaluate(current)
        maximising = current.turn == "ai"
        moves = legal_moves(current, current.turn)
        if not moves:
            return evaluate(current)
        best = -math.inf if maximising else math.inf
        for move in moves:
            value = recurse(apply_move(current, current.turn, move), remaining - 1, alpha, beta)
            if maximising:
                best = max(best, value)
                alpha = max(alpha, value)
            else:
                best = min(best, value)
                beta = min(beta, value)
            if alpha_beta and alpha >= beta:
                break
        return best

    nodes += 1
    best_move = legal_moves(state, "ai")[0]
    best_value = -math.inf
    alpha = -math.inf
    for move in legal_moves(state, "ai"):
        child = apply_move(state, "ai", move)
        value = recurse(
            child,
            depth - 1,
            alpha if alpha_beta else -math.inf,
            math.inf,
        )
        if value > best_value:
            best_value = value
            best_move = move
        if alpha_beta:
            alpha = max(alpha, value)
    return best_move, best_value, nodes
