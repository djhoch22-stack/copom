#!/usr/bin/env python3
"""Fill in pregame projections for finals that have none (e.g. a season loaded after it was
played). Each day's games are projected from a fit on games before that day only.
Existing projections are never replaced. Run after tune.py, before model.py."""
import datetime as dt, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

MIN_GAMES = 4
teams, games, prior = core.load()
R = core.Rater(teams, games, prior)
params, tune = core.load_params()
sigma = float((tune or {}).get("sigma") or core.DEFAULT_SIGMA)
path = os.path.join(core.DATA, "proj_history.json")
hist = json.load(open(path)) if os.path.exists(path) else {}
todo = {}
for g in R.rg:
    if g["id"] not in hist:
        todo.setdefault(g["date"], []).append(g)
for d, gs in sorted(todo.items()):
    before = dt.date.fromisoformat(d) - dt.timedelta(days=1)
    f = R.fit(before, params)
    n = np.where(R.is_co, f["n_rated"], 99)
    for g in gs:
        h, a = R.idx[g["home"]["sid"]], R.idx[g["away"]["sid"]]
        hp, ap = (float(x) for x in R.predict(f, h, a, R.neutral(g)))
        hist[g["id"]] = dict(core.projection(f, hp, ap, sigma), asof=before.isoformat(), q=bool(min(n[h], n[a]) >= MIN_GAMES))
json.dump(hist, open(path, "w"), indent=0)
print(f"{sum(map(len, todo.values()))} projections filled in")
