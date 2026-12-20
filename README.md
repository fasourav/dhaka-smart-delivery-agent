# Dhaka Smart Delivery Agent

Dhaka Smart Delivery Agent is a standalone AI project: a utility-based agent for a small delivery company in Dhaka. Given a batch of orders plus traffic, the hour, and whether it is raining, the agent sets a priority, chooses a bike or a car, plans a route across 20 areas, estimates delay, predicts the chance of a late delivery, and assigns each order to a rider and a time slot. Every step is a standard AI technique, and every decision is explained.

![Three rider tours on an OpenStreetMap view of Dhaka](docs/screenshots/01-agent-map.png)

![Agent Run: 96.7 km across those three riders](docs/screenshots/01-agent-run.png)

![Informed search: A* and UCS find 18.5 km; BFS finds 26.1 km](docs/screenshots/05-informed.png)

## Features

| AI concept | What the agent does | Module |
|---|---|---|
| Knowledge representation | 20 Dhaka areas, 34 roads, straight-line heuristic | M01 Map graph |
| Uninformed search | BFS, DFS, UCS, depth-limited search, iterative deepening | M02 |
| Informed search | Greedy best-first, A* (admissible straight-line heuristic), hill climbing | M03 |
| Local search / TSP | Nearest neighbour, brute force (up to 8 stops), genetic algorithm | M04 |
| Constraint satisfaction | Rider and time-slot assignment with backtracking, MRV, and forward checking | M05 |
| First-order logic | Bike or car, and cold box, in Prolog (Python fallback if SWI-Prolog is missing) | M06 |
| Expert system | Order priority by forward chaining, with salience, specificity, recency, or rule order | M07 |
| Uncertainty | Bayes' rule for P(late given rain and rush hour), plus certainty factors | M08 |
| Fuzzy logic | Mamdani system: traffic and time of day to delay in minutes | M09 |
| Machine learning | Decision tree, Naive Bayes, and a small neural network on 1,200 synthetic deliveries | M10 |
| Re-planning | A simulated day: new order, rain, blocked road, rider off. Only the affected steps re-run | `modules/replan` |
| Several riders | Each assigned rider gets their own tour | `modules/routing` |
| Explanations | A Why? card per order (rules, Prolog, fuzzy, Bayes, net, CSP) | `modules/explain` |
| Map | OpenStreetMap, one colour per rider | `modules/viz/real_map.py` |
| Chat | Pattern matcher for a few manager commands. No API key | `modules/chat` |
| Dashboard and what-if | Km, on-time %, urgent orders, riders busy, with deltas against the demo baseline. Sliders are cached | Agent Run |
| Live demo controls | Add, edit, or delete orders and riders, and block roads. The plan, map, and sheets rebuild at once | Agent Run |
| Watch the search | Step and Play through A* (frontier, explored, f = g + h) and the tour as it grows | Informed Search, Agent Run |
| Compare algorithms | BFS, DFS, UCS, IDS, Greedy, A*, hill climbing on one pair and on every pair | Compare algorithms page |
| Rider shifts | Per-slot capacity, a shift-wide max, and shift hours. The CSP says why a batch is impossible | `data/riders.csv`, M05 |
| Downloads | Plan as CSV, one PDF delivery sheet per rider | `modules/export` |
| Remembered days | Each simulated day is stored in SQLite and kept across restarts | `data/agent_history.db` |
| Adversarial search | Two couriers on a 7×7 grid: minimax and alpha-beta pruning | M11 |
| Intelligent agents | One pipeline and a utility score U | M12 Agent controller |
| — | One Streamlit page per module, plus the full agent run | M13 |

A plain-English walkthrough of each algorithm, with the project's own numbers, is in [docs/GUIDE.md](docs/GUIDE.md).

## Tech stack

- Python 3.12+ (tested on 3.12–3.14)
- Streamlit for the app
- NetworkX, NumPy, pandas, Matplotlib, scikit-learn, scikit-fuzzy, PyYAML, joblib
- Optional: SWI-Prolog 9 and pyswip
- pytest

Algorithms live in `modules/` and do not import Streamlit. The pages in `app/` only call those functions.

## Project structure

