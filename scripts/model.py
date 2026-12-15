#!/usr/bin/env python3
"""Scores-only opponent-adjusted ratings for Colorado boys basketball.

Model: points scored by team A vs team B
    pts = mu + O_A - D_B + h * (home_A - home_B) / 2
fit by weighted ridge regression over every final between two classified
Colorado schools. AdjO = mu + O (points per game vs an average defense),
AdjD = mu - D (points allowed per game vs an average offense; lower is better),
AdjEM = AdjO - AdjD (expected margin vs an average team on a neutral floor).

Early-season prior: last season's final MaxPreps rating, rescaled to this
model's margin scale, carried as pseudo-games that fade to zero at 8 rated games.

Writes site/data/data.json, and keeps data/proj_history.json so each final
shows the last projection made before game day.
"""
import json, os, math, datetime as dt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "site", "data")
os.makedirs(OUT, exist_ok=True)

SEASON = "2026-27"
MODEL_VERSION = "1.0"
PRIOR_GAMES = 2.5          # pseudo-game weight of the prior at 0 rated games
PRIOR_FADE_GAMES = 8       # prior weight reaches zero at this many rated games
RIDGE = 0.4                # small shrink toward the prior/target for every team
RECENCY_HALF_LIFE = 45     # days; old games keep at least 50% weight
BLOWOUT_START = 20         # margins above this get down-weighted
MIN_GAMES_RANKED = 4

today = dt.date.fromisoformat(os.environ.get("COPOM_TODAY", dt.date.today().isoformat()))

teams = json.load(open(os.path.join(DATA, "teams.json")))
games = json.load(open(os.path.join(DATA, f"games_{SEASON}.json")))
prior_raw = json.load(open(os.path.join(DATA, "prior_2025-26.json")))

ids = sorted(teams)
idx = {t: i for i, t in enumerate(ids)}
N = len(ids)


def is_final(g):
    return g["state"] == "boxscore" and g["away"]["score"] is not None and g["home"]["score"] is not None


def rated(g):
    return is_final(g) and g["away"]["sid"] in idx and g["home"]["sid"] in idx and g["away"]["sid"] != g["home"]["sid"]


rated_games = [g for g in games if rated(g) and dt.date.fromisoformat(g["date"]) <= today]
n_rated = np.zeros(N)
for g in rated_games:
    n_rated[idx[g["away"]["sid"]]] += 1
    n_rated[idx[g["home"]["sid"]]] += 1


def game_weight(g):
    age = (today - dt.date.fromisoformat(g["date"])).days
    w = 0.5 + 0.5 * 0.5 ** (age / RECENCY_HALF_LIFE)
    m = abs(g["home"]["score"] - g["away"]["score"])
    if m > BLOWOUT_START:
        w *= max(0.35, BLOWOUT_START / m)
    return w


def fit(prior_em):
    """Unknowns: [O_0..O_N-1, D_0..D_N-1, mu, h]."""
    P = 2 * N + 2
    rows, ys, ws = [], [], []

    def add(coefs, y, w):
        rows.append(coefs); ys.append(y); ws.append(w)

    for g in rated_games:
        a, h = idx[g["away"]["sid"]], idx[g["home"]["sid"]]
        w = game_weight(g)
        # home points
        add({h: 1, N + a: -1, 2 * N: 1, 2 * N + 1: 0.5}, g["home"]["score"], w)
        # away points
        add({a: 1, N + h: -1, 2 * N: 1, 2 * N + 1: -0.5}, g["away"]["score"], w)
    for i in range(N):
        target = prior_em[i] / 2
        pw = PRIOR_GAMES * max(0.0, 1 - n_rated[i] / PRIOR_FADE_GAMES) + RIDGE
        add({i: 1}, target, pw)
        add({N + i: 1}, target, pw)
    A = np.zeros((len(rows), P))
    for r, c in enumerate(rows):
        for k, v in c.items():
            A[r, k] = v
    y = np.array(ys); w = np.sqrt(np.array(ws))
    x, *_ = np.linalg.lstsq(A * w[:, None], y * w, rcond=None)
    O, D, mu, hca = x[:N], x[N:2 * N], x[2 * N], x[2 * N + 1]
    return O, D, mu, hca


