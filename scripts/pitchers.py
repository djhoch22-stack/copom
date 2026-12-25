#!/usr/bin/env python3
"""Baseball and softball pitchers and hitters for the matchup page: reads each game's MaxPreps stats page (new games only),
rates every pitcher against his own staff and every hitter against his own team, and writes
<OUT>/pitchers.json and <OUT>/lineups.json.

Pitchers: walks, hit batters and strikeouts per batter faced, in runs, adjusted for the lineups faced
and pulled toward the team's staff average by SHRINK batters. "edge" is how many runs per batter
better than his staff he is. The team ratings already include an average starter, so the edge
is measured from the average starter's edge (EDGE_AVG) and moves the OPPONENT's score only.

EFFECT was learned on 2026 games before Apr 15 and tested on 1,221 later ones: winners 77.5% -> 78.5%,
log loss 0.4305 -> 0.4238. The same edge had no effect on the pitcher's own team's runs.

Hitters: runs above an out per plate appearance (WEIGHTS), pulled by BAT_SHRINK plate appearances
toward what hitters with that much playing time usually do (subs hit well below the team average). LINEUP turns a lineup's average edge over the usual nine into runs.

Run after model.py. Needs COPOM_GENDER=baseball or softball.
"""
import datetime as dt, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from config import BASEBALL, DATA, OUT, SEASON, SOFTBALL, SPORT
from scrape import get

SHRINK = 250.0           # batters faced
EFFECT = 57.0            # square-root run scale per unit of edge
EDGE_AVG = 0.003         # average edge of the pitchers who start games
OFFENSE = 0.012          # runs per batter expected per point of opponent offense rating
RETRY_DAYS = 7           # stats are often entered days late: recheck games this recent
BAT_SHRINK = 60.0        # plate appearances
BENCH, REGULAR = -0.094, 0.112   # starting point vs the team average: BENCH + REGULAR * share of an everyday hitter's plate appearances
LINEUP = 20.0            # square-root run scale per unit of average lineup edge, measured from games regulars missed
WEIGHTS = {"Hits": .70, "Doubles": .30, "Triples": .57, "HomeRuns": .95, "BaseOnBalls": .55, "HitByPitch": .55, "ReachedOnError": .35}
if SOFTBALL:             # measured on 2021-2026 softball: aces throw two-thirds of the innings, so a named starter moves a game less
    SHRINK, EFFECT, EDGE_AVG = 120.0, 36.0, 0.0033     # each season tested with the effect learned on the others: winners 82.8% -> 83.3%
    BENCH, REGULAR, LINEUP = -0.124, 0.147, 29.0
USUAL_GAMES = 10         # the usual nine: most plate appearances over the team's last games
STORE = os.path.join(DATA, f"pitching_{SEASON}.json")
BATS = os.path.join(DATA, f"batting_{SEASON}.json")
DECODE = json.JSONDecoder()
FIELDS = {"BattersFaced": "bf", "InningsPitchedDecimal": "ip", "NumberOfPitches": "p", "BattersStruckOut": "k",
          "BaseOnBallsAgainst": "bb", "HitBatter": "hb", "HitsAgainst": "h", "Start": "gs",
          "HomeRunsAgainst": "hr", "RunsAgainst": "r", "EarnedRuns": "er"}


def tables(page):
    """Both teams' stat tables: [(column names, [(values, athlete link)])]. They sit in the page's script data."""
    f = "".join(json.loads('"' + x + '"') for x in re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)</script>', page, re.S))
    out = []
    for m in re.finditer(r'"columns":(?=\[\{"name":)', f):
        cols, end = DECODE.raw_decode(f, m.end())
        if not f.startswith(',"rows":', end):
            continue
        rows, _ = DECODE.raw_decode(f, end + 8)
        out.append(([c["name"] for c in cols],
                    [([c["value"] for c in r["columns"]], next((c["href"] for c in r["columns"] if c.get("href")), None)) for r in rows]))
    return out


