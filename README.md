# Route Fragility & Chokepoint Analysis (India domestic flights)
 
Which airports are single points of failure, and how much worse are targeted
hub removals than random disruptions?
 
![Network](outputs/gephi_hero_network.png)
![Fragility curve](outputs/fragility_curve.png)
 
## Key findings (data downloaded 23 December 2026)
| Metric | Result |
|---|---|
| Network | 124 airports, 608 routes |
| Connected after removing top 3 / random 3 | 90.9% / 99.8% |
| Connected after removing top 5 / random 5 | 87.4% / 99.7% |
| Connected after removing top 10 / random 10 | 59.7% / 99.2% |
| Airports with only one route | 12 |
 
Percentages are shares of surviving airports. Targeted = ranked by degree.
Random = average of 200 runs.
 
## Method
Flatten the JSON, drop routes with no carrier and self-loops, merge into
undirected edges (99.8% of routes are reciprocal), weight = distinct airlines.
Compare degree, betweenness and random removal. Logic checked on a synthetic
hub-and-spoke graph.
 
## Run it
    pip install -r requirements.txt
    python src/build_graph.py
    python src/simulate_fragility.py
    python src/synthetic_test.py
    python src/spot_check.py
 
## Before vs after
![Chokepoints](outputs/gephi_chokepoint_highlight.png)
![After removal](outputs/gephi_after_removal.png)
 
## Limitations
One snapshot. Static edges ignore capacity, frequency, weather and slots.
Attack order is static. The source file updates weekly, so results can change.
 
## Data
Routes: https://github.com/Jonty/airline-route-data (no licence or original
source stated on the page at time of use). Raw file not redistributed here.
 
Tools: Python, pandas, NetworkX, Matplotlib, Gephi, Visual Studio Code
