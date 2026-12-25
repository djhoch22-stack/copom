#!/usr/bin/env python3
"""Are win chances too cautious once teams have played 8+ games, and does the fix help this season?

The live site uses one win-chance spread (sigma) all season. In 2024-25 and 2025-26, favorites won
more often than that said once teams had 8+ games. The fix lets the spread shrink with games played:
sqrt(a^2 + b^2 / games), with a and b learned on the two finished seasons only. This script scores it
on the current season. Read-only: it changes no settings. Run once per COPOM_GENDER (boys, girls)."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config, core
from tune import ncdf
assert not config.BASEBALL and not config.PAST, "current basketball season only"
BASE, PAST = config.DATA, ("2024-25", "2025-26")
live = json.load(open(os.path.join(BASE, "params.json")))
SIGMA = live["sigma"]


def games(season):
    """Each game predicted only from earlier games: projected margin, actual margin, games played (fewer of the two teams)."""
    core.DATA = os.path.join(BASE, season) if season in PAST else BASE
    j = lambda f: json.load(open(os.path.join(core.DATA, f)))
    prior = f"{int(season[:4]) - 1}-{season[2:4]}"
    m, x, n = core.Rater(j("teams.json"), j(f"games_{season}.json"), j(f"prior_{prior}.json")).backtest(live["params"])
    k = x != 0
    return m[k], x[k], n[k]


def loss(m, x, s):
    p = np.clip(ncdf(m / s), 1e-4, 1 - 1e-4)
    return -np.where(x > 0, np.log(p), np.log(1 - p))


curve = lambda n, a, b: np.sqrt(a ** 2 + b ** 2 / n)
old = [np.concatenate(v) for v in zip(*(games(s) for s in PAST))]
a, b = min(((loss(old[0], old[1], curve(old[2], a, b)).mean(), (a, b)) for a in np.arange(5, 16, .5) for b in np.arange(0, 40, 2.)), key=lambda z: z[0])[1]
m, x, n = games(config.SEASON)
print(f"{config.GENDER}: current spread {SIGMA}; learned spread {curve(1, a, b):.1f} after 1 game, {curve(8, a, b):.1f} after 8, {curve(20, a, b):.1f} after 20")
rng = np.random.default_rng(1)
for lab, k in (("all games", n >= 1), ("either team under 8 games", n < 8), ("both teams 8+ games", n >= 8)):
    if k.sum() < 30:
        print(f"  {lab}: only {k.sum()} games, too few"); continue
    s = curve(n[k], a, b)
    d = loss(m[k], x[k], SIGMA) - loss(m[k], x[k], s)
    lo, hi = np.percentile([d[rng.integers(0, len(d), len(d))].mean() for _ in range(3000)], [2.5, 97.5])
    fav = lambda sp: ncdf(np.abs(m[k]) / sp).mean()
    print(f"  {lab} (n={k.sum()}): favorites won {((m[k] > 0) == (x[k] > 0)).mean():.1%}; current spread said {fav(SIGMA):.1%}, learned spread {fav(s):.1%}; "
          f"log-loss gain from the fix {d.mean():+.4f} (95% range {lo:+.4f} to {hi:+.4f})")
