# Learning guide

Read this if you are new to the code. You do not need to understand every line before the demo. You do need to be able to say, in your own words, what your module does and show the worked example.

## What the system does

A rider starts at **Karwan Bazar**. Six orders are waiting:

| Order | Goes to | What it is |
|---|---|---|
| o1 | Gulshan 1 | medicine |
| o2 | Uttara | food |
| o3 | Dhanmondi | a document |
| o4 | Old Dhaka | electronics, fragile |
| o5 | Mirpur 10 | a heavy parcel |
| o6 | Bashundhara | food, express, VIP customer |

The agent does not guess. It runs these steps and writes down why.

```
orders + traffic + hour + rain
        |
        v
1. Expert system     priority: URGENT, HIGH, NORMAL or LOW
        |
        v
2. Logic rules       bike or car, and whether a cold box is needed
        |
        v
3. CSP               which rider and which time slot
        |
        v
4. One tour per rider   TSP + A* on that rider's stops only
        |
        v
5. Fuzzy logic       extra minutes because of traffic and the time of day
        |
        v
6. Bayes + neural net    chance the delivery is late
        |
        v
7. Utility U         one score for the whole plan
```

Higher U is better. Delivering an urgent order on time adds a lot. Extra kilometres subtract 0.5 each.

The sample batch uses three riders (Rahim, Karim, Jamal). Their tours add up to **96.7 km**.

## Extra features (how to demo them)

Walk through the program. There is no separate write-up to produce.

**1. Re-planning during the day.** Page **Day and learning**, then **Load demo example**. The timeline is 08:00 plan, 10:30 a new medicine order in Banani, 12:00 rain, 13:15 the Mohakhali–Gulshan 1 road is blocked, 15:00 Rahim goes home. Rain only rescores delay and P(late). A blocked road rebuilds the tours. A missing rider reruns the CSP. The code is `modules/replan/replan.py` and `modules/replan/day.py`.

