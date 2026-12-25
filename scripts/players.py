#!/usr/bin/env python3
"""Baseball and softball player stats for the Players page: wOBA, wRC+, FIP, FIP- and an estimated WAR -> <OUT>/players.json.

Built from the box scores pitchers.py stores. Every run value below was measured on Colorado games
(2022-2026), not taken from MLB. Opponent adjustment uses the site's own team ratings: a hitter gets
credit for facing good run prevention, a pitcher for facing good offenses. There is no fielding,
position or baserunning beyond steals in WAR, because schools rarely enter that data.

Run after pitchers.py. Needs COPOM_GENDER=baseball or softball.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from config import BASEBALL, DATA, OUT, SEASON, SOFTBALL

# runs above an out, per event
W = {"1b": 0.87, "2b": 1.18, "3b": 1.48, "hr": 1.63, "bb": 0.79, "hbp": 0.84, "roe": 0.93}
STEAL, CAUGHT = 0.15, 0.35           # runs (caught stealing is too rarely entered to measure: the usual value)
FIP_HR, FIP_BB, FIP_K = 1.17, 0.34, 0.47   # runs per event against an average ball in play
HIT_ADJ = 0.031                # runs per plate appearance, per point of the opponent's run-prevention rating
PIT_ADJ = 0.0192                     # runs per batter faced, per point of opponent offense rating
SUB_HIT, SUB_PIT = 0.096, 0.025        # replacement level: what a typical sub does, runs per PA / batter below average
RUNS_PER_WIN = 24.2            # from season records and run margins; high because blowouts add runs, not wins
if SOFTBALL:                   # the same measurements on 2021-2026 softball games
    W = {"1b": 0.88, "2b": 1.19, "3b": 1.47, "hr": 1.61, "bb": 0.85, "hbp": 0.93, "roe": 1.01}
    FIP_HR, FIP_BB, FIP_K = 1.12, 0.38, 0.49
    HIT_ADJ, PIT_ADJ, SUB_HIT, SUB_PIT, RUNS_PER_WIN = 0.036, 0.0182, 0.11, 0.03, 25.7
MIN_PA, MIN_BF = 10, 10          # smaller samples are left out of the file



def hitters(teams, games, hit, D):
    """{(team, athlete): totals}; "x" = runs per PA the opponents' run prevention was expected to take away."""
    P, order = {}, sorted((g for g in games if g["id"] in hit), key=lambda g: g["date"])
    for g in order:
        for sid, opp in ((g["away"]["sid"], g["home"]["sid"]), (g["home"]["sid"], g["away"]["sid"])):
            if sid not in teams:
                continue
            for a, (n, pa, _, ab, h, bb, sf, d, t, hr, hbp, k, roe, sb, cs) in hit[g["id"]].get(sid, {}).items():
                p = P.setdefault((sid, a), {"n": "", "g": 0, "x": 0.0, "v": [0] * 13})
                p["n"] = n or p["n"]
                p["g"] += 1
                p["x"] += pa * HIT_ADJ * D.get(opp, 0.0)
                p["v"] = [x + y for x, y in zip(p["v"], (pa, ab, h, bb, sf, d, t, hr, hbp, k, roe, sb, cs))]
    return P


def bat_runs(v):
    pa, ab, h, bb, sf, d, t, hr, hbp, k, roe, sb, cs = v
    return (W["1b"] * (h - d - t - hr) + W["2b"] * d + W["3b"] * t + W["hr"] * hr + W["bb"] * (bb - hbp) + W["hbp"] * hbp + W["roe"] * roe)


def staff(teams, games, store, O):
    P = {}
    for g in sorted((g for g in games if g["id"] in store), key=lambda g: g["date"]):
        for sid, opp in ((g["away"]["sid"], g["home"]["sid"]), (g["home"]["sid"], g["away"]["sid"])):
            S = store[g["id"]].get(sid)
            if not S or sid not in teams:
                continue
            marked = [a for a, r in S.items() if r.get("gs") == 1]
            starter = marked[0] if len(marked) == 1 else max(S, key=lambda a: (S[a].get("p", 0), S[a].get("bf", 0)))
            for a, r in S.items():
                p = P.setdefault((sid, a), {"n": "", "g": 0, "gs": 0, "x": 0.0, "v": [0.0] * 8})
                p["n"] = r.get("n") or p["n"]
                p["g"] += 1
                p["gs"] += a == starter
                bf = r.get("bf", 0)
                p["x"] += bf * PIT_ADJ * O.get(opp, 0.0)
                p["v"] = [x + y for x, y in zip(p["v"], (r.get("ip", 0), bf, r.get("h", 0), r.get("bb", 0), r.get("hb", 0), r.get("k", 0), r.get("hr", 0), r.get("er", 0)))]
    return P


