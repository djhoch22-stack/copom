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


import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from config import DATA, OUT, GENDER, ROOT, BASEBALL, SOFTBALL, PAST, SEASONS

SEASON = core.SEASON
MODEL_VERSION = "1.0" if BASEBALL and (PAST or SOFTBALL) else "1.1" if BASEBALL else "1.2"
MIN_GAMES_RANKED = 4

today = dt.date.fromisoformat(os.environ.get("COPOM_TODAY", dt.date.today().isoformat()))

if BASEBALL or PAST:        # a finished season stays rated as of its last day
    today = min(today, SEASONS[SEASON]["end"])

teams, games, prior_raw = core.load()
shown = core.on_site(teams, games, today)      # who gets ranked and listed; the ratings themselves use everyone
if len(shown) < len(teams):
    print(f"{len(teams) - len(shown)} schools with no games left off the site")
R = core.Rater(teams, games, prior_raw)
ids, idx = R.co_ids, R.idx            # ids = classified CO teams (ranked); idx also covers outside opponents
N = len(ids)
PARAMS, TUNE = core.load_params()
is_final = core.is_final
rated = R.rated

fit = R.fit(today, PARAMS)
O, D, mu, hca = fit["O"], fit["D"], fit["mu"], fit["hca"]
prior_em, slope, n_rated = fit["prior_em"], fit["slope"], fit["n_rated"].astype(float)
rated_games = [g for g in R.rg if dt.date.fromisoformat(g["date"]) <= today]
EFF = fit["eff"]
if EFF:
    T, t0 = fit["T"], fit["t0"]
    # display AdjO/AdjD as points per game at an average pace so they read like scores
    pace = t0 + 2 * float(np.mean(T[:N]))
    scale = pace / 100
else:
    scale = 1.0
adjO, adjD = (mu + O) * scale, (mu - D) * scale
if BASEBALL:
    adjO, adjD = core.to_runs(fit, mu + O), core.to_runs(fit, mu - D)
em = adjO - adjD
# AdjT: possessions per game vs an average-tempo Colorado opponent. Boys get it from the fit;
# girls (points mode) fit the same tempo model on its own just for display.
if EFF:
    Tt, tt0 = T, t0
else:
    Tt, tt0 = R._tempo(R.g_date <= today.toordinal(), today.toordinal(), PARAMS)
adjT = tt0 + Tt + float(np.mean(Tt[:N]))
cls_med = {c: None for c in sorted({t["cls"] for t in teams.values()})}

# win-probability spread: the tuned out-of-sample value when available (in-sample residuals are too optimistic)
if TUNE and TUNE.get("sigma"):
    sigma = float(TUNE["sigma"])
elif BASEBALL:
    sigma = core.DEFAULT_SIGMA
else:
    res = []
    for g in rated_games:
        hp_, ap_ = R.predict(fit, idx[g["home"]["sid"]], idx[g["away"]["sid"]], R.neutral(g))
        res.append((g["home"]["score"] - g["away"]["score"]) - (hp_ - ap_))
    sigma = max(float(np.sqrt(np.mean(np.square(res)))) if res else core.DEFAULT_SIGMA, 8.0)


