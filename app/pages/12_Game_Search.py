# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/pages/12_Game_Search.py - Game Search page
# Runs Hamim's minimax and alpha-beta
# ------------------------------------------------------------

"""You against the AI courier. Minimax with and without alpha-beta."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st

from app.common import boot
from modules.game.rival_couriers import apply_move, game_over, legal_moves, minimax, new_game

boot(
    "Game Search",
    "You (blue) and the AI courier (red) race on a 7×7 grid. Numbers are order values. "
    "The AI looks ahead with minimax. Alpha-beta skips branches that cannot change the move. "
    "On the demo board at depth 6 it visits 245 nodes instead of 487, and still moves Up.",
)

if st.button("Load demo example / new game"):
    st.session_state.game = new_game(5)
    st.session_state.game_log = []
    st.rerun()

if "game" not in st.session_state:
    st.session_state.game = new_game(5)
    st.session_state.game_log = []

depth = st.slider("AI search depth", 2, 6, 4)
state = st.session_state.game


def cell(x, y):
    if state.me == (x, y):
        return "You"
    if state.ai == (x, y):
        return "AI"
    for ox, oy, value in state.orders:
        if (ox, oy) == (x, y):
            return str(value)
    return "·"


grid = [[cell(x, y) for x in range(7)] for y in range(7)]
st.table(grid)
st.write(
    f"Your score {state.score_me} · AI score {state.score_ai} · move {state.ply}/30 · orders left {len(state.orders)}"
)

if game_over(state):
    if state.score_me > state.score_ai:
        st.success("You win.")
    elif state.score_me < state.score_ai:
        st.error("The AI wins.")
    else:
        st.info("Draw.")
elif state.turn == "me":
    moves = legal_moves(state, "me")
    cols = st.columns(len(moves))
    for column, move in zip(cols, moves):
        if column.button(move):
            nxt = apply_move(state, "me", move)
            if not game_over(nxt):
                move_name, value, nodes = minimax(nxt, int(depth), True)
                _full_move, _full_value, full_nodes = minimax(nxt, int(depth), False)
                st.session_state.game_log.append(
                    {
                        "depth": int(depth),
                        "AI move": move_name,
                        "value": round(value, 1),
                        "alpha-beta nodes": nodes,
                        "minimax nodes": full_nodes,
                    }
                )
                nxt = apply_move(nxt, "ai", move_name)
            st.session_state.game = nxt
            st.rerun()
else:
    st.write(
        "AI is to move. Press a move after Load demo example, or this is the opening analysis."
    )

if st.button("Ask the AI what it would do from the demo start (depth 2, 4 and 6)"):
    opening = new_game(5)
    rows = []
    for look in (2, 4, 6):
        move_name, value, pruned = minimax(opening, look, True)
        _m, _v, full = minimax(opening, look, False)
        rows.append(
            {
                "depth": look,
                "move": move_name,
                "value": round(value, 1),
                "minimax nodes": full,
                "alpha-beta nodes": pruned,
            }
        )
    st.dataframe(rows, hide_index=True, width="stretch")

if st.session_state.game_log:
    st.subheader("AI decisions this game")
    st.dataframe(st.session_state.game_log, hide_index=True, width="stretch")