```text
dhaka-smart-delivery-agent/
├── README.md
├── start_demo.bat              Windows one-click launcher
├── requirements.txt
├── config.yaml                 utility weights, speed, seeds
├── agent/                      controller, shared data types, utility U
├── modules/
│   ├── graph/                  M01 map
│   ├── search/                 M02 uninformed, M03 informed
│   ├── tsp/                    M04 nearest neighbour, brute force, GA
│   ├── csp/                    M05 rider scheduling
│   ├── logic/                  M06 rules.pl, Prolog bridge, Python fallback
│   ├── expert/                 M07 forward chaining
│   ├── uncertainty/            M08 Bayes
│   ├── fuzzy/                  M09 Mamdani delay
│   ├── ml/                     M10 dataset, three classifiers
│   ├── game/                   M11 minimax and alpha-beta
│   └── viz/                    charts
├── app/                        Streamlit home page and pages/
├── data/                       areas, roads, orders, riders, rules, deliveries
├── scripts/launch_demo.py      starts Streamlit and the app window
├── experiments/run_all.py      experiments E1–E8
├── results/                    CSV tables from the experiments
├── tests/                      the project's test cases
└── docs/
    ├── GUIDE.md                beginner learning guide
    ├── TEAM_GUIDE.md           which member owns which files
    ├── interfaces.md           function names shared by the team
    ├── screenshots/            the pictures above
    └── ui_prototype/           earlier HTML mockup; still the old planning kilometres (A* 18.0 km, one tour 67.9 km, 300 rows)
```

## Setup and run

### One-Click Launch (Windows)

Double-click `start_demo.bat` in this folder. The first run finds Python 3.12 or newer, creates `.venv`, and installs `requirements.txt`. Later runs skip that setup and start quickly. The launcher opens the Streamlit app in its own Google Chrome window, or Microsoft Edge if Chrome is not installed. If neither browser is found, it opens the default browser. Click **X** on that window to shut Streamlit down and leave the virtual environment.

If Python 3.12+ is missing, the window stays open with a short message so you can install it from [python.org](https://www.python.org/downloads/) and tick **Add python.exe to PATH**.

### Windows (manual)

Open PowerShell in this folder (the one that contains `app` and `requirements.txt`).

```powershell
py -3 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app/Home.py
```

If `py -3` is not found, install Python 3.12, 3.13, or 3.14 from [python.org](https://www.python.org/downloads/) and tick **Add python.exe to PATH**. Then use `python -m venv .venv` instead of `py -3 -m venv .venv`.

The browser opens at `http://localhost:8501` on **Agent Run**, the home page. In the left sidebar, the module pages are grouped under **How it works**. Each page has **Load demo example**. The top-right menu has Settings → Theme for light and dark. Stop the app with Ctrl+C.

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app/Home.py
```

### Optional: SWI-Prolog

The vehicle rules in `modules/logic/rules.pl` run in SWI-Prolog when it is installed, and in pure Python when it is not. The answers match either way.

1. Install [SWI-Prolog 9](https://www.swi-prolog.org/download/stable) and leave **Add to PATH** ticked.
2. Open a new terminal, activate the virtual environment, and run `swipl --version`.
3. `pyswip` is already in `requirements.txt`. The agent uses Prolog when `swipl` works.
4. To force the Python engine, set `prolog: python` in `config.yaml`.

## Tests and experiments

```powershell
python -m pytest -q
python experiments/run_all.py
```

`pytest` checks the current roads (A* 18.5 km versus BFS 26.1 km on Mohammadpur → Bashundhara, three rider tours totalling 96.7 km, CSP backtrack counts, Bayes, fuzzy delay, the three classifiers, re-planning, the chat commands, shifts and max items, the search playback frames, the CSV and PDF exports, the day database, and a headless load of every page including Play, Step, and the download buttons). `experiments/run_all.py` writes E1–E8 as CSV files in `results/`.

## Team

Four people. The file each person owns is listed in [docs/TEAM_GUIDE.md](docs/TEAM_GUIDE.md).

| Person | Owns |
|---|---|
| Person 1 | Search, TSP, the agent controller, and utility |
| Person 2 | CSP, Prolog rules, and the expert system |
| Person 3 | The map, Bayes, fuzzy delay, and the game |
| Person 4 | The dataset, the three classifiers, charts, and the Streamlit app |

Shared types live in `agent/models.py`. Do not rename a field alone. The contract is written down in [docs/interfaces.md](docs/interfaces.md).

## Data

Road kilometres in `data/roads.csv` are driving distances from the public OSRM demo server on 10 December 2026 (`source` column `osrm_2026-12-10`). They are the route between one landmark per area, rounded to 0.1 km. They are not a full street survey. The straight-line check uses real latitude and longitude, and every road is at least that long, so A* stays admissible. Mohammadpur → Bashundhara is 18.5 km with UCS and A*, and 26.1 km with BFS.

Refresh them with `python scripts/refresh_roads.py`. If the OSRM server cannot be reached, the script writes straight-line km times 1.35 and says so in the `source` column. Then re-run the tests and update any expected kilometres that moved.

The 1,200 delivery rows are synthetic. The recipe is in [docs/GUIDE.md](docs/GUIDE.md) and `modules/ml/simulate_history.py`. The sidebar keeps **Agent Run** as the home page. The module pages, Day and learning, Manager chat, and Compare algorithms are under **How it works**. `data/agent_history.db` is created when you run a simulated day and is not committed.
