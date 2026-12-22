# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_game.py - Game search test cases
# ------------------------------------------------------------

"""M11. Seed-5 board. Alpha-beta must match minimax and visit no extra nodes."""

import math

import pytest

from modules.game.rival_couriers import apply_move, evaluate, legal_moves, minimax, new_game

EXPECTED_ORDERS = {
    (4, 5, 2),
    (4, 0, 3),
    (5, 3, 5),
    (1, 5, 4),
    (3, 2, 5),
    (2, 5, 4),
    (1, 0, 4),
    (1, 1, 1),
    (3, 6, 2),
}


def test_seed_5_board_and_depths():
    state = new_game(5)
    assert set(state.orders) == EXPECTED_ORDERS
    assert state.me == (0, 0) and state.ai == (6, 6)
    expected = {2: ("Left", -30.0, 7, 7), 4: ("Up", -32.4, 55, 46), 6: ("Up", -21.4, 487, 245)}
    for depth, (move, value, full_nodes, pruned_nodes) in expected.items():
        full_move, full_value, full_count = minimax(state, depth, alpha_beta=False)
        pruned_move, pruned_value, pruned_count = minimax(state, depth, alpha_beta=True)
        assert full_move == move and pruned_move == move
        assert round(full_value, 1) == value
        assert round(pruned_value, 1) == value
        assert full_value == pytest.approx(pruned_value, abs=1e-9)
        assert full_count == full_nodes
        assert pruned_count == pruned_nodes
        assert pruned_count <= full_count


def test_alpha_beta_matches_on_random_boards():
    for seed in range(30):
        state = new_game(seed)
        for depth in (1, 2, 3):
            full = minimax(state, depth, False)
            pruned = minimax(state, depth, True)
            assert full[0] == pruned[0]
            assert full[1] == pytest.approx(pruned[1], abs=1e-6)
            assert pruned[2] <= full[2]


def test_moves_collect_an_order_and_stay_on_the_board():
    state = new_game(5)
    # (0, 0) is the top-left corner: y grows downward, so Up would leave the board.
    assert legal_moves(state, "me") == ["Down", "Right"]
    assert "Down" not in legal_moves(state, "ai")  # AI starts in the opposite corner
    # (1, 0) holds a 4-point order on this board. Right steps onto it.
    stepped = apply_move(state, "me", "Right")
    assert stepped.me == (1, 0)
    assert stepped.score_me == 4
    assert (1, 0, 4) not in stepped.orders
    assert stepped.turn == "ai"
    assert math.isfinite(evaluate(state))
