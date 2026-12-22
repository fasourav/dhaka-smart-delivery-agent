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
- Folium and streamlit-folium for the OpenStreetMap view
- fpdf2 for the rider PDF sheets
- Optional: SWI-Prolog 9 and pyswip
- pytest

Algorithms live in `modules/` and do not import Streamlit. The pages in `app/` only call those functions.

## Project structure

```text
dhaka-smart-delivery-agent/
├── README.md
├── start_demo.bat              Windows one-click launcher
├── requirements.txt
├── pyproject.toml              pytest and Black settings
├── config.yaml                 utility weights, speed, seeds
├── .streamlit/config.toml      light and dark theme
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
│   ├── viz/                    charts and the OpenStreetMap view
│   ├── replan/                 simulated day and re-planning
│   ├── routing/                one tour per rider
│   ├── explain/                Why? cards
│   ├── chat/                   manager command matcher
│   ├── plan/                   dashboard and what-if numbers
│   ├── export/                 plan CSV and rider PDF sheets
│   ├── live/                   live orders, riders, and blocked roads
│   └── learning/               remembered simulated days
├── app/
│   ├── Home.py                 Agent Run, the home page
│   ├── live_controls.py        editors for orders, riders, and roads
│   └── pages/                  one Streamlit page per module
├── data/                       areas, roads, orders, riders, rules, deliveries
├── models/                     saved classifiers after the first train
├── scripts/
│   ├── launch_demo.py          starts Streamlit and the app window
│   └── refresh_roads.py        refresh road kilometres from OSRM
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

## Requirements

- Python **3.12, 3.13, or 3.14**. The project was tested on that range. Check with `python --version` (Windows) or `python3 --version` (macOS or Linux).
- Internet for the first package install, and later for the OpenStreetMap tiles. The algorithms themselves run offline.
- Windows: Google Chrome is preferred. Microsoft Edge also works. If neither is installed, the launcher opens the default browser.
- Optional: [SWI-Prolog 9](https://www.swi-prolog.org/download/stable). Without it, the same vehicle rules run in Python.

On Debian or Ubuntu, `python3 -m venv` also needs the matching venv package, for example `sudo apt install python3.12-venv`.

## Get the code

```bash
git clone https://github.com/fasourav/dhaka-smart-delivery-agent.git
cd dhaka-smart-delivery-agent
```

You can also download the ZIP from GitHub and unpack it. In every later step, stay in the folder that contains `app`, `requirements.txt`, and `start_demo.bat`.

## Setup and run

### One-click launch (Windows)

1. Install Python 3.12 or newer from [python.org](https://www.python.org/downloads/). During setup, tick **Add python.exe to PATH**.
2. Open the project folder and double-click `start_demo.bat`.

**First run.** The launcher looks for Python 3.12+ (`py -3`, then `python`, then `python3`). It creates a virtual environment in `.venv`, upgrades pip, and installs `requirements.txt`. That first install can take a few minutes. Leave the black window open until the app appears.

**Later runs.** If `.venv` already exists and `requirements.txt` has not changed, the launcher skips the install and starts quickly. If `requirements.txt` changed, it installs again.

**Which window opens.** The launcher starts Streamlit, then opens the app in its own Google Chrome window. If Chrome is not installed, it uses Microsoft Edge. If neither browser is found, it opens the default browser and the console says: press Enter in that window to stop Streamlit, or close the window.

**How to stop.** Click **X** on the Chrome or Edge app window. That shuts Streamlit down. The `.venv` folder stays on disk, so the next launch is fast. Closing the console window also stops the demo.

**If Python is missing.** The console stays open with a short message. Install Python 3.12, 3.13, or 3.14, tick **Add python.exe to PATH**, then double-click `start_demo.bat` again.

If port 8501 is already taken, the launcher uses the next free localhost port and prints the address.

You can also start the same windowed demo from an activated virtual environment with `python scripts/launch_demo.py`.

### Windows (manual)

Open PowerShell in the project folder (the one that contains `app` and `requirements.txt`).

```powershell
py -3 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app/Home.py
```

If `py -3` is not found, install Python 3.12, 3.13, or 3.14 from [python.org](https://www.python.org/downloads/) and tick **Add python.exe to PATH**. Then use `python -m venv .venv` instead of `py -3 -m venv .venv`. After a new install, open a **new** PowerShell window so PATH is updated.

Streamlit prints a **Local URL**, usually `http://localhost:8501`. Open that address in your browser. **Agent Run** is the home page. In the left sidebar, the module pages are grouped under **How it works**. Stop the app with Ctrl+C in the PowerShell window.

