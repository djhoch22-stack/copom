#!/usr/bin/env python3
"""Last season's final MaxPreps rating per Colorado school -> data/prior_2025-26.json (prior for early-season ratings)."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrape import get, next_data, DATA
out, page = {}, 1
while True:
    rl = next_data(get(f"https://www.maxpreps.com/co/basketball/25-26/rankings/{page}/"))["rankingsListData"]
    rows = rl.get("rankings") or []
    for r in rows:
        out[r["schoolId"]] = {"name": r["schoolName"], "rating": r.get("rating"), "strength": r.get("strength"), "record": r.get("overall")}
    print(page, len(rows), rl.get("totalCount"), file=sys.stderr)
    if not rows or len(out) >= (rl.get("totalCount") or 0):
        break
    page += 1
    time.sleep(1)
json.dump(out, open(os.path.join(DATA, "prior_2025-26.json"), "w"), indent=1)
print(len(out), "teams")
