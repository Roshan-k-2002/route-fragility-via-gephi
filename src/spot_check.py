"""Recount the top hubs straight from the raw JSON file."""
import json
from build_graph import COUNTRY, RAW

data = json.loads((RAW / "airline_routes.json").read_text(encoding="utf-8"))
local = {code for code, a in data.items() if a["country"] == COUNTRY}

for hub in ["DEL", "BLR", "BOM", "HYD", "NMI"]:
    partners = {r["iata"] for r in data[hub]["routes"] if r["carriers"]}
    partners |= {code for code in local
                 if any(r["iata"] == hub and r["carriers"] for r in data[code]["routes"])}
    print(hub, "direct destinations:", len((partners & local) - {hub}))