To leave the virtual environment later, run `deactivate`.

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app/Home.py
```

Open the Local URL that Streamlit prints, usually `http://localhost:8501`. Stop the app with Ctrl+C.

After the virtual environment is active, `python scripts/launch_demo.py` starts Streamlit and, when Chrome is on PATH, opens the same kind of dedicated app window used on Windows. Close that window to stop Streamlit.

### Optional: SWI-Prolog

The vehicle rules in `modules/logic/rules.pl` run in SWI-Prolog when it is installed, and in pure Python when it is not. The answers match either way. The app still runs if Prolog is missing.

1. Install [SWI-Prolog 9](https://www.swi-prolog.org/download/stable) and leave **Add to PATH** ticked.
2. Open a new terminal, activate the virtual environment, and run `swipl --version`.
3. `pyswip` is already in `requirements.txt`. The agent uses Prolog when `swipl` works.
4. To force the Python engine, set `prolog: python` in `config.yaml`.

## How to use the demo

Stay on **Agent Run** for the full pipeline. The four riders in the sample file are Rahim, Karim, Sumi, and Jamal. The rehearsed demo uses six orders and three busy riders; the tours add up to **96.7 km**.

1. Click **Load demo example**. That restores traffic 55, start hour 11, raining, depot Karwan Bazar, the original six orders, the four riders, and open roads.
2. Move **Traffic %** and **Start hour**, tick or clear **Raining**, or change **Depot**. The **Today** cards (total km, predicted on time, urgent orders, riders busy) and the **What if?** table update against the demo baseline. Rain and traffic change delay and late-risk. The tours change when the depot, the orders, the riders, or the roads change. A repeated slider value is cached, so the second visit is instant. The plan rebuilds as you change these controls. **Run agent** is on the page as well.
3. Open **Edit orders, riders & roads**. Changes here rebuild the plan, the map, and the rider sheets.
   - **Orders.** Under **Add an order**, set the id, destination, item, weight, flags, and time slot, then click **Add order**. Under **Edit or delete orders**, change a cell in the table, or click **Delete** next to an order.
   - **Riders.** Under **Turn riders on or off**, clear a checkbox to leave that rider out of the plan, or click **Delete rider**. **Edit rider details** is a table of vehicle, capacity, zones, max items, and shift hours. Under **Add a rider**, fill in the name and the other fields, then click **Add rider**.
   - **Roads.** Choose one or more roads in **Blocked roads**. Closed roads show as dashed red lines. **Unblock all roads** opens every road again. If a closure cuts an area off from the depot, the page names that area and still plans the rest.
4. Click **Load demo example** again when you want the 96.7 km demo back.
5. Open **Watch the agent think** to Step or Play through A* and the growing tour. Open a **Why?** card for one order. Use **Download plan CSV** or **Download rider sheet PDF** for the current plan. **Manager chat** accepts a few typed commands, such as `why is o1 urgent?`.

The left sidebar keeps **Agent Run** at the top. The other pages sit under **How it works**. Most of those pages have **Load demo example**. Game Search uses **Load demo example / new game**. For light or dark colours, open the menu at the top right and choose **Light** or **Dark**.

The OpenStreetMap tiles need the internet. A plain-English tour of every page is in [docs/GUIDE.md](docs/GUIDE.md).

## Tests and experiments

Activate the virtual environment first (`.venv\Scripts\activate` on Windows, `source .venv/bin/activate` on macOS or Linux). Then run:

```bash
python -m pytest -q
python experiments/run_all.py
```

`pytest` checks the current roads (A* 18.5 km versus BFS 26.1 km on Mohammadpur → Bashundhara, three rider tours totalling 96.7 km, CSP backtrack counts, Bayes, fuzzy delay, the three classifiers, re-planning, the chat commands, shifts and max items, the search playback frames, the CSV and PDF exports, the day database, the live order/rider/road helpers, the Windows launcher helpers, and a headless load of every page including Play, Step, and the download buttons). `experiments/run_all.py` writes E1–E8 as CSV files in `results/`. The kilometre and node-count columns stay the same from run to run. The millisecond column can change.

## Troubleshooting

| What you see | What to do |
|---|---|
| `python` or `py` is not recognized, or `start_demo.bat` says Python 3.12+ was not found | Install Python 3.12, 3.13, or 3.14 from [python.org](https://www.python.org/downloads/) and tick **Add python.exe to PATH**. Close the terminal and open a new one. On Windows you can also try `py -3 --version`. |
| `python3 -m venv .venv` fails with `ensurepip is not available` | On Debian or Ubuntu, install the venv package for your Python, for example `sudo apt install python3.12-venv`, then delete `.venv` and create it again. |
| Package installation failed | Read the pip messages in the same window. Check the internet connection, then run `python -m pip install -r requirements.txt` again from the activated virtual environment. |
| `No module named streamlit` or `No module named agent` | Activate `.venv`, and start the command in the project folder (the one that contains `app` and `requirements.txt`). Use `python -m streamlit run app/Home.py`. |
| Port 8501 is already in use | Stop the other Streamlit window with Ctrl+C, or open the Local URL that the new run prints. The one-click launcher already picks the next free port. |
| The browser did not open after the manual `streamlit run` command | Copy the **Local URL** from the terminal (`http://localhost:8501`) into Chrome or Edge. |
| The map is blank | The OpenStreetMap tiles need the internet. The tables and the algorithms still run. |
| You want a fresh install | Stop the app. Delete the `.venv` folder. On Windows, double-click `start_demo.bat` again, or repeat the manual venv and pip steps. On macOS or Linux, repeat the venv and pip steps. |
| `SWI-Prolog is not available` in the agent log | The run is still valid. Install SWI-Prolog 9 and open a new terminal, or leave the Python fallback. |

## Team

Four people. The file each person owns is listed in [docs/TEAM_GUIDE.md](docs/TEAM_GUIDE.md).

| Person | Part | Main files |
|---|---|---|
| Taha | Part 1: Map, Search, Routing & Launching | `modules/graph/`, `modules/search/`, `modules/tsp/`, `modules/routing/`, `modules/viz/`, `scripts/`, `start_demo.bat` |
| Joty | Part 2: Scheduling, Logic, Priority Rules & Live Editing | `modules/csp/`, `modules/logic/`, `modules/expert/`, `modules/explain/`, `modules/live/`, `app/live_controls.py` |
| Hamim | Part 3: Uncertainty, Learning, Utility, Game Search & Chat | `modules/fuzzy/`, `modules/uncertainty/`, `modules/ml/`, `modules/game/`, `modules/learning/`, `modules/plan/`, `modules/chat/`, `agent/utility.py` |
| Fardin | Integration, Main Screen, Re-planning & Testing | `agent/` (except `utility.py`), `app/` (except `live_controls.py`), `modules/replan/`, `modules/export/`, `tests/`, `experiments/run_all.py` |

Shared types live in `agent/models.py`. The contract is written down in [docs/interfaces.md](docs/interfaces.md). If a field must change, update that contract in the same change.

## Data

Road kilometres in `data/roads.csv` are driving distances from the public OSRM demo server on 10 December 2026 (`source` column `osrm_2026-12-10`). They are the route between one landmark per area, rounded to 0.1 km. They are a planning sample for this demo. The straight-line check uses real latitude and longitude, and every road is at least that long, so A* stays admissible. Mohammadpur → Bashundhara is 18.5 km with UCS and A*, and 26.1 km with BFS.

Refresh them with `python scripts/refresh_roads.py`. If the OSRM server cannot be reached, the script writes straight-line km times 1.35 and says so in the `source` column. Then re-run the tests and update any expected kilometres that moved.

The 1,200 delivery rows are synthetic. The recipe is in [docs/GUIDE.md](docs/GUIDE.md) and `modules/ml/simulate_history.py`. The sidebar keeps **Agent Run** as the home page. The module pages, Day and learning, Manager chat, and Compare algorithms are under **How it works**. `data/agent_history.db` is created when you run a simulated day and stays on your machine. Saved classifiers go in `models/` after the first train.