# --- pass 1: no prior, to calibrate last season's MaxPreps rating onto our margin scale
zero = np.zeros(N)
O1, D1, _, _ = fit(zero)
em1 = O1 + D1
pr = np.array([prior_raw.get(t, {}).get("rating") if prior_raw.get(t, {}).get("rating") is not None else np.nan for t in ids])
mask = (~np.isnan(pr)) & (n_rated >= 5)
pr_mean = np.nanmean(pr)
slope = float(np.polyfit(pr[mask] - pr_mean, em1[mask], 1)[0]) if mask.sum() > 30 else 0.5
slope = min(max(slope, 0.3), 1.5)
# teams with no prior start at their class's median prior
prior_em = np.where(np.isnan(pr), np.nan, (pr - pr_mean) * slope)
cls_med = {}
for c in sorted({t["cls"] for t in teams.values()}):
    vals = [prior_em[idx[t]] for t in ids if teams[t]["cls"] == c and not np.isnan(prior_em[idx[t]])]
    cls_med[c] = float(np.median(vals)) if vals else 0.0
prior_em = np.array([prior_em[i] if not np.isnan(prior_em[i]) else cls_med[teams[t]["cls"]] for i, t in enumerate(ids)])
prior_em -= prior_em.mean()

# --- pass 2: real fit
O, D, mu, hca = fit(prior_em)
adjO, adjD = mu + O, mu - D
em = adjO - adjD

# residual sd for win probability
res = []
for g in rated_games:
    a, h = idx[g["away"]["sid"]], idx[g["home"]["sid"]]
    pred = (em[h] - em[a]) + hca
    res.append((g["home"]["score"] - g["away"]["score"]) - pred)
sigma = float(np.sqrt(np.mean(np.square(res)))) if res else 11.0
sigma = max(sigma, 8.0)