def ncdf(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def project(hid, aid, neutral=False):
    hp, ap = R.predict(fit, idx[hid], idx[aid], 1 if neutral else 0)
    if BASEBALL:
        return core.projection(fit, float(hp), float(ap), sigma)
    hp, ap = float(hp), float(ap)
    margin = hp - ap
    p = ncdf(margin / sigma)
    hs, as_ = round(hp), round(ap)
    if hs == as_:
        if margin >= 0: hs += 1
        else: as_ += 1
    out = {"hs": hs, "as": as_, "hp": round(p, 3), "m": round(margin, 1)}
    if EFF:                     # projected possessions, for the projection vs. result page
        out["ps"] = proj_poss(fit, idx[hid], idx[aid])
    return out


def proj_poss(f, h, a):
    return round(float(f["t0"] + f["T"][h] + f["T"][a]), 1)


# --- projection history (keep the latest pregame projection made before game day)
hist_path = os.path.join(DATA, "proj_history.json")
hist = json.load(open(hist_path)) if os.path.exists(hist_path) else {}
for g in games:
    if g["away"]["sid"] in idx and g["home"]["sid"] in idx and g["state"] in ("pregame", "boxscore"):
        if dt.date.fromisoformat(g["date"]) > today:
            q = bool(min(n_rated[idx[g["home"]["sid"]]], n_rated[idx[g["away"]["sid"]]]) >= MIN_GAMES_RANKED)
            if q or not hist.get(g["id"], {}).get("q"):
                hist[g["id"]] = dict(project(g["home"]["sid"], g["away"]["sid"], R.neutral(g)), asof=today.isoformat(), q=q)
# Projections saved before Dec 27, 2026 have no possessions: rebuild them once, from only the games
# played through the day each projection was made ("pr" marks them as rebuilt). Scores are untouched.
if EFF:
    fits = {}
    for g in rated_games:
        pj = hist.get(g["id"])
        if pj and "ps" not in pj and pj.get("asof", "") < g["date"]:
            if pj["asof"] not in fits:
                fits[pj["asof"]] = R.fit(dt.date.fromisoformat(pj["asof"]), PARAMS)
            pj["ps"] = proj_poss(fits[pj["asof"]], idx[g["home"]["sid"]], idx[g["away"]["sid"]])
            pj["pr"] = 1
json.dump(hist, open(hist_path, "w"), indent=0)

# --- per-team aggregates
order = [i for i in np.argsort(-em[:N]) if ids[i] in shown]
state_rank = {ids[i]: r + 1 for r, i in enumerate(order)}
cls_rank = {}
for c in cls_med:
    members = [i for i in order if teams[ids[i]]["cls"] == c]
    for r, i in enumerate(members):
        cls_rank[ids[i]] = r + 1

rec = {t: {"w": 0, "l": 0, "pf": 0, "pa": 0, "gp": 0, "xw": 0.0, "xl": 0.0, "opp": [], "played": [], "lw": 0.0, "lx": 0.0, "lg": 0, "tie": 0} for t in ids}
for g in games:
    for side, other in (("home", "away"), ("away", "home")):
        t = g[side]["sid"]
        if t not in rec or t not in teams:
            continue
        o = g[other]["sid"]
        if is_final(g):
            s, os_ = g[side]["score"], g[other]["score"]
            r = rec[t]
            if not g.get("ff"):          # a forfeit counts in the record, not in run averages or schedule strength
                r["gp"] += 1; r["pf"] += s; r["pa"] += os_
            if s > os_: r["w"] += 1; r["xw"] += 1
            elif s < os_: r["l"] += 1; r["xl"] += 1
            else: r["tie"] += 1
            if o in idx and not g.get("ff"):
                r["opp"].append(o); r["played"].append(o)
                if rated(g):
                    # luck: actual wins minus the wins these final ratings expect from the same games
                    pj = project(g["home"]["sid"], g["away"]["sid"], R.neutral(g))
                    r["lx"] += pj["hp"] if side == "home" else 1 - pj["hp"]
                    r["lw"] += 1 if s > os_ else 0.5 if s == os_ else 0
                    r["lg"] += 1
        elif g["state"] == "pregame" and o in idx and dt.date.fromisoformat(g["date"]) >= today:
            pj = project(g["home"]["sid"], g["away"]["sid"], R.neutral(g))
            p = pj["hp"] if side == "home" else 1 - pj["hp"]
            rec[t]["xw"] += p; rec[t]["xl"] += 1 - p
            rec[t]["opp"].append(o)

# hand-set logos: site/logos/<school id>.<ext> fills in teams MaxPreps has no logo for
LOGO_DIR = os.path.join(ROOT, "site", "logos")
LOGOS = {os.path.splitext(f)[0]: "/logos/" + f for f in (os.listdir(LOGO_DIR) if os.path.isdir(LOGO_DIR) else [])
         if f.lower().endswith((".webp", ".png", ".jpg", ".gif", ".svg"))}

out_teams = []
for t in ids:
    if t not in shown:
        continue
    i = idx[t]; r = rec[t]; tm = teams[t]
    pl = [idx[o] for o in r["played"]]
    sos = float(np.mean(em[pl])) if pl else None
    nc = [idx[o] for o in r["played"] if not (tm.get("league") and teams.get(o, {}).get("league") == tm.get("league"))]
    r1 = lambda v: round(float(v), 1)
    out_teams.append({
        "id": t, "name": tm["name"], "cls": tm["cls"], "league": tm.get("league"),
        "mascot": tm.get("mascot") or LOGOS.get(t, ""), "link": tm.get("link", ""),
        "rank": state_rank[t], "crank": cls_rank[t],
        "em": round(float(em[i]), 1), "o": round(float(adjO[i]), 1), "d": round(float(adjD[i]), 1),
        "w": r["w"], "l": r["l"], "n": int(n_rated[i]),
        "ppg": round(r["pf"] / r["gp"], 1) if r["gp"] else None,
        "papg": round(r["pa"] / r["gp"], 1) if r["gp"] else None,
        "xw": round(r["xw"], 1), "xl": round(r["xl"], 1),
        "sos": round(sos, 1) if sos is not None else None,
        "soso": r1(np.mean(adjO[pl])) if pl else None, "sosd": r1(np.mean(adjD[pl])) if pl else None,
        "ncsos": r1(np.mean(em[nc])) if nc else None,
        "t": None if BASEBALL or PAST else r1(adjT[i]),
        **({"tie": r["tie"]} if r["tie"] else {}),
        "luck": round((r["lw"] - r["lx"]) / r["lg"], 3) if r["lg"] else None,
        "prior": round(float(core.to_runs(fit, mu + prior_em[i] / 2) - core.to_runs(fit, mu - prior_em[i] / 2)) if BASEBALL else float(prior_em[i] * scale), 1),
    })
# a rank for every stat, KenPom style (1 = best / toughest / fastest / luckiest)
for k, sign in (("o", -1), ("d", 1), ("t", -1), ("luck", -1), ("sos", -1), ("soso", -1), ("sosd", 1), ("ncsos", -1)):
    for r, t in enumerate(sorted([t for t in out_teams if t[k] is not None], key=lambda t: sign * t[k])):
        t[k + "r"] = r + 1

box = core.load_json("boxscores.json", {})
out_games = []
for g in games:
    a, h = g["away"]["sid"], g["home"]["sid"]
    rec_g = {"id": g["id"], "date": g["date"], "st": "F" if is_final(g) else ("S" if g["state"] == "pregame" else "X"),
             "t": g["details"] if g["state"] == "pregame" else "",
             "a": a if a in teams else None, "an": g["away"]["name"], "as": g["away"]["score"],
             "h": h if h in teams else None, "hn": g["home"]["name"], "hs": g["home"]["score"],
             "url": g["url"]}
    if g.get("ff"):
        rec_g["ff"] = 1
    site = R.sites.get(g["id"], {})
    if site.get("n"):
        rec_g["n"] = 1
    if site.get("t"):
        rec_g["tn"] = site["t"]
    if a in idx and h in idx:
        if is_final(g):
            rec_g["rated"] = rated(g)
            if g["id"] in hist and hist[g["id"]].get("asof", "") < g["date"]:
                rec_g["pj"] = hist[g["id"]]
                # possessions from the posted box score; 20+ away from projected means the box score is wrong
                po = (box.get(g["id"]) or {}).get("poss")
                if po and "ps" in rec_g["pj"] and abs(po - rec_g["pj"]["ps"]) < 20:
                    rec_g["po"] = po
        elif g["state"] == "pregame":
            # baseball opens two months before its first game, so it projects from the preseason ratings right away
            if BASEBALL or (n_rated[idx[h]] >= 1 and n_rated[idx[a]] >= 1):
                rec_g["pj"] = project(h, a, R.neutral(g))
    if not (rec_g["a"] or rec_g["h"]):
        continue
    out_games.append(rec_g)

# projection accuracy on finals that had a saved pregame projection
graded = [g for g in out_games if g["st"] == "F" and g.get("pj") and g["pj"].get("q")]
graded_all = [g for g in out_games if g["st"] == "F" and g.get("pj")]
if BASEBALL:                # ties and forfeits don't grade a projection
    graded, graded_all = ([g for g in x if g["hs"] != g["as"] and not g.get("ff")] for x in (graded, graded_all))
correct_all = sum(1 for g in graded_all if (g["pj"]["hp"] >= 0.5) == (g["hs"] > g["as"]))
correct = sum(1 for g in graded if (g["pj"]["hp"] >= 0.5) == (g["hs"] > g["as"]))

sd_runs = round(float(np.sqrt(np.mean([(g["hs"] - g["as"] - g["pj"]["m"]) ** 2 for g in graded_all]))), 1) if BASEBALL and graded_all else None

def run_rule_fit(gs):
    """Chance a game ends 10+ runs apart (a run-rule finish), from its projected margin and total runs: logistic fit."""
    X = np.array([[1.0, abs(g["pj"]["m"]), g["pj"]["hs"] + g["pj"]["as"]] for g in gs])
    y = np.array([abs(g["hs"] - g["as"]) >= 10 for g in gs], float)
    w = np.zeros(3)
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ w))
        w += np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X + 1e-6 * np.eye(3), X.T @ (y - p))
    return [round(float(v), 4) for v in w], round(float(y.mean()), 3)


