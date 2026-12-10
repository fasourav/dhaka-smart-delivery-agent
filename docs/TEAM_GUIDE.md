# Who owns which files

The work is split across four people. Use Person 1–4 until you write in real names. Person 3 and Person 4 have the gentlest start, because those modules follow a library or a small formula. Person 1 connects the pieces, so that role needs the most reading of other people's files.

Do not edit a file you do not own without telling the owner. Shared types live in `agent/models.py`. If a field must change, all four people agree first, and `docs/interfaces.md` is updated in the same change.

## Person 1 — search, routes, and the agent loop

| Owns | File |
|---|---|
| Uninformed search | `modules/search/uninformed.py`, `modules/search/_engine.py` |
| Informed search | `modules/search/informed.py` |
| TSP | `modules/tsp/nearest_neighbour.py`, `modules/tsp/brute_force.py`, `modules/tsp/ga.py`, `modules/tsp/common.py` |
| Controller and utility | `agent/controller.py`, `agent/utility.py` |
| Tests | `tests/test_search.py`, `tests/test_tsp.py`, `tests/test_integration.py` |
| Experiments | E1, E2, E3, E7 inside `experiments/run_all.py` |
| Re-planning and the simulated day | `modules/replan/replan.py`, `modules/replan/day.py` |
| Per-rider tours | `modules/routing/multi_rider.py` |
| Search playback and the comparison | `modules/search/playback.py`, `modules/search/compare.py`, `app/pages/15_Algorithm_Comparison.py` |
| Pages | `app/pages/03_Uninformed_Search.py`, `app/pages/04_Informed_Search.py`, `app/pages/05_TSP_GA.py`, `app/pages/13_Day_and_Learning.py`, `app/Home.py` (with Person 4) |

Also owns the repository and the weekly meeting.

## Person 2 — constraints and knowledge

| Owns | File |
|---|---|
| CSP | `modules/csp/rider_scheduler.py` |
| Prolog | `modules/logic/rules.pl`, `modules/logic/prolog_bridge.py`, `modules/logic/fallback_rules.py` |
| Expert system | `modules/expert/priority_rules.py`, `data/expert_rules.json` |
| Interface notes | `docs/interfaces.md`, `agent/models.py` (with the team) |
| Why panel and chat | `modules/explain/why.py`, `modules/chat/parser.py` |
| Tests | `tests/test_csp.py`, `tests/test_logic.py`, `tests/test_expert.py` |
| Experiment | E4 |
| Pages | `app/pages/06_CSP.py`, `app/pages/07_First_Order_Logic.py`, `app/pages/08_Expert_System.py` |

Also keeps the shared interface notes in sync.

## Person 3 — map, uncertainty, fuzzy logic, game

| Owns | File |
|---|---|
| Map | `modules/graph/map_graph.py`, `data/areas.csv`, `data/roads.csv`, `data/README.md` |
| Bayes | `modules/uncertainty/bayes.py`, `data/bayes_params.json` |
| Fuzzy | `modules/fuzzy/delay_fis.py`, `data/fuzzy_config.json` |
| Game | `modules/game/rival_couriers.py` |
| Real distances and the map | `scripts/refresh_roads.py`, `modules/viz/real_map.py`, `data/areas.csv` (lat, lon), `data/roads.csv` |
| Tests | `tests/test_graph.py`, `tests/test_bayes.py`, `tests/test_fuzzy.py`, `tests/test_game.py` |
| Experiments | E5, E8 |
| Pages | `app/pages/02_Dhaka_Area_Map.py`, `app/pages/09_Uncertainty.py`, `app/pages/10_Fuzzy_Logic.py`, `app/pages/12_Game_Search.py` |

Also leads testing: before the demo, this person runs `python -m pytest -q` on a freshly cloned copy.

## Person 4 — data, learning, and the screens

| Owns | File |
|---|---|
| Dataset and learning | `modules/ml/simulate_history.py`, `modules/ml/train.py`, `modules/ml/predict.py`, `modules/learning/history.py`, `modules/learning/store.py`, `data/deliveries.csv` |
| Charts, colours, downloads | `modules/viz/plots.py`, `modules/plan/summary.py`, `modules/export/sheets.py`, `app/widgets.py` |
| App shell | `app/common.py`, `app/Home.py`, `app/pages/01_Agent_PEAS.py`, `app/pages/11_Machine_Learning.py`, `.streamlit/config.toml` |
| Experiment runner | `experiments/run_all.py` (E6, and keeping the script runnable) |
| Tests | `tests/test_ml.py`, `tests/test_plots.py` |

Also keeps the screens close to the HTML prototype in `docs/ui_prototype/index.html`, and looks after the demo laptop.

## Shared files

| File | Rule |
|---|---|
| `agent/models.py` | Person 2 writes it down. Nobody renames a field alone |
| `config.yaml` | Person 1. Weights and seeds |
| `data/orders.csv`, `data/riders.csv`, `data/slots.json` | Person 4, because the dashboard reads them |
| `requirements.txt`, `README.md` | Person 1, reviewed by Person 3 |
| `docs/GUIDE.md` | Whoever explains a module adds the matching section. Person 1 keeps the tone consistent |

## Demo script (about 6 minutes)

| Time | Who | Page |
|---|---|---|
| 0:00–0:45 | Person 1 | Agent and PEAS, then the pipeline on Agent Run |
| 0:45–2:00 | Person 1 | Uninformed and Informed Search (A* 18.5 km vs BFS 26.1 km), then the three rider tours |
| 2:00–3:15 | Person 2 | Expert system (food, 12 km, salience vs specificity), logic (`canCarry(R, o1)`), CSP (522 vs 0, then the impossible example) |
| 3:15–4:30 | Person 3 | Fuzzy (traffic 40 at 08:00), Bayes (30% → 75%), game (depth 6: 487 vs 245) |
| 4:30–5:45 | Person 4 | Machine learning table, then Agent Run on the sample orders |
| 5:45–6:15 | Person 1 | One limitation: the kilometres and the training rows are synthetic |
