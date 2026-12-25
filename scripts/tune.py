#!/usr/bin/env python3
"""Weekly self-tuning. Replays the season day by day (each day's games predicted only
from games before it), searches the model settings that would have predicted best,
and writes data/params.json for model.py to use.

Score = log loss of the win probabilities (rewards being right AND well calibrated).
The win-probability spread (sigma) is fit on the same out-of-sample predictions, so
win chances are calibrated to how Colorado games actually play out.
"""
import json, os, sys, math, datetime as dt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

MIN_GAMES = 250            # don't tune on less out-of-sample data than this
MIN_IMPROVEMENT = 0.002    # log-loss gain needed to replace the current settings (avoid chasing noise)
GRID = {
    "half_life": [15, 25, 35, 45, 60, 90, 150],
    "blowout": [10, 14, 18, 22, 27, 35, 60],
    "prior_games": [0.5, 1.5, 2.5, 4, 6, 9],
    "prior_fade": [4, 6, 8, 11, 15],
    "ridge": [0.1, 0.25, 0.4, 0.7, 1.2, 2.0],
    "oos_weight": [1, 2, 4, 8, 16],
    "mode": ["pts", "eff"],
}
if core.BASEBALL:
    GRID.update(blowout=[6, 8, 11, 15, 25], ridge=[0.25, 0.5, 1.0, 2.0, 3.5, 6.0], mode=["pts"],
                home_edge=[0.0, 0.25, 0.5, 0.75, 1.0, 1.5])      # on the square-root scale
SIGMAS = np.arange(2.0, 14.01, 0.1) if core.BASEBALL else np.arange(6.0, 26.01, 0.25)
if core.PAST:                                 # archived seasons have no box scores, so no possessions
    GRID["mode"] = ["pts"]
LIMITS = {k: (min(v), max(v)) for k, v in GRID.items() if not isinstance(v[0], str)}


def ncdf(z):
    return 0.5 * (1 + np.vectorize(math.erf)(z / math.sqrt(2)))


def best_sigma(pm, am):
    """Sigma minimizing log loss of P(home wins) = Phi(pred/sigma)."""
    won = (am > 0).astype(float)
    best = None
    for s in SIGMAS:
        p = np.clip(ncdf(pm / s), 1e-4, 1 - 1e-4)
        ll = -np.mean(won * np.log(p) + (1 - won) * np.log(1 - p))
        if best is None or ll < best[1]:
            best = (float(s), float(ll))
    return best


def score(R, params):
    pm, am, ng = R.backtest(params, min_games=1)
    if core.BASEBALL:                     # ties can't grade a win chance
        d = am != 0
        pm, am, ng = pm[d], am[d], ng[d]
    s, ll = best_sigma(pm, am)
    return ll, s, pm, am, ng


def metrics(pm, am, sigma):
    won = am > 0
    p = np.clip(ncdf(pm / sigma), 1e-4, 1 - 1e-4)
    m = {
        "games": int(len(pm)),
        "logloss": round(float(-np.mean(won * np.log(p) + (~won) * np.log(1 - p))), 4),
        "brier": round(float(np.mean((p - won) ** 2)), 4),
        "accuracy": round(float(np.mean((pm > 0) == won)), 4),
        "mae": round(float(np.mean(np.abs(am - pm))), 2),
    }
    if core.BASEBALL:
        del m["mae"]                      # it would be on the square-root scale, not runs
    return m


def main():
    teams, games, prior_raw = core.load()
    R = core.Rater(teams, games, prior_raw)
    current, prev = core.load_params()

    if len(R.rg) < MIN_GAMES:
        print(f"fewer than {MIN_GAMES} games; keeping current settings")
        return
    base_ll, base_sigma, pm, am, ng = score(R, current)
    n = len(pm)
    print(f"out-of-sample games: {n}; current log loss {base_ll:.4f} (sigma {base_sigma})")
    if n < MIN_GAMES:
        print(f"fewer than {MIN_GAMES} games; keeping current settings")
        return

    best = dict(current); best_ll = base_ll
    cache = {}

    def ev(p):
        k = tuple(sorted(p.items()))
        if k not in cache:
            cache[k] = score(R, p)[0]
        return cache[k]

    # coordinate descent over the grid, then a refinement pass around the winner
    for rnd in range(3):
        improved = False
        for name, vals in GRID.items():
            for v in vals:
                cand = dict(best, **{name: v if isinstance(v, str) else float(v)})
                ll = ev(cand)
                if ll < best_ll - 1e-6:
                    best, best_ll, improved = cand, ll, True
        print(f"round {rnd + 1}: log loss {best_ll:.4f} {best}")
        if not improved:
            break
    for name in LIMITS:
        lo, hi = LIMITS[name]
        for f in (0.8, 0.9, 1.1, 1.25):
            v = min(max(best[name] * f, lo), hi)
            cand = dict(best, **{name: round(float(v), 3)})
            ll = ev(cand)
            if ll < best_ll - 1e-6:
                best, best_ll = cand, ll
    print(f"refined: log loss {best_ll:.4f} {best}  ({len(cache)} settings tried)")

    accept = best_ll <= base_ll - MIN_IMPROVEMENT
    chosen = best if accept else current
    ll, sigma, pm2, am2, ng2 = score(R, chosen)
    d_ll, d_sigma, pmd, amd, _ = score(R, core.DEFAULT_PARAMS)
    q = ng2 >= 4
    # projected totals: shrink toward the average (margins/win chances are unaffected)
    pt, at = R.totals_backtest(chosen)
    k = float(np.clip(np.sum(pt * at) / max(np.sum(pt * pt), 1e-9), 0.4, 1.0)) if len(pt) >= 50 else 1.0
    chosen = dict(chosen, total_shrink=round(k, 3))
    print(f"total-points shrink {k:.2f} (from {len(pt)} games)")
    out = {
        "tuned": dt.date.today().isoformat(),
        "accepted": bool(accept),
        "params": {k: (v if isinstance(v, str) else round(float(v), 3)) for k, v in chosen.items()},
        "sigma": round(sigma, 2),
        "metrics": metrics(pm2, am2, sigma),
        "metrics4": metrics(pm2[q], am2[q], sigma) if q.sum() >= 30 else None,
        "default": dict(metrics(pmd, amd, d_sigma), sigma=round(d_sigma, 2)),
        "tried": len(cache),
        "history": ((prev or {}).get("history") or [])[-20:] + [{
            "date": dt.date.today().isoformat(), "games": n, "logloss": round(best_ll if accept else base_ll, 4),
            "accepted": bool(accept)}],
    }
    json.dump(out, open(os.path.join(core.DATA, "params.json"), "w"), indent=1)
    print(("ACCEPTED" if accept else "kept current settings (gain too small)") + f": {out['params']} sigma={out['sigma']}")
    print("tuned  ", out["metrics"])
    print("default", out["default"])


if __name__ == "__main__":
    main()
