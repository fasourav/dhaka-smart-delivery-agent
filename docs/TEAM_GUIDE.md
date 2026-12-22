# Who owns which files

Each source file starts with an owner header so the team can see who wrote that part and where it begins. Do not edit a file you do not own without telling the owner. Shared types live in `agent/models.py`. If a field must change, all four people agree first, and `docs/interfaces.md` is updated in the same change.

## Code ownership

### Taha — Part 1: Map, Search, Routing & Launching

| Area | Files |
|---|---|
| Map | `modules/graph/` |
| Search | `modules/search/` |
| TSP | `modules/tsp/` |
| Per-rider tours | `modules/routing/` |
| Charts and the real map | `modules/viz/` |
| Launching | `start_demo.bat`, `scripts/launch_demo.py`, `scripts/__init__.py` |
| Road refresh | `scripts/refresh_roads.py` |

### Joty — Part 2: Scheduling, Logic, Priority Rules & Live Editing

| Area | Files |
|---|---|
| CSP | `modules/csp/` |
| Prolog and fallback | `modules/logic/` (`rules.pl`, `prolog_bridge.py`, `fallback_rules.py`) |
| Expert system | `modules/expert/` |
| Why cards | `modules/explain/` |
| Live editing | `modules/live/`, `app/live_controls.py` |

`data/expert_rules.json` is Joty's data file. It has no owner comment.

### Hamim — Part 3: Uncertainty, Learning, Utility, Game Search & Chat

| Area | Files |
|---|---|
| Fuzzy delay | `modules/fuzzy/` |
| Bayes | `modules/uncertainty/` |
| Machine learning | `modules/ml/` |
| Game search | `modules/game/` |
| Learning from days | `modules/learning/` |
| Plan summaries | `modules/plan/` |
| Manager chat | `modules/chat/` |
| Utility | `agent/utility.py` |

### Fardin — Integration, Main Screen, Re-planning & Testing

| Area | Files |
|---|---|
| Agent loop and shared types | `agent/controller.py`, `agent/models.py`, `agent/data_io.py`, `agent/__init__.py` |
| Main Streamlit screen | `app/Home.py`, `app/pages/`, `app/common.py`, `app/widgets.py`, `app/__init__.py` |
| Re-planning | `modules/replan/` |
| Downloads | `modules/export/` |
| Shared helpers | `modules/__init__.py`, `modules/paths.py`, `modules/rng_util.py` |
| Tests | `tests/` |
| Experiments | `experiments/run_all.py` |
| Config | `config.yaml` (no owner comment; not a source file) |

`app/live_controls.py` stays with Joty. The Streamlit pages belong to Fardin even when a page calls another person's module.

The pipeline in `DeliveryAgent.run()` is Fardin's integration code. Inline comments there name the owner of each step: expert system and Prolog and CSP (Joty), routes (Taha), fuzzy / Bayes / ML and utility (Hamim), Why cards (Joty).

## Shared files

| File | Rule |
|---|---|
| `agent/models.py` | Fardin writes it down. Nobody renames a field alone |
| `config.yaml` | Fardin. Weights and seeds |
| `data/areas.csv`, `data/roads.csv`, `data/README.md` | Taha, because the map and search read them |
| `data/orders.csv`, `data/riders.csv`, `data/slots.json` | Fardin, because the dashboard reads them |
| `data/bayes_params.json`, `data/fuzzy_config.json`, `data/deliveries.csv` | Hamim |
| `data/expert_rules.json` | Joty |
| `requirements.txt`, `README.md` | Fardin, reviewed by the team |
| `docs/GUIDE.md` | Whoever explains a module adds the matching section. Fardin keeps the tone consistent |

## Demo script (about 6 minutes)

| Time | Who | Page |
|---|---|---|
| 0:00–0:45 | Fardin | Agent and PEAS, then the pipeline on Agent Run |
| 0:45–2:00 | Taha | Uninformed and Informed Search (A* 18.5 km vs BFS 26.1 km), then the three rider tours |
| 2:00–3:15 | Joty | Expert system (food, 12 km, salience vs specificity), logic (`canCarry(R, o1)`), CSP (522 vs 0, then the impossible example) |
| 3:15–4:30 | Hamim | Fuzzy (traffic 40 at 08:00), Bayes (30% → 75%), game (depth 6: 487 vs 245) |
| 4:30–5:45 | Hamim, then Fardin | Machine learning table, then Agent Run on the sample orders |
| 5:45–6:15 | Fardin | One limitation: the kilometres and the training rows are synthetic |
