"""Step 1: clean recent route data and build the route network."""
from pathlib import Path
import json
import urllib.request
import networkx as nx
import pandas as pd

COUNTRY = "India"   # a country name, or None for the global top airports
TOP_N = 150         # only used when COUNTRY is None
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
URL = ("https://raw.githubusercontent.com/Jonty/airline-route-data/"
       "main/airline_routes.json")

def load_recent():
    """Turn the weekly JSON file into an airports table and a routes table."""
    path = RAW / "airline_routes.json"
    if not path.exists():                       # download only once
        RAW.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL, path)
    data = json.loads(path.read_text(encoding="utf-8"))
    airports = pd.DataFrame([
        {"id": code, "name": a["name"], "city": a["city_name"],
         "country": a["country"], "lat": a["latitude"], "lon": a["longitude"]}
        for code, a in data.items()])
    routes = pd.DataFrame([
        {"airline": c["iata"] or c["name"], "source": code, "target": r["iata"]}
        for code, a in data.items() for r in a["routes"] for c in r["carriers"]])
    return airports, routes

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    airports, routes = load_recent()

    # Cleaning
    airports = airports.replace("", pd.NA).dropna(subset=["id"])
    routes = routes.replace("", pd.NA).dropna()      # null codes
    routes = routes[routes.source != routes.target]  # self-loops
    if COUNTRY:
        local = set(airports.loc[airports.country == COUNTRY, "id"])
    else:                                            # busiest airports worldwide
        partners = routes.groupby("source").target.nunique()
        local = set(partners.sort_values(ascending=False).head(TOP_N).index)
    routes = routes[routes.source.isin(local) & routes.target.isin(local)].copy()

    # Direction check: share of routes that also exist in reverse
    pairs = set(zip(routes.source, routes.target))
    reciprocity = sum((t, s) in pairs for s, t in pairs) / len(pairs)

    # A->B and B->A become one undirected pair
    routes[["source", "target"]] = [sorted(p) for p in
                                    zip(routes.source, routes.target)]
    edges = (routes.groupby(["source", "target"])["airline"]
                   .nunique().reset_index(name="weight"))

    G = nx.from_pandas_edgelist(edges, edge_attr="weight")
    giant = max(nx.connected_components(G), key=len)
    share = len(giant) / G.number_of_nodes()
    G = G.subgraph(giant).copy()
    edges = edges[edges.source.isin(giant) & edges.target.isin(giant)]

    nodes = airports[airports.id.isin(giant)].copy()
    nodes["label"] = nodes["city"].fillna(nodes["name"])
    nodes.loc[nodes.id == "NMI", "label"] = "Navi Mumbai"   # two Mumbai airports
    nodes = nodes[["id", "label", "country", "lat", "lon"]].sort_values("id")
    nodes.to_csv(OUT / "nodes.csv", index=False)
    edges.to_csv(OUT / "edges.csv", index=False)

    # Baseline metrics
    degree = dict(G.degree())
    between = nx.betweenness_centrality(G)
    cent = pd.DataFrame({"degree": degree, "betweenness": between})
    summary = {
        "nodes": G.number_of_nodes(),
        "edges": G.number_of_edges(),
        "reciprocity_before_merge": round(reciprocity, 3),
        "giant_component_share": round(share, 3),
        "density": round(nx.density(G), 3),
        "avg_path_length": round(nx.average_shortest_path_length(G), 2),
        "diameter": nx.diameter(G),
        "avg_clustering": round(nx.average_clustering(G), 3),
        "pearson_degree_betweenness": round(cent.corr().iloc[0, 1], 3),
        "spearman_degree_betweenness": round(cent.rank().corr().iloc[0, 1], 3),
        "single_route_airports": sum(d == 1 for d in degree.values()),
        "bridge_routes": len(list(nx.bridges(G))),
    }
    pd.DataFrame(summary.items(), columns=["metric", "value"]).to_csv(
        OUT / "metrics_summary.csv", index=False)

    # Files for Gephi (column names Gephi recognises)
    top3 = sorted(degree, key=lambda n: (-degree[n], n))[:3]
    g_nodes = nodes.rename(columns={"id": "Id", "label": "Label"})
    g_nodes["degree_nx"] = g_nodes.Id.map(degree)
    g_nodes["betweenness_nx"] = g_nodes.Id.map(between).round(4)
    g_nodes["City"] = g_nodes["Label"]      # full list of names
    hubs = sorted(between, key=lambda n: (-between[n], n))[:8]
    g_nodes.loc[~g_nodes.Id.isin(hubs), "Label"] = ""   # label top 8 only
    g_nodes["chokepoint"] = g_nodes.Id.isin(top3).map({True: "yes", False: "no"})
    g_nodes.to_csv(OUT / "nodes_for_gephi.csv", index=False)
    g_edges = edges.rename(columns={"source": "Source", "target": "Target",
                                    "weight": "Weight"})
    g_edges["Type"] = "Undirected"
    g_edges.to_csv(OUT / "edges_for_gephi.csv", index=False)
    for n in G.nodes:
        G.nodes[n]["label"] = str(nodes.set_index("id").at[n, "label"])
    nx.write_gexf(G, OUT / "network.gexf")

    for key, value in summary.items():
        print(f"{key}: {value}")
    print(cent.sort_values("betweenness", ascending=False).head(10).round(3))

if __name__ == "__main__":
    main()