def fip_runs(v):
    ip, bf, h, bb, hb, k, hr, er = v
    return FIP_HR * hr + FIP_BB * (bb + hb) - FIP_K * k


def build(teams, games, hit, store, O, D):
    """Everything players.json holds. Rates are on a 7-inning game."""
    H, S = hitters(teams, games, hit, D), staff(teams, games, store, O)
    tot = [sum(c) for c in zip(*(p["v"] for p in H.values()))]
    pt = [sum(c) for c in zip(*(p["v"] for p in S.values()))]
    if not H or not S or tot[0] < 1000 or pt[1] < 1000:
        return {"lg": None, "h": [], "p": []}
    runs = [(g["away"]["score"], g["home"]["score"]) for g in games if core.is_final(g) and not g.get("ff") and g["id"] in hit]
    sides = sum(len([s for s in hit[g["id"]] if s in teams]) for g in games if g["id"] in hit)
    rpa = sum(map(sum, runs)) / (2 * len(runs)) / (tot[0] / max(1, sides))        # runs per plate appearance
    ob = lambda v: (v[2] + v[3]) / max(1, v[1] + v[3] + v[4])
    lgv = bat_runs(tot) / tot[0]
    scale = ob(tot) / lgv                                                        # wOBA reads like on-base percentage
    lgx = sum(p["x"] for p in H.values()) / tot[0]
    lgf, lgfx = fip_runs(pt) / pt[1], sum(p["x"] for p in S.values()) / pt[1]
    era = 7 * pt[7] / pt[0]
    const = era - 7 * fip_runs(pt) / pt[0]
    h_out, p_out = [], []
    for (sid, a), p in H.items():
        pa, ab, h, bb, sf, d, t, hr, hbp, k, roe, sb, cs = v = p["v"]
        if pa < MIN_PA:
            continue
        raa = bat_runs(v) - lgv * pa + (p["x"] - lgx * pa)                       # runs above average, opponent-adjusted
        tb = h + d + 2 * t + 3 * hr
        war = (raa + STEAL * sb - CAUGHT * cs + SUB_HIT * pa) / RUNS_PER_WIN
        h_out.append([a, p["n"], sid, p["g"], pa, ab, h, tb, bb, sf, hr, k, sb, round(bat_runs(v) / pa * scale, 3),
                      round(100 * (raa / pa + rpa) / rpa), round(war, 2), bb - hbp])
    for (sid, a), p in S.items():
        ip, bf, h, bb, hb, k, hr, er = v = p["v"]
        if bf < MIN_BF or not ip:
            continue
        saved = lgf * bf - fip_runs(v) + (p["x"] - lgfx * bf)
        war = (saved + SUB_PIT * bf) / RUNS_PER_WIN
        p_out.append([a, p["n"], sid, p["g"], p["gs"], round(ip, 2), int(bf), int(h), int(bb), int(hb), int(k), int(hr), int(er),
                      round(7 * fip_runs(v) / ip + const, 2), max(0, round(100 * (rpa - saved / bf) / rpa)), round(war, 2)])
    h_out.sort(key=lambda r: -r[15]); p_out.sort(key=lambda r: -r[-1])
    return {"lg": {"woba": round(ob(tot), 3), "rpa": round(rpa, 4), "era": round(era, 2), "k": round(tot[9] / tot[0], 3), "bb": round((tot[3] - tot[8]) / tot[0], 3),
                   "games": len(runs)}, "h": h_out, "p": p_out}


def main():
    assert BASEBALL, "set COPOM_GENDER=baseball or softball"
    teams, games, _ = core.load()
    meta = json.load(open(os.path.join(OUT, "data.json")))["meta"]
    out = build(teams, games, core.load_json(f"batting_{SEASON}.json", {}), core.load_json(f"pitching_{SEASON}.json", {}), meta["O"], meta["D"])
    json.dump(out, open(os.path.join(OUT, "players.json"), "w"), separators=(",", ":"))
    print(f"{len(out['h'])} hitters, {len(out['p'])} pitchers; league {out['lg']}")


if __name__ == "__main__":
    main()