def lines(tabs, path):
    """{school id: {athlete id: {n, bf, ip, ...}}} for everyone who pitched. ip is in outs / 3."""
    res = {}
    for cols, rows in tabs:
        if not {"EarnedRunAverage", "InningsPitchedDecimal", "NumberOfPitches"} & set(cols):
            continue
        for vals, href in rows:
            m = re.search(r"maxpreps\.com/(.*?)/athletes/.*careerid=(\w+)", href or "")
            sid = path.get(m[1]) if m else None
            if not sid:
                continue
            rec = res.setdefault(sid, {}).setdefault(m[2], {})
            for c, v in zip(cols, vals):
                if c == "Name":
                    rec["n"] = v
                elif c in FIELDS and v not in (None, ""):
                    try:
                        rec[FIELDS[c]] = float(v)
                    except ValueError:
                        pass
    for staff in res.values():
        for a, r in list(staff.items()):
            if "ip" in r:                                   # 4.2 means 4 and two thirds
                r["ip"] = round(int(r["ip"]) + (r["ip"] - int(r["ip"])) * 10 / 3, 2)
            if not r.get("bf") and r.get("ip"):
                r["bf"] = round(3 * r["ip"] + r.get("h", 0) + r.get("bb", 0))
            if not (r.get("bf") or r.get("p")):
                del staff[a]
    return {s: v for s, v in res.items() if v}


def bats(tabs, path):
    """{school id: {athlete id: [name, plate appearances, run value, at-bats, hits, walks + hit by pitch, sac flies,
    doubles, triples, home runs, hit by pitch, strikeouts, reached on error, steals, caught stealing]}} (the second row is for players.py)"""
    raw = {}
    for cols, rows in tabs:
        if not {"PlateAppearances", "SacrificeFly", "StolenBase"} & set(cols):
            continue
        for vals, href in rows:
            m = re.search(r"maxpreps\.com/(.*?)/athletes/.*careerid=(\w+)", href or "")
            sid = path.get(m[1]) if m else None
            if sid:
                raw.setdefault(sid, {}).setdefault(m[2], {}).update({c: v for c, v in zip(cols, vals) if v not in (None, "")})
    res = {}
    for sid, team in raw.items():
        for a, r in team.items():
            def f(c):
                try:
                    return float(r.get(c) or 0)
                except ValueError:
                    return 0.0
            ab, h, bb, sf = f("AtBats"), f("Hits"), f("BaseOnBalls") + f("HitByPitch"), f("SacrificeFly")
            pa = f("PlateAppearances") or ab + bb + sf + f("SacrificeBunt")
            if pa:
                res.setdefault(sid, {})[a] = [r.get("Name", ""), int(pa), round(sum(w * f(c) for c, w in WEIGHTS.items()), 2), int(ab), int(h), int(bb), int(sf),
                                              *(int(f(c)) for c in ("Doubles", "Triples", "HomeRuns", "HitByPitch", "StruckOut", "ReachedOnError", "StolenBase")),
                                              max(0, int(f("StolenBaseAttempts") - f("StolenBase")))]
    return res


def update_store(teams, games, today):
    store = json.load(open(STORE)) if os.path.exists(STORE) else {}
    hit = json.load(open(BATS)) if os.path.exists(BATS) else {}
    path = {t["link"].split("maxpreps.com/")[1].split("/" + SPORT)[0]: s for s, t in teams.items()}
    recent = (today - dt.timedelta(days=RETRY_DAYS)).isoformat()

    def todo(g):
        if not core.is_final(g) or g.get("ff"):
            return False
        have = store.get(g["id"])
        sides = sum(g[s]["sid"] in teams for s in ("away", "home"))
        return sides and (have is None or (len(have) < sides and g["date"] >= recent))

    def fetch(g):
        try:
            page = get(g["url"] + "&tab=Stats")
        except Exception as e:
            print(f"  {g['url']}: {e}", file=sys.stderr)
            return g, None
        time.sleep(0.25)
        tabs = tables(page)
        return g, (lines(tabs, path), bats(tabs, path))

    new = [g for g in games if todo(g)]
    with ThreadPoolExecutor(4) as ex:
        for g, r in ex.map(fetch, new):
            if r is not None:
                store[g["id"]], hit[g["id"]] = r
    json.dump(store, open(STORE, "w"), separators=(",", ":"))
    json.dump(hit, open(BATS, "w"), separators=(",", ":"))
    print(f"{len(new)} game pages checked; {sum(1 for v in store.values() if v)} games with pitching")
    return store, hit