**2. Learning from the day.** At the bottom of that page the pretend outcomes (a seeded coin-flip at each order's P(late)) are added to the 1,200-row history. The decision tree and Naive Bayes are retrained. The two accuracy numbers are "before this day" and "after". This is still synthetic. File: `modules/learning/history.py`.

**3. Why?** On **Agent Run**, open an order under **Why?**. You see the expert rules, the Prolog lines, the fuzzy rules and their strengths, the Bayes inputs, the neural-net probability, and the CSP constraints. File: `modules/explain/why.py`.

**4. Several riders.** The CSP assigns orders. Then each rider gets their own shortest tour from Karwan Bazar. The table under the decisions lists Rahim, Karim and Jamal with their own kilometres. File: `modules/routing/multi_rider.py`.

**5. Real map.** **Agent Run** and **Map** draw the areas on OpenStreetMap. Each rider's road path is a different colour. File: `modules/viz/real_map.py`. The tiles need the internet when you open the page. The algorithms do not.

**6. Chat.** On **Agent Run** or **Manager chat**, type one of these:

- `add an urgent medicine order to Banani`
- `block road Mohakhali to Gulshan 1`
- `block Mohakhali to Banani`
- `it is raining`
- `why is o1 urgent?`
- `show rider 2 route`

Anything else gets the help text. There is no language model and no API key. File: `modules/chat/parser.py`.

**7. Dashboard and what-if.** On **Agent Run** the four cards at the top are total km, predicted on-time percent, urgent orders, and riders who have stops. The small delta under each card is the change from the demo baseline (traffic 55, 11:00, raining, depot Karwan Bazar). The **What if?** table shows delay, mean P(late), utility, and whether the tours changed. Rain and traffic do not rebuild the tours, so the route usually stays put and only the risk numbers move. A repeated slider value is cached. File: `modules/plan/summary.py`.

**7b. Live orders, riders, and roads.** Under the sliders, open **Edit orders, riders & roads**. Add or delete an order, turn a rider off, or close a road such as Mohakhali ↔ Banani. The plan, the Dhaka map, and the rider sheets rebuild from that live list. Blocked roads are dashed red. If a closure cuts an area off from the depot, the page names the unreachable area and keeps planning the rest. **Load demo example** puts traffic 55, 11:00, rain, Karwan Bazar, the original orders and riders, and open roads back, so the 96.7 km demo stays reproducible. Files: `modules/live/state.py`, `app/live_controls.py`.

**8. Watch the agent think.** On **Informed Search**, under **Watch A***, press **Step** or **Play**. Each step names the node being expanded, the frontier still waiting, the nodes already explored, and `f = g + h`. **Agent Run** has the same player inside **Watch the agent think**, plus a second player that grows the tour one area at a time. The frames come from the search trace, so they are the same every run. File: `modules/search/playback.py`.

**9. Colours and the clickable map.** URGENT is red, HIGH is orange, NORMAL is grey. Bike and car have icons in the tables and on the Why? headers. On the map, the dot uses that priority colour. Click a dot: the popup lists the orders there, the rider, the ETA, and which expert rules fired. Route lines stay one colour per rider.

**10. Downloads.** **Download plan CSV** is one row per order. **Download rider sheet PDF** is one page per rider: stops in order, kilometres, ETA, and the items. Both files are built in Python (`modules/export/sheets.py`). No extra service.

**11. Compare algorithms.** Open **Compare algorithms**. The demo pair is Mohammadpur → Bashundhara (A* 18.5 km, BFS 26.1 km). **Compare every pair** runs all seven searches on every ordered pair of areas and charts the mean expansions and how often each one matches UCS.

**12. Shifts and max items.** Each rider in `data/riders.csv` has a per-slot capacity, a maximum number of items for the whole shift, and a shift start and end (hours). The CSP refuses a slot outside the shift and refuses another item past the maximum. When that makes the batch impossible, the message says so (off shift, or "riders can carry N items"). The sample riders can take 8 items from 08:00 to 18:00, which is enough for the six demo orders, so the 96.7 km plan does not change. The CSP practice riders in the tests still use the old unlimited defaults, so the backtrack counts stay 522 and 0.

**13. Days are remembered.** **Day and learning** writes each simulated day into `data/agent_history.db` (created automatically, not committed). Close the app, open it again, and the table is still there. **Reset history** deletes the rows.

**14. Light and dark.** The colours live in `.streamlit/config.toml`. Use the menu at the top right, then Settings, then Theme. Both themes set a background and a text colour so the page stays readable.

Open the app, stay on **Agent Run**, and read the bullets under "Why the agent decided this". That list is this pipeline.

## How a page is allowed to call the code

Streamlit pages live in `app/`. They only call functions. The algorithms live in `modules/` and must not import Streamlit. That split is why `python -m pytest` can test the AI without opening a browser.

Shared nouns (`Order`, `Rider`, `Graph`, `SearchResult`, ...) are in `agent/models.py`. If two modules need to pass an order around, they use that class, not a private dict with different key names.

## The map, before any algorithm

File: `modules/graph/map_graph.py`, function `load_graph`.

Dhaka is 20 dots and 34 lines. `data/areas.csv` holds a rough position in kilometres (x = east, y = south of Uttara). `data/roads.csv` holds the length of each line.

Zones, used later by the rider scheduler:

- y < 11 → North (Uttara, Banani, ...)
- 11 ≤ y < 16 → Central (Tejgaon, Karwan Bazar, ...)
- y ≥ 16 → South (Motijheel, Old Dhaka, ...)

**Straight-line distance** between two areas is just Pythagoras:

```
h = sqrt( (x1 - x2)^2 + (y1 - y2)^2 )
```

Mohammadpur (2.5, 14) to Bashundhara (12, 8):

```
dx = 9.5, dy = -6
The hint used by A* is now the real straight-line distance (haversine) between the landmarks, about **8.57 km** from Mohammadpur to Bashundhara. The old planning grid (x, y) is only for the small sketch.
```

Every road was drawn a bit longer than this straight line (a winding factor, then rounded up to 0.1 km). So the hint h never says "the goal is closer than it really is". That is why A* is allowed to trust it.

See it: page **Dhaka Area Map**. The green success line means `validate_graph` found no problem.

Function: `straight_km(graph, "Mohammadpur", "Bashundhara")`.

## M02 Uninformed search

File: `modules/search/uninformed.py`. The shared loop is `modules/search/_engine.py` so BFS, DFS and UCS cannot drift apart.

Picture a to-do list called the **frontier**.

1. Put the start area on the frontier.
2. Take one area off.
3. If it is the goal, stop and rebuild the path from the parent pointers.
4. Otherwise put its neighbours on the frontier, skipping ones you have finished.
5. Repeat.

The algorithms differ only in **which area you take off next**.

| Name | Take off... | What you get | Mohammadpur → Bashundhara |
|---|---|---|---|
| `bfs` | the oldest area | fewest roads | via Mirpur 10 and Airport, **26.1 km**, 14 areas expanded |
| `dfs` | the newest area | some path, often long | a long wander, **37.5 km**, 9 expanded |
| `ucs` | the cheapest path so far | fewest kilometres | via Mirpur 10, Banani and Gulshan 2, **18.5 km**, 19 expanded |
| `dls` | like DFS, but stop at a depth | a path only if it is shallow enough | limit 2 fails, limit 3 finds the BFS path |
| `ids` | DLS with limit 0, then 1, then 2, ... | fewest roads, little memory | same 26.1 km path as BFS, 17 expanded |

"Expanded" means: taken off the frontier and checked. An old, worse copy of an area still sitting on the list is skipped and not counted. Neighbours are always tried in alphabetical order, so the result does not change between computers.

UCS is Dijkstra's algorithm. The test checks it against NetworkX on all 380 ordered pairs of different areas.

See it: page **Uninformed Search**. Load the demo (Mohammadpur → Bashundhara) and switch the algorithm. The table under the map compares them.

## M03 Informed search

File: `modules/search/informed.py`.

Now each area also has a hint `h` = straight-line km to the goal.

- **Greedy** (`greedy_best_first`): always expand the area that *looks* closest to the goal. On Mohammadpur → Bashundhara, with these driving distances, greedy happens to find the same **18.5 km** road as A* (5 areas expanded). It is not always that lucky. Karwan Bazar → Mirpur 10: A* is **8.4 km** via Farmgate (4 expansions). Greedy goes the long way through Tejgaon and Banani, **20.2 km**.
- **A\*** (`astar`): expand the area with the smallest `f = g + h`. `g` is kilometres already travelled. `h` is the straight-line km and never longer than the road, so A* matches UCS. Mohammadpur → Bashundhara is **18.5 km** (Mirpur 10, Banani, Gulshan 2) and A* expands **10** areas instead of UCS's 19.

The goal is the last area expanded. Areas such as Farmgate are expanded and then left behind when a better road appears. That is normal.

**Hill climbing** (`hill_climbing`) only steps to a neighbour that looks closer to the goal. On Mohammadpur → Bashundhara it also reaches the 18.5 km road. On other pairs it can stop before the goal. Say that in the demo: hill climbing is not a shortest-path algorithm.

`check_admissible(graph)` returns true when h is never larger than the real shortest path, for every pair. The test also checks the triangle inequality on every road (consistency). Do not skip that test after you edit distances.

See it: page **Informed Search**.

## M04 Several stops (TSP)

Files: `modules/tsp/nearest_neighbour.py`, `brute_force.py`, `ga.py`.

One rider, many stops, back to the depot. The distance between two stops is the **shortest road path** (A* / Dijkstra), not the straight line. That table is `distance_matrix`.

Demo stops, depot Karwan Bazar: Gulshan 1, Uttara, Dhanmondi, Old Dhaka, Mirpur 10, Bashundhara.

- **Nearest neighbour** (`nearest_neighbour`): from where you are, go to the closest stop you have not visited. Tie → the stop that appears first in the list. One vehicle doing all six stops: depot → Dhanmondi → Old Dhaka → Gulshan 1 → Bashundhara → Mirpur 10 → Uttara → depot = **86.4 km**.
- **Brute force** (`brute_force`): try all 6! = 720 orders. Keep the cheapest. Result: **74.2 km**, Dhanmondi → Old Dhaka → Gulshan 1 → Bashundhara → Uttara → Mirpur 10 (or the reverse). More than 8 stops raises `ValueError` on purpose, so a click cannot freeze the laptop. The agent does not use this one shared tour. It runs brute force separately for each rider's stops. Those three tours add up to 96.7 km.
- **Genetic algorithm** (`genetic_algorithm`, seed 42):
  1. Make 60 random orders (the population).
  2. Score each by tour length. Shorter is better.
  3. Copy the best 2 unchanged (elitism).
  4. Pick parents with a tournament of 3.
  5. **Order crossover**: copy a slice of parent 1 into the child, then fill the gaps with parent 2's genes, skipping duplicates. The child is always a real order, never "visit Uttara twice".
  6. **Swap mutation**: with probability 0.05 at each position, swap it with a random position.
  7. Repeat for 150 generations.

  With seed 42 the best cost on the six-stop example is already **74.2 km** (the same as brute force). The history list never goes up, because the best tour is kept.

Tiny crossover example (not city names, just the digits from the plan). Parents `[1 2 3 4 5 6 7 8]` and `[8 6 4 2 7 5 3 1]`, cut at positions 3 to 5 (1-based). Child = `[2 7 3 4 5 1 8 6]`.

See it: page **TSP GA**. The line chart is `history`.

## M05 Rider time slots (CSP)

File: `modules/csp/rider_scheduler.py`, function `solve_schedule`.

This is a different problem from the route. Each **order** is a variable. Each **(rider, slot)** pair is a possible value.

Slots: 0 = 10:00–12:00, 1 = 12:00–14:00, 2 = 14:00–16:00, 3 = 16:00–18:00.

Rules checked before search (they only delete illegal values):

- the slot is inside the order's window
- the rider covers the order's zone
- if the order needs a car, the rider has a car

Rule checked during search:

- a rider's capacity in that slot is not exceeded

**Backtracking**: assign an order, and if you get stuck, undo the assignment and try the next value. Each undo counts as one backtrack.

**MRV**: among orders not yet assigned, pick the one with the fewest values left. Tie → the earlier order in the list.

**Forward checking**: after an assignment, if that (rider, slot) is now full, delete it from every other order. If some order has nothing left, undo immediately.

Demo riders (this is the CSP page, not the four dashboard riders):

- Rahim, bike, capacity 1, North and Central
- Karim, car, capacity 2, Central and South
- Sumi, bike, capacity 1, North and South

Ten orders O1–O10. Backtracks:

| Setting | Backtracks |
|---|---|
| plain | 522 |
| MRV only | 0 |
| forward checking only | 77 |
| both | 0 |

All four either solve it or all four say no. The both-on solution is in the test `test_default_instance_backtracks` (O3 is Rahim at 10:00, and so on).

Impossible example: add O11 and O12, both North, only the 10:00 slot. Only Rahim and Sumi cover North, each with capacity 1, but four orders need that slot. MRV + forward checking proves "no solution" in 4 backtracks. Plain search needs 3,678.

See it: page **CSP**. Press **Load impossible example**.

## M06 Logic (Prolog)

Files: `modules/logic/rules.pl` (the rules), `prolog_bridge.py` (asks Prolog), `fallback_rules.py` (the same questions in Python).

Read a rule out loud:

```
needsCar(X) :- fragile(X), far(X).
```

"For every order X, if X is fragile and X is far, then X needs a car."

The other rules:

- heavy → car
- bulky → car
- perishable and far → cold box
- an order that does **not** need a car → bike
- a rider with a car can carry a car-order
- any rider can carry an order that does not need a car

`far` means **strictly more than 8 km** from the depot. Old Dhaka is exactly 8.0 km from Karwan Bazar, so fragile order o4 does **not** need a car. That boundary is a test. Do not write `>=`.

`not` here means "we failed to prove it", not "we proved it is false". If the knowledge base is missing a fact, the bike rule can fire. Say that when someone asks. It is called negation as failure.

Sample question `canCarry(R, o1)`: only **karim**, because o1 is fragile and far, so it needs a car, and only karim `hasCar`.

The agent calls `PrologRules.vehicle(order_id)` and `needs_cold_box`. If `swipl` is not installed, `engine_name` is `"python"` and the log says fallback. The answers are the same. `reset_facts()` runs before every batch so o1 from the logic demo cannot leak into the next run.

See it: page **First-Order Logic**. The proof trace is the Python engine, so you can edit the text box. The agent itself uses SWI-Prolog when it is installed.

## M07 Expert system

File: `modules/expert/priority_rules.py`. Rules: `data/expert_rules.json`.

Forward chaining:

1. Look at the facts you have (type, distance, express, vip, fragile).
2. Find every rule whose IF part is true and that has not fired yet.
3. If several match, pick one (conflict resolution).
4. Write the THEN facts. Repeat until nothing new can fire.

A priority rule also says "priority is not set yet", so the first one to fire wins. A rule fires at most once.

The demo that shows why the strategy matters. Facts: type = food, distance = 12.

- **Salience** (highest importance first): fire "food is perishable" (R2), then "12 km is far" (R3), then "perishable and far → HIGH" (R4). Priority **HIGH**.
- **Specificity** (more conditions first): after R2, the rule "perishable → NORMAL" has more conditions than "distance > 8", so it fires and sets NORMAL **before** "far" exists. Priority **NORMAL**. Then R3 still adds `far`, but the priority is already set.

Same 11 rules. Different strategy. Different answer. That is the sentence for the demo.

Other quick cases, salience:

| Facts | Priority | Rules that fire |
|---|---|---|
| medicine, 3 km | URGENT | R1 |
| food, 4 km | NORMAL | R2, R7 |
| food, 4 km, express and VIP | HIGH | R5, R2 |
| parcel, 6 km | LOW | R9 |
| parcel, 6 km, express | HIGH | R6 |
| document, 9 km | NORMAL | R3, R8 |
| electronics, 10 km, fragile | NORMAL | R3, R10, R11 |

Dashboard orders, salience, distances from Karwan Bazar: o1 URGENT (medicine), o2 HIGH (food and far), o3 NORMAL (document), o4 NORMAL (fragile but not far), o5 LOW (plain parcel), o6 HIGH (express and VIP).

See it: page **Expert System**. Change the strategy dropdown and watch the trace table.

## M08 Bayes

File: `modules/uncertainty/bayes.py`, function `posterior_late`.

Start with P(late) = 0.30. You then see evidence. Assume rain and rush hour are independent once you know whether the delivery is late (say this assumption out loud; it is the naive Bayes assumption, and it may be wrong on real data).

```
P(late | rain, rush) = 0.60 * 0.70 * 0.30 / (0.126 + 0.042) = 0.126 / 0.168 = 0.75
```

The 0.042 is the on-time case: 0.20 * 0.30 * 0.70.

| Evidence | P(late) |
|---|---|
| rain and rush | 0.7500 |
| rain, not rush | 0.3553 |
| no rain, rush | 0.3333 |
| neither | 0.0841 |
| rain only, rush unknown | 0.5625 |

Hour 11 is **not** rush hour in this project. Rush is 7–10 and 16–20. The dashboard sample is 11:00 and raining, so Bayes uses "rain, not rush" ≈ 0.355, not 0.75. The 0.75 number is the uncertainty page with both switches on yes.

Certainty factors are the second box on that page. Two positive confidences 0.6 and 0.5 combine as `0.6 + 0.5 * (1 - 0.6) = 0.8`.

See it: page **Uncertainty**.

## M09 Fuzzy delay

File: `modules/fuzzy/delay_fis.py`, class `DelayFIS`. The shapes are in `data/fuzzy_config.json`.

Words instead of a single cut-off. Traffic 40%:

- low = 0 (the "low" trapezoid has already fallen to 0 at 40)
- medium = (40 - 30) / 20 = 0.5
- high = 0

Hour 8:00 is halfway up the morning rush triangle (7, 9, 11), so rush = 0.5, night = 0, normal = 1 - 0.5 = 0.5.

Two rules fire, each with strength min(0.5, 0.5) = 0.5:

- medium traffic AND normal time → medium delay
- medium traffic AND rush → long delay

Clip those two output shapes at 0.5, stack them with max, and take the centre of gravity on a 0.1-minute grid. The delay is **about 36.7 minutes** (the grid gives 36.68; the plan rounds to 36.7).

Other checks the tests lock in (±0.1 min):

| Traffic | Hour | Minutes |
|---|---|---|
| 55 | 11:00 | 22.4 |
| 70 | 18:30 | 46.8 |
| 85 | 09:00 | 48.3 |
| 20 | 03:00 | 5.4 |
| 50 | 13:00 | 22.3 |

The output stays between 0 and 60. A small dip (under 1 minute) can appear when traffic rises, because two clipped shapes overlap. That is a known Mamdani effect. Mention it if someone asks why the curve is not perfectly smooth. Do not "fix" it by changing the grid unless you also change the plan's table.

See it: page **Fuzzy Logic**. The red line on the delay chart is the centroid.

## M10 Machine learning

Files: `modules/ml/simulate_history.py`, `train.py`, `predict.py`.

1,200 fake deliveries, seed 2026. Distance is the real shortest-road km from Karwan Bazar to a random area. The other columns are traffic, weather, hour, rush, priority, vehicle, and the label `late`. The exact formula is at the top of `simulate_history.py`. It is not company data.

321 of the 1,200 rows are late (about 27%). The first row is Mohakhali, 9.2 km, traffic 31, rain, hour 14, on time.

Split: shuffle with seed 7, 80% train and 20% test (960 and 240 rows).

| Model | Test accuracy | Confusion TP / FN / FP / TN |
|---|---|---|
| Decision tree, depth 4, Gini | 80.0% | 28 / 33 / 15 / 164 |
| Naive Bayes | 85.8% | 33 / 28 / 6 / 173 |
| Neural net 6 → 8 tanh → 1 sigmoid, 300 epochs, learning rate 0.1 | 84.6% | 45 / 16 / 21 / 158 |
| Always guess "on time" | 74.6% | |

Recall for "late" matters: missing a late delivery (false negative) is worse than a false alarm. Accuracy alone hides that. The tree's recall is 28 / (28+33).

The net's inputs are divided by 20, 100, 2, 24, 1, 1 so they are near 0–1 before `tanh`.

`predict_late_proba(features)` returns a number in 0..1. A long stormy rush-hour trip scores higher than a short clear trip at 03:00.

See it: page **Machine Learning**. The three blue grids are the confusion matrices.

## M11 The game

File: `modules/game/rival_couriers.py`.

7×7 grid. You start at the top-left (0, 0). The AI starts at the bottom-right (6, 6). y grows downward, so from (0, 0) you can go Down or Right, not Up. Nine orders, values 1–5, placed with seed 5. The list is in the test `EXPECTED_ORDERS`. 30 moves total. You move first in a game. The search function is called when it is the AI's turn.

Minimax assumes you play your best and picks the AI move with the best worst-case score. Alpha-beta skips a branch when it cannot beat a score already found. Same move order (Up, Down, Left, Right), so both searches are comparable.

On the seed-5 board, AI to move at the start:

| Depth | Move | Value | Nodes, no pruning | Nodes, alpha-beta |
|---|---|---|---|---|
| 2 | Left | -30.0 | 7 | 7 |
| 4 | Up | -32.4 | 55 | 46 |
| 6 | Up | -21.4 | 487 | 245 |

Negative means the human is ahead in that look-ahead. The move is still the AI's best try. Depth 6 cuts the work about in half and does not change the move.

See it: page **Game Search**. The button "Ask the AI..." prints that table. Then play with the move buttons. Depth 4 is a good live setting. Depth 6 is still fine, it is only a few hundred positions.

## M12 The controller

File: `agent/controller.py`, class `DeliveryAgent`, method `run`. Score: `agent/utility.py`.

`run` calls the modules in the order at the top of this guide. It does not reimplement them.

Details that are easy to get wrong:

- Stop order for the TSP follows the **order of the rows in the file**, not the priority sort. The sort is only for the table you show.
- `far` uses distance rounded to 0.1 km. Old Dhaka stays 8.0, not "a tiny bit over 8".
- ETA for a stop ≈ (kilometres along the tour ÷ 20 km/h) × 60, plus a share of the fuzzy delay. The share is (km so far / total km) × delay.
- Bayes is the same number for every order (it only sees rain and rush). The neural net also sees that order's distance and whether the priority is high.
- U averages the two probabilities when both exist.
- If the CSP cannot place everyone, `schedule.assignment` is `None` and the run still returns. It does not crash.
- A copy of the plan is written to `results/run_YYYYMMDD_HHMMSS.json`.

See it: page **Agent Run**. For the sample, three rider tours add up to 96.7 km, o1 is urgent, o5 is a car, o2 and o6 need a cold box.

## M13 The screens

`app/Home.py` is the front page (Agent Run) and the sidebar. The module pages live in `app/pages/` and appear together under the sidebar heading **How it works**. `app/common.py` loads the CSVs once. `modules/viz/plots.py` draws the map, the GA curve, the fuzzy sets, and a confusion matrix.

If you are tempted to paste a search loop into a page, don't. Call the function in `modules/` and add a test.

## How to present it

1. Start the app **before** you walk to the front. Open Agent Run and check that the rider tours add up to 96.7 km.
2. Use **Load demo example** on each page. Do not type during the talk.
3. Follow the times in `docs/TEAM_GUIDE.md`. If you are over 6 minutes 30, skip hill climbing and the game buttons, and keep the depth-6 node table.
4. Three numbers to leave on the slide: **A\* 18.5 km vs BFS 26.1 km**, **one shared tour 74.2 km vs nearest neighbour 86.4 km**, **CSP 522 vs 0 backtracks**. Also say the live agent splits the six orders across three riders (96.7 km).
5. One limitation: the 1,200 delivery rows are synthetic, and the map tiles need the internet. The road kilometres are OSRM driving distances between the landmarks, rounded to 0.1 km. They are not a surveyed company network.
6. Each person answers questions only on their modules. If you do not know, say which file the answer is in and offer to open the test.

Backup: the HTML file `docs/ui_prototype/index.html` runs with no Python. It still uses the original planning kilometres (A* 18.0 km, one tour 67.9 km, 300-row history). This Python app uses the OSRM distances and the 1,200-row history, so its numbers are the ones in the tables above. Screenshots of this app are in `docs/screenshots/`.

## How to change the data

**Orders.** Edit `data/orders.csv`. Booleans are `true` or `false`. `window_start` and `window_end` are slot indexes 0–3, and start must be ≤ end. Restart Streamlit (or just save; the cache may need a browser refresh).

**Riders.** Edit `data/riders.csv`. Zones are separated by semicolons: `North;Central`. The CSP **page** uses the three riders inside `demo_riders()`, not this file. The Agent Run page uses this file (four riders).

**Rules.** Edit `data/expert_rules.json` or `modules/logic/rules.pl`. Keep both files telling the same story. Then run `python -m pytest tests/test_expert.py tests/test_logic.py -q`.

**Real distances.** This is the Week-1 task in the plan.

1. Pick the landmark for each area listed in `data/README.md`. Use the same landmark every time.
2. For each row already in `data/roads.csv`, ask Google Maps for the driving kilometres. Do not add a road that is not a direct neighbour unless the whole group agrees.
3. Replace `km`. Set `source` to `google_maps_2026-12-16` (use the real date).
4. Run `python -m pytest tests/test_graph.py -q`.
5. If a road is now **shorter** than the straight line, A* can return a route that is not shortest. Move the landmark or raise the kilometres until `validate_graph` is happy.
6. The tests that expect 18.5 km and 96.7 km will fail after you change distances. Update those expected numbers from the new pytest output, and update this guide in the same change.
7. Change the HTML prototype's road list in the same commit if you still show that file.

**Utility weights.** `config.yaml`, under `utility`. Raising `km_weight` by 0.3 lowers U by exactly `0.3 * total_km`. The test checks that.

**Randomness.** GA seed, ML seed and the game seed are in `config.yaml` and in the function arguments. Do not call `random.random()` with no seed inside an algorithm. Two runs of the same button must match, or the results table cannot be reproduced.

## Common errors and fixes

| What you see | What it usually means | Fix |
|---|---|---|
| `python` is not recognized | The installer did not add Python to PATH | Use `py -3` or reinstall Python 3.12+ and tick "Add to PATH". Open a new PowerShell |
| `No module named streamlit` | The venv is not active, or pip installed into another Python | `.\.venv\Scripts\activate`, then `python -m pip install -r requirements.txt`. Run `python -m streamlit`, not a bare `streamlit`, if the Scripts folder is not on PATH |
| `No module named agent` | The command was not started in the project folder | `cd` to the folder that contains `app` and `agent`, then run again |
| Browser opens but the page is blank or spins | An exception in a page | Read the PowerShell window. The traceback names the file |
| `SWI-Prolog is not available` in the agent log | `swipl` is not on PATH | The run is still valid. Install SWI-Prolog 9, restart the terminal, or leave the fallback |
| `pyswip` import error | Prolog libraries were not found | Same as above. Set `prolog: python` in `config.yaml` |
| Test says 18.5 but you got another cost | `roads.csv` changed | Run `python scripts/refresh_roads.py` only if you mean to, then update the tests from the new output |
| `ValueError: Brute force refuses more than 8 stops` | The TSP page or a script asked for an exact tour of 9+ stops | Use the genetic algorithm. The agent does this by itself when there are more than 8 distinct areas |
| CSP says no solution | The windows, zones and car flags have no legal assignment | Read the message. It names the order whose domain is empty. Add a rider, widen a window, or turn off "car" if the order is not actually car-only |
| Expert system gives NORMAL for far food | Strategy is specificity or recency | Switch to salience, or explain the difference. It is not a bug |
| Fuzzy delay is 36.68 not 36.7 | The 0.1-minute grid | The tests allow ±0.1 minute. Say "about 36.7" in the demo |
| ML accuracy is not 78.3 / 88.3 | The generator seed, the split, or the model code changed | Seed 2026, split seed 7, and the learners in `train.py`. Do not swap in `sklearn`'s `MLPClassifier` and expect the same cells |
| Two team members edited `models.py` | A merge conflict on the shared types | Stop. Agree the fields, then one person commits |
| `results/` is full of old JSON | Every agent run saves a file | Delete old `run_*.json`. They are gitignored |
| The map looks upside down | y in the CSV is "south", the plot flips it | North is up in the figure. Uttara should be near the top |

## A 10-minute way to learn your own module

1. Run the one test file for your module, for example `python -m pytest tests/test_search.py -q`.
2. Open the test. The numbers in `assert` are the demo.
3. Open the function the test calls. Read the comments at the top of the loop, not every helper.
4. Open the matching Streamlit page and click Load demo example until the screen matches the assert.
5. Change one input (the goal area, the strategy, the depth). Predict what will change. Then look.

If the prediction was wrong, that is the part to re-read.
