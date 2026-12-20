# Interface contract

These are the function and class names the modules share. Call them. Do not rename them without a team decision.

Shared types are in `agent/models.py`: `Graph`, `Order`, `Rider`, `Conditions`, `SearchResult`, `TourResult`, `CSPResult`, `AgentPlan`.

`Order` has one extra optional field, `zone`, default `None`. The CSP needs a zone even for the abstract demo orders O1–O10, which are not real areas. The controller sets `zone` from the map before scheduling. Leaving it `None` means "no zone constraint".

`Rider` has three extra optional fields: `max_items` (default `None`, no shift-wide cap), `shift_start` (default 0) and `shift_end` (default 24). A slot is legal only when its clock range sits inside that shift. The CSP demo riders leave the defaults, so the old backtrack counts stay the same. `data/riders.csv` sets a real shift and a max of 8, which is above the sample batch.

## M01 `modules/graph/map_graph.py`

```text
load_graph(areas_csv="data/areas.csv", roads_csv="data/roads.csv") -> Graph
straight_km(g, a, b) -> float
neighbors(g, node) -> list[tuple[str, float]]
path_cost(g, path) -> float          # ValueError if an edge is missing
to_networkx(g) -> networkx.Graph
validate_graph(g) -> list[str]       # empty means OK
```

## M02 `modules/search/uninformed.py`

```text
bfs(g, start, goal) -> SearchResult
dfs(g, start, goal) -> SearchResult
ucs(g, start, goal) -> SearchResult
ids(g, start, goal, max_depth=None) -> SearchResult
dls(g, start, goal, limit) -> SearchResult     # extra, used by the IDS idea and the page
SEARCHERS = {"BFS": bfs, "DFS": dfs, "UCS": ucs, "IDS": ids}
```

`SearchResult.found` is false when there is no path. `cost_km` is then infinity and `path` is `[]`. Unknown area names raise `KeyError`.

## M03 `modules/search/informed.py`

```text
greedy_best_first(g, start, goal, heuristic=None) -> SearchResult
astar(g, start, goal, heuristic=None) -> SearchResult
hill_climbing(g, start, goal, heuristic=None) -> SearchResult
check_admissible(g, heuristic=None) -> bool
```

`heuristic` is a function `(node, goal) -> float`. The default is `straight_km`.

## M04 `modules/tsp/`

```text
distance_matrix(g, nodes) -> dict[str, dict[str, float]]
tour_cost(matrix, depot, order) -> float
nearest_neighbour(g, depot, stops) -> TourResult
brute_force(g, depot, stops, limit=8) -> TourResult     # ValueError if too many stops
genetic_algorithm(g, depot, stops, pop_size=60, generations=150,
                  mutation_rate=0.05, tournament_k=3, elite=2, seed=42) -> TourResult
order_crossover(parent1, parent2, rng) -> list
swap_mutation(tour, rate, rng) -> list
```

`TourResult.order` does not repeat the depot. The depot is at both ends of `full_path`. `history` is the best cost after each generation, including generation 0.

## M05 `modules/csp/rider_scheduler.py`

```text
build_domains(orders, riders, slots) -> dict[str, list[tuple[str, int]]]
solve_schedule(orders, riders, slots, use_mrv=True, use_forward_checking=True) -> CSPResult
is_valid_schedule(assignment, orders, riders) -> list[str]
```

`CSPResult.assignment` maps `order_id` to `(rider_id, slot index)`. `None` means no solution. The message says why.

## M06 `modules/logic/prolog_bridge.py`

```text
PrologRules(rules_path="modules/logic/rules.pl", engine=None)
    load_order_facts(orders, depot_km) -> None     # far when km > 8
    vehicle(order_id) -> tuple[str, list[str]]     # "car"|"bike", proof lines
    needs_cold_box(order_id) -> bool
    query(goal) -> list[dict]
    reset_facts() -> None
```

`engine` is `None` / `"auto"` (Prolog if `swipl` works), `"prolog"`, or `"python"`.

## M07 `modules/expert/priority_rules.py`

```text
load_rules(path="data/expert_rules.json") -> list[Rule]
forward_chain(facts, rules, strategy="salience") -> tuple[dict, list[dict]]
prioritise(orders, depot_km, rules) -> list[Order]     # urgent first
```

`strategy` is `salience`, `specificity`, `recency`, or `order`.

## M08 `modules/uncertainty/bayes.py`

```text
posterior_late(params, rain, rush) -> dict     # rain/rush may be None
estimate_params(df, alpha=1.0) -> dict
empirical_late_rate(df, rain, rush) -> float
cf_combine(a, b) -> float
```

The dict from `posterior_late` includes `posterior`, `numerator`, `on_time_term`, `evidence`.

## M09 `modules/fuzzy/delay_fis.py`

```text
DelayFIS(config_path="data/fuzzy_config.json")
    estimate(traffic, hour) -> float               # minutes
    explain(traffic, hour) -> dict
    surface(step=5) -> numpy.ndarray               # rows = traffic, columns = hour
```

## M10 `modules/ml/`

```text
generate_deliveries(n=300, seed=2026, path="data/deliveries.csv") -> DataFrame
build_model(name) -> sklearn Pipeline              # name is "dt", "nb", or "nn"
train_and_evaluate(df, seed=7) -> DataFrame
predict_late_proba(features, model_name="nn") -> float
```

## M11 `modules/game/rival_couriers.py`

```text
new_game(seed=5, n_orders=9, max_plies=30) -> GameState
legal_moves(state, who) -> list[str]
apply_move(state, who, move) -> GameState
evaluate(state) -> float
minimax(state, depth, alpha_beta=True) -> tuple[str, float, int]
```

The root of `minimax` always moves as the AI. `who` is `"me"` or `"ai"`.

## M12 `agent/controller.py` and `agent/utility.py`

```text
DeliveryAgent(graph, config)
    run(orders, riders, slots, conditions, depot="Karwan Bazar") -> AgentPlan
utility(plan, weights) -> float
```

`weights` maps `URGENT`, `HIGH`, `NORMAL`, `LOW`, and `km`.

## Live demo `modules/live/state.py`

```text
clone_orders(orders) -> list[Order]
clone_riders(riders) -> list[Rider]
next_order_id(orders) -> str
graph_with_blocked_roads(graph, blocked) -> Graph
split_reachable_orders(graph, depot, orders) -> tuple[list[Order], list[Order]]
orders_from_rows(rows, areas) -> tuple[list[Order], list[str]]
riders_from_rows(rows) -> tuple[list[Rider], list[str]]
```

`blocked` is a list of `(start, end)` pairs or labels such as `Mohakhali ↔ Banani`. The original graph is not mutated.

## M13 `modules/viz/plots.py`

```text
draw_graph(g, path=None, title="", blocked=None) -> Figure
plot_convergence(history) -> Figure
plot_memberships(fis, inputs=None) -> Figure
plot_confusion(cm, labels, title) -> Figure
```