def build(teams, games, store, offense):
    """{team id: [pitcher, ...]} most innings first. offense = {team id: offense rating}."""
    P = {}
    for g in sorted((g for g in games if g["id"] in store), key=lambda g: g["date"]):
        for sid, opp in ((g["away"]["sid"], g["home"]["sid"]), (g["home"]["sid"], g["away"]["sid"])):
            staff = store[g["id"]].get(sid)
            if not staff or sid not in teams:
                continue
            marked = [a for a, r in staff.items() if r.get("gs") == 1]
            starter = marked[0] if len(marked) == 1 else max(staff, key=lambda a: (staff[a].get("p", 0), staff[a].get("bf", 0)))
            for a, r in staff.items():
                p = P.setdefault(sid, {}).setdefault(a, {"n": "", "gs": 0, "ip": 0.0, "bf": 0.0, "k": 0, "bb": 0, "v": 0.0, "o": []})
                bf = r.get("bf", 0)
                p["n"] = r.get("n") or p["n"]
                p["gs"] += a == starter
                p["ip"] += r.get("ip", 0); p["bf"] += bf; p["k"] += r.get("k", 0); p["bb"] += r.get("bb", 0)
                if bf:
                    p["v"] += .33 * (r.get("bb", 0) + r.get("hb", 0)) - .25 * r.get("k", 0) - bf * offense.get(opp, 0.0) * OFFENSE
                p["o"].append([g["date"], int(r["p"]) if r.get("p") else None])
    out = {}
    for sid, staff in P.items():
        bf = sum(p["bf"] for p in staff.values())
        if not bf:
            continue
        avg = sum(p["v"] for p in staff.values()) / bf
        out[sid] = [{"id": a, "n": p["n"], "gs": p["gs"], "ip": round(p["ip"], 1), "k": int(p["k"]), "bb": int(p["bb"]),
                     "e": round(EFFECT * (avg - (p["v"] + SHRINK * avg) / (p["bf"] + SHRINK) - EDGE_AVG), 3), "o": p["o"]}
                    for a, p in sorted(staff.items(), key=lambda kv: -kv[1]["ip"])]
    return out


def build_lineups(teams, games, hit):
    """{"w": LINEUP, "t": {team id: [hitter, ...]}} most plate appearances first; "u" marks the usual nine."""
    B, recent = {}, {}
    for g in sorted((g for g in games if g["id"] in hit), key=lambda g: g["date"]):
        for sid, team in hit[g["id"]].items():
            if sid not in teams:
                continue
            recent.setdefault(sid, []).append(team)
            for a, (n, *v) in team.items():
                b = B.setdefault(sid, {}).setdefault(a, ["", [0] * 6])
                b[0] = n or b[0]
                b[1] = [x + y for x, y in zip(b[1], v)]
    out = {}
    for sid, team in B.items():
        if len(team) < 9:
            continue
        everyday = sum(b[1][0] for b in team.values()) / 9
        avg = sum(b[1][1] for b in team.values()) / sum(b[1][0] for b in team.values())
        start = lambda pa: avg + BENCH + REGULAR * min(pa / everyday, 1.2)
        pa = {a: sum(g[a][1] for g in recent[sid][-USUAL_GAMES:] if a in g) for a in team}
        usual = set(sorted(team, key=lambda a: (-pa[a], -team[a][1][0]))[:9])
        out[sid] = [{"id": a, "n": n, "pa": v[0], "ab": v[2], "h": v[3], "bb": v[4], "sf": v[5],
                     "r": round((v[1] + BAT_SHRINK * start(v[0])) / (v[0] + BAT_SHRINK) - avg, 4), **({"u": 1} if a in usual else {})}
                    for a, (n, v) in sorted(team.items(), key=lambda kv: -kv[1][1][0])]
    return {"w": LINEUP, "t": out}


def main():
    assert BASEBALL, "set COPOM_GENDER=baseball or softball"
    teams, games, _ = core.load()
    site = json.load(open(os.path.join(OUT, "data.json")))["meta"]
    store, hit = update_store(teams, games, dt.date.fromisoformat(site["asof"]))
    out = build(teams, games, store, site["O"])
    json.dump(out, open(os.path.join(OUT, "pitchers.json"), "w"), separators=(",", ":"))
    lu = build_lineups(teams, games, hit)
    json.dump(lu, open(os.path.join(OUT, "lineups.json"), "w"), separators=(",", ":"))
    print(f"{len(out)} teams, {sum(map(len, out.values()))} pitchers; {len(lu['t'])} teams, {sum(map(len, lu['t'].values()))} hitters")


if __name__ == "__main__":
    main()