run_rule = run_rule_fit(graded_all) if BASEBALL and len(graded_all) >= 200 else None
if BASEBALL and not PAST and len(graded_all) < 200:       # early season: last season's run-rule curve and typical miss
    last = os.path.join(OUT, core.PRIOR_SEASON, "data.json")
    if os.path.exists(last):
        lm = json.load(open(last))["meta"]
        run_rule, sd_runs = (lm["rr"], lm["rrShare"]) if lm.get("rr") else None, lm.get("sdRuns")

meta = {
    "season": SEASON, "gender": GENDER, "version": MODEL_VERSION, "asof": today.isoformat(),
    "mu": round(float(mu), 1), "hca": round(float(hca), 2), "sigma": round(sigma, 1),
    "priorSlope": round(slope, 3), "ratedGames": len(rated_games),
    "teamsRated": int((n_rated[:N] > 0).sum()), "teams4": int((n_rated[:N] >= MIN_GAMES_RANKED).sum()),
    "outsideTeams": int(R.N - R.n_co), "outsideGames": int(sum(1 for g in rated_games if not (g["away"]["sid"] in teams and g["home"]["sid"] in teams))),
    "eff": EFF, "possGames": int(R.g_obs.sum()), "pace": round(float(tt0 + 2 * np.mean(Tt[:N])), 1),
    "avgTotal": round(fit["avg_total"], 2), "totalShrink": round(fit["total_shrink"], 3),
    "teamsTotal": len(shown), "minGames": MIN_GAMES_RANKED,
    "params": PARAMS, "tune": ({k: TUNE.get(k) for k in ("tuned", "accepted", "metrics", "metrics4", "default", "tried")} if TUNE else None),
    "graded": len(graded), "correct": correct, "gradedAll": len(graded_all), "correctAll": correct_all,
    # model params the browser needs for the matchup tool
    **({"runK": core.RUN_K, "runC": core.RUN_C, "runV": round(fit["resid_var"], 3), "sdRuns": sd_runs,
        **({"rr": run_rule[0], "rrShare": run_rule[1]} if run_rule else {})} if BASEBALL else {}),
    "O": {t: round(float(O[idx[t]]), 3) for t in shown}, "D": {t: round(float(D[idx[t]]), 3) for t in shown},
    **({"T": {t: round(float(T[idx[t]]), 2) for t in shown}, "t0": round(t0, 2)} if EFF else {}),
}
json.dump({"meta": meta, "teams": out_teams, "games": out_games},
          open(os.path.join(OUT, "data.json"), "w"), separators=(",", ":"))
print(f"mu={mu:.1f} hca={hca:.2f} sigma={sigma:.1f} prior_slope={slope:.3f} rated_games={len(rated_games)}")
for t in sorted(out_teams, key=lambda t: t["rank"])[:15]:
    print(f"{t['rank']:3} {t['name']:28} {t['cls']} {t['w']}-{t['l']} EM {t['em']:+.1f} O {t['o']} D {t['d']} n={t['n']} prior {t['prior']:+.1f}")
