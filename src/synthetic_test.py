"""Sanity check: a fake hub-and-spoke network with answers known in advance."""
import networkx as nx
import pandas as pd
from simulate_fragility import ROOT, measure

G = nx.Graph([("H1", "H2"), ("H2", "H3"), ("H1", "H3")])   # 3 linked hubs
for hub in ["H1", "H2", "H3"]:
    G.add_edges_from((hub, f"{hub}_S{i}") for i in range(10))  # 10 spokes each

gcc, iso = measure(G, ["H1"])
assert (round(gcc, 2), iso) == (68.75, 10)   # 22 of 32 stay together
gcc, iso = measure(G, ["H1", "H2", "H3"])
assert (round(gcc, 2), iso) == (3.33, 30)    # every spoke is stranded
gcc, iso = measure(G, ["H1_S0"])
assert (gcc, iso) == (100.0, 0)              # losing a spoke changes nothing

out = ROOT / "data" / "synthetic"
out.mkdir(parents=True, exist_ok=True)
pd.DataFrame(G.edges, columns=["source", "target"]).to_csv(
    out / "synthetic_edges.csv", index=False)
print("All synthetic tests passed")
