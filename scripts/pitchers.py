#!/usr/bin/env python3
"""Baseball pitchers for the matchup page: reads each game's MaxPreps stats page (new games only),
rates every pitcher against his own staff, and writes <OUT>/pitchers.json.

Rating: walks, hit batters and strikeouts per batter faced, in runs, adjusted for the lineups faced
and pulled toward the team's staff average by SHRINK batters. "edge" is how many runs per batter
better than his staff he is. The team ratings already include an average starter, so the edge
is measured from the average starter's edge (EDGE_AVG) and moves the OPPONENT's score only.

EFFECT was learned on 2026 games before Apr 15 and tested on 1,221 later ones: winners 77.5% -> 78.5%,
log loss 0.4305 -> 0.4238. The same edge had no effect on the pitcher's own team's runs.

Run after model.py. Needs COPOM_GENDER=baseball.
"""
import datetime as dt, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from config import BASEBALL, DATA, OUT, SEASON
from scrape import get

SHRINK = 250.0           # batters faced
EFFECT = 57.0            # square-root run scale per unit of edge
EDGE_AVG = 0.003         # average edge of the pitchers who start games
OFFENSE = 0.012          # runs per batter expected per point of opponent offense rating
RETRY_DAYS = 7           # stats are often entered days late: recheck games this recent
STORE = os.path.join(DATA, f"pitching_{SEASON}.json")
DECODE = json.JSONDecoder()
FIELDS = {"BattersFaced": "bf", "InningsPitchedDecimal": "ip", "NumberOfPitches": "p", "BattersStruckOut": "k",
          "BaseOnBallsAgainst": "bb", "HitBatter": "hb", "HitsAgainst": "h", "Start": "gs"}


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


def update_store(teams, games, today):
    store = json.load(open(STORE)) if os.path.exists(STORE) else {}
    path = {t["link"].split("maxpreps.com/")[1].split("/baseball")[0]: s for s, t in teams.items()}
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
        return g, lines(tables(page), path)

    new = [g for g in games if todo(g)]
    with ThreadPoolExecutor(4) as ex:
        for g, r in ex.map(fetch, new):
            if r is not None:
                store[g["id"]] = r
    json.dump(store, open(STORE, "w"), separators=(",", ":"))
    print(f"{len(new)} game pages checked; {sum(1 for v in store.values() if v)} games with pitching")
    return store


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


def main():
    assert BASEBALL, "set COPOM_GENDER=baseball"
    teams, games, _ = core.load()
    site = json.load(open(os.path.join(OUT, "data.json")))["meta"]
    store = update_store(teams, games, dt.date.fromisoformat(site["asof"]))
    out = build(teams, games, store, site["O"])
    json.dump(out, open(os.path.join(OUT, "pitchers.json"), "w"), separators=(",", ":"))
    print(f"{len(out)} teams, {sum(map(len, out.values()))} pitchers")


if __name__ == "__main__":
    main()