def ncdf(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def project(hid, aid, neutral=False):
    h, a = idx[hid], idx[aid]
    hc = 0 if neutral else hca
    hp = mu + O[h] - D[a] + hc / 2
    ap = mu + O[a] - D[h] - hc / 2
    margin = hp - ap
    p = ncdf(margin / sigma)
    hs, as_ = round(hp), round(ap)
    if hs == as_:
        if margin >= 0: hs += 1
        else: as_ += 1
    return {"hs": hs, "as": as_, "hp": round(p, 3), "m": round(margin, 1)}


# --- projection history (keep the latest pregame projection made before game day)
hist_path = os.path.join(DATA, "proj_history.json")
hist = json.load(open(hist_path)) if os.path.exists(hist_path) else {}
for g in games:
    if g["away"]["sid"] in idx and g["home"]["sid"] in idx and g["state"] in ("pregame", "boxscore"):
        if dt.date.fromisoformat(g["date"]) > today:
            q = bool(min(n_rated[idx[g["home"]["sid"]]], n_rated[idx[g["away"]["sid"]]]) >= MIN_GAMES_RANKED)
            if q or not hist.get(g["id"], {}).get("q"):
                hist[g["id"]] = dict(project(g["home"]["sid"], g["away"]["sid"]), asof=today.isoformat(), q=q)
json.dump(hist, open(hist_path, "w"), indent=0)

# --- per-team aggregates
order = np.argsort(-em)
state_rank = {ids[i]: r + 1 for r, i in enumerate(order)}
cls_rank = {}
for c in cls_med:
    members = [i for i in order if teams[ids[i]]["cls"] == c]
    for r, i in enumerate(members):
        cls_rank[ids[i]] = r + 1

rec = {t: {"w": 0, "l": 0, "pf": 0, "pa": 0, "gp": 0, "xw": 0.0, "xl": 0.0, "opp": []} for t in ids}
for g in games:
    for side, other in (("home", "away"), ("away", "home")):
        t = g[side]["sid"]
        if t not in rec:
            continue
        o = g[other]["sid"]
        if is_final(g):
            s, os_ = g[side]["score"], g[other]["score"]
            r = rec[t]; r["gp"] += 1; r["pf"] += s; r["pa"] += os_
            if s > os_: r["w"] += 1; r["xw"] += 1
            elif s < os_: r["l"] += 1; r["xl"] += 1
            if o in idx: r["opp"].append(o)
        elif g["state"] == "pregame" and o in idx and dt.date.fromisoformat(g["date"]) >= today:
            pj = project(g["home"]["sid"], g["away"]["sid"])
            p = pj["hp"] if side == "home" else 1 - pj["hp"]
            rec[t]["xw"] += p; rec[t]["xl"] += 1 - p
            rec[t]["opp"].append(o)

out_teams = []
for t in ids:
    i = idx[t]; r = rec[t]; tm = teams[t]
    sos = float(np.mean([em[idx[o]] for o in r["opp"]])) if r["opp"] else None
    out_teams.append({
        "id": t, "name": tm["name"], "cls": tm["cls"], "league": tm.get("league"),
        "mascot": tm.get("mascot", ""), "link": tm.get("link", ""),
        "rank": state_rank[t], "crank": cls_rank[t],
        "em": round(float(em[i]), 1), "o": round(float(adjO[i]), 1), "d": round(float(adjD[i]), 1),
        "w": r["w"], "l": r["l"], "n": int(n_rated[i]),
        "ppg": round(r["pf"] / r["gp"], 1) if r["gp"] else None,
        "papg": round(r["pa"] / r["gp"], 1) if r["gp"] else None,
        "xw": round(r["xw"], 1), "xl": round(r["xl"], 1),
        "sos": round(sos, 1) if sos is not None else None,
        "prior": round(float(prior_em[i]), 1),
    })
# SOS ranks (toughest = 1)
sos_sorted = sorted([t for t in out_teams if t["sos"] is not None], key=lambda t: -t["sos"])
for r, t in enumerate(sos_sorted):
    t["sosr"] = r + 1

out_games = []
for g in games:
    a, h = g["away"]["sid"], g["home"]["sid"]
    rec_g = {"id": g["id"], "date": g["date"], "st": "F" if is_final(g) else ("S" if g["state"] == "pregame" else "X"),
             "t": g["details"] if g["state"] == "pregame" else "",
             "a": a if a in idx else None, "an": g["away"]["name"], "as": g["away"]["score"],
             "h": h if h in idx else None, "hn": g["home"]["name"], "hs": g["home"]["score"],
             "url": g["url"]}
    if rec_g["a"] and rec_g["h"]:
        if is_final(g):
            rec_g["rated"] = rated(g)
            if g["id"] in hist and hist[g["id"]].get("asof", "") < g["date"]:
                rec_g["pj"] = hist[g["id"]]
        elif g["state"] == "pregame":
            if n_rated[idx[h]] >= 1 and n_rated[idx[a]] >= 1:
                rec_g["pj"] = project(h, a)
    if not (rec_g["a"] or rec_g["h"]):
        continue
    out_games.append(rec_g)

# projection accuracy on finals that had a saved pregame projection
graded = [g for g in out_games if g["st"] == "F" and g.get("pj") and g["pj"].get("q")]
graded_all = [g for g in out_games if g["st"] == "F" and g.get("pj")]
correct_all = sum(1 for g in graded_all if (g["pj"]["hp"] >= 0.5) == (g["hs"] > g["as"]))
correct = sum(1 for g in graded if (g["pj"]["hp"] >= 0.5) == (g["hs"] > g["as"]))

meta = {
    "season": SEASON, "version": MODEL_VERSION, "asof": today.isoformat(),
    "mu": round(float(mu), 1), "hca": round(float(hca), 2), "sigma": round(sigma, 1),
    "priorSlope": round(slope, 3), "ratedGames": len(rated_games),
    "teamsRated": int((n_rated > 0).sum()), "teams4": int((n_rated >= MIN_GAMES_RANKED).sum()),
    "teamsTotal": N, "minGames": MIN_GAMES_RANKED,
    "graded": len(graded), "correct": correct, "gradedAll": len(graded_all), "correctAll": correct_all,
    # model params the browser needs for the matchup tool
    "O": {t: round(float(O[idx[t]]), 3) for t in ids}, "D": {t: round(float(D[idx[t]]), 3) for t in ids},
}
json.dump({"meta": meta, "teams": out_teams, "games": out_games},
          open(os.path.join(OUT, "data.json"), "w"), separators=(",", ":"))
print(f"mu={mu:.1f} hca={hca:.2f} sigma={sigma:.1f} prior_slope={slope:.3f} rated_games={len(rated_games)}")
for t in sorted(out_teams, key=lambda t: t["rank"])[:15]:
    print(f"{t['rank']:3} {t['name']:28} {t['cls']} {t['w']}-{t['l']} EM {t['em']:+.1f} O {t['o']} D {t['d']} n={t['n']} prior {t['prior']:+.1f}")
