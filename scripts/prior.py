#!/usr/bin/env python3
"""Last season's final MaxPreps rating per Colorado school -> data/prior_<season>.json (prior for early-season ratings)."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrape import get, next_data, DATA, mp
from config import PRIOR_SEASON
SLUG = PRIOR_SEASON[2:4] + "-" + PRIOR_SEASON[5:7]
out, page = {}, 1
while True:
    rl = next_data(get(mp("co", f"{SLUG}/rankings/{page}/")))["rankingsListData"]
    rows = rl.get("rankings") or []
    for r in rows:
        out[r["schoolId"]] = {"name": r["schoolName"], "rating": r.get("rating"), "strength": r.get("strength"), "record": r.get("overall")}
    print(page, len(rows), rl.get("totalCount"), file=sys.stderr)
    if not rows or len(out) >= (rl.get("totalCount") or 0):
        break
    page += 1
    time.sleep(1)
json.dump(out, open(os.path.join(DATA, f"prior_{PRIOR_SEASON}.json"), "w"), indent=1)
print(len(out), "teams")
