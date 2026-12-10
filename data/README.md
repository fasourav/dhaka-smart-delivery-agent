# Data files

`areas.csv` has a landmark latitude and longitude for each of the 20 areas.
`roads.csv` holds the driving kilometres between neighbouring landmarks.
The values shipped here come from the public OSRM demo server on 10 December 2026
(`python scripts/refresh_roads.py`). If that server is down, the script uses
straight-line km times 1.35 and writes that in the `source` column.

Every road is at least as long as the haversine straight line, so the A* hint
does not overestimate.

## How to refresh or replace the kilometres

1. Run `python scripts/refresh_roads.py`, or type new values into `roads.csv`.
2. Keep the same neighbour pairs unless the whole group agrees to edit the graph.
3. Run `python -m pytest tests/test_graph.py -q`.
   `validate_graph` must return no problems. If a distance is shorter than the
   straight line, move the landmark or raise the kilometres.
4. Search and tour tests that lock a kilometre value will fail. Update them
   from the new pytest output, and update `docs/GUIDE.md` in the same change.

## Suggested landmarks (one fixed point per area)

| Area | Landmark to search |
|---|---|
| Uttara | Uttara Sector 7 |
| Airport | Hazrat Shahjalal International Airport |
| Bashundhara | Jamuna Future Park |
| Mirpur 10 | Mirpur 10 roundabout |
| Banani | Banani Road 11 |
| Gulshan 2 | Gulshan 2 circle |
| Gulshan 1 | Gulshan 1 circle |
| Badda | Badda Link Road |
| Mohakhali | Mohakhali bus terminal |
| Tejgaon | Tejgaon Industrial Area |
| Rampura | Rampura Bridge |
| Farmgate | Farmgate intersection |
| Mohammadpur | Mohammadpur Bus Stand |
| Karwan Bazar | Karwan Bazar (the depot) |
| Malibagh | Malibagh Rail Gate |
| Dhanmondi | Dhanmondi 27 |
| Khilgaon | Khilgaon Rail Gate |
| Shahbag | Shahbag intersection |
| Motijheel | Motijheel Shapla Chattar |
| Old Dhaka | Sadarghat |

Zones used by the rider scheduler: North if `y_km < 11`, Central if
`11 <= y_km < 16`, South if `y_km >= 16`.
