"""Step 2: remove airports and measure how the network breaks."""
from pathlib import Path
import random
import matplotlib
matplotlib.use("Agg")          # save charts without opening a window
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
MAX_K, SEEDS = 15, 200

def measure(G, removed):
    H = G.copy()
    H.remove_nodes_from(removed)
    giant = max((len(c) for c in nx.connected_components(H)), default=0)
    return (100 * giant / H.number_of_nodes(),   # share of surviving airports
            nx.number_of_isolates(H))            # airports with no route left

def ranking(scores):
    return sorted(scores, key=lambda n: (-scores[n], n))  # ties: A to Z

def simulate(G, max_k=MAX_K, seeds=SEEDS):
    between = nx.betweenness_centrality(G)
    bridges = set(ranking(between)[:10])
    orders = {"degree": ranking(dict(G.degree())),
              "betweenness": ranking(between)}
    rows = []
    for name, order in orders.items():
        for k in range(max_k + 1):
            gcc, iso = measure(G, order[:k])
            rows.append((name, k, gcc, iso, len(bridges & set(order[:k])),
                         ";".join(order[:k])))
    shuffles = [random.Random(s).sample(sorted(G), len(G)) for s in range(seeds)]
    for k in range(max_k + 1):
        res = [measure(G, o[:k]) for o in shuffles]
        lost = [len(bridges & set(o[:k])) for o in shuffles]
        rows.append(("random", k, sum(r[0] for r in res) / seeds,
                     sum(r[1] for r in res) / seeds, sum(lost) / seeds, ""))
    cols = ["strategy", "k_removed", "giant_component_pct",
            "isolated_nodes", "top_bridges_lost", "removed_nodes"]
    return pd.DataFrame(rows, columns=cols).round(2)

def rerouting(G):
    """Who carries more shortest paths once the biggest hub is gone?"""
    hub = ranking(dict(G.degree()))[0]
    before = nx.betweenness_centrality(G)
    H = G.copy()
    H.remove_node(hub)
    after = nx.betweenness_centrality(H)
    df = pd.DataFrame([(n, before[n], after[n], after[n] - before[n]) for n in H],
                      columns=["id", "before", "after", "change"])
    return hub, df.sort_values("change", ascending=False).round(3)

def dependencies(G):
    """Airports with only one route, and the airport they depend on."""
    rows = [(n, next(iter(G[n]))) for n in G if G.degree(n) == 1]
    return pd.DataFrame(rows, columns=["airport", "only_link_to"])

def main():
    edges = pd.read_csv(OUT / "edges.csv")
    G = nx.from_pandas_edgelist(edges, edge_attr="weight")
    curve = simulate(G)
    curve.to_csv(OUT / "attack_curve.csv", index=False)
    hub, load = rerouting(G)
    load.to_csv(OUT / "rerouting_load.csv", index=False)
    dependencies(G).to_csv(OUT / "single_route_airports.csv", index=False)

    (ROOT / "outputs").mkdir(exist_ok=True)
    plt.figure(figsize=(9, 5.5))
    for name, df in curve.groupby("strategy"):
        plt.plot(df.k_removed, df.giant_component_pct, marker="o", label=name)
    plt.xlabel("Airports removed (k)")
    plt.ylabel("Largest connected component (% of surviving airports)")
    plt.title("Targeted attacks vs random disruption")
    plt.ylim(0, 105)
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(ROOT / "outputs" / "fragility_curve.png", dpi=200)

    print(curve[curve.k_removed.isin([1, 3, 5, 10])].iloc[:, :5].to_string(index=False))
    print("\nRemoved hub:", hub)
    print(load.head(5).to_string(index=False))
    print(dependencies(G).only_link_to.value_counts().head())

if __name__ == "__main__":
    main()
