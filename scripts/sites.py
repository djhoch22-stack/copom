#!/usr/bin/env python3
"""Game sites (home / neutral) from every team's MaxPreps schedule page.

Each schedule row shows the team's side ("vs" = home or neutral, "@" = away) and
marks tournament games with ***. A game is NEUTRAL when both Colorado teams list it
as "vs" (a tournament host lists "vs" and its guest lists "@", so the host keeps
home court). Writes data/sites.json: {contest_id: {"n": 0|1, "t": tournament name}}.
"""
import json, os, re, sys, time, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrape import get, DATA
from config import BASEBALL

ROW_RE = re.compile(r'<tr class="[^"]*">(.*?)</tr>', re.S)
CID_RE = re.compile(r'\?c=([0-9a-f-]{36})')
HAT_RE = re.compile(r'<span class="hat">(vs|@)</span>')
# RSC payload: ...,"<contestId>","<modified>",bool,bool,"<location>",... (location = tournament/site name)
LOC_RE = re.compile(r'\\"([0-9a-f-]{36})\\",\\"\d{4}-\d\d-\d\dT[\d:]+\\",(?:true|false),(?:true|false),\\"((?:[^"\\]|\\\\.)*)\\"')


def scrape_team(url):
    h = get(url.rstrip("/") + "/schedule/")
    out = {}
    for row in ROW_RE.findall(h):
        c = CID_RE.search(row); hat = HAT_RE.search(row)
        if c and hat:
            out[c.group(1)] = {"hat": hat.group(1), "tour": "***" in row}
    locs = {cid: html.unescape(loc).strip() for cid, loc in LOC_RE.findall(h)}
    return out, locs


def main():
    teams = json.load(open(os.path.join(DATA, "teams.json")))
    path = os.path.join(DATA, "sites.json")
    sites = json.load(open(path)) if os.path.exists(path) else {}
    seen = {}   # contest -> list of (team, hat, tour)
    loc_all = {}
    ok = 0
    for i, (tid, t) in enumerate(sorted(teams.items(), key=lambda x: x[1]["name"])):
        if not t.get("link"):
            continue
        try:
            rows, locs = scrape_team(t["link"])
            ok += 1
        except Exception as e:
            print(f"  skip {t['name']}: {e}", file=sys.stderr)
            continue
        for cid, r in rows.items():
            seen.setdefault(cid, []).append((tid, r["hat"], r["tour"]))
        loc_all.update(locs)
        if i % 50 == 0:
            print(f"  {i}/{len(teams)} {t['name']}", file=sys.stderr)
        time.sleep(1.0)
    changed = 0
    for cid, lst in seen.items():
        hats = {h for _, h, _ in lst}
        tour = any(tr for _, _, tr in lst)
        if len(lst) >= 2:
            n = 1 if hats == {"vs"} else 0
        else:
            # only one Colorado schedule lists it (opponent out of state / unclassified): neutral only if
            # it's a tournament game listed as "vs" away from this team's own gym is unknowable -> keep 0
            # (baseball: treat those as neutral; they are nearly all spring-break trips)
            n = 1 if BASEBALL and tour else 0
        rec = {"n": n, "t": loc_all.get(cid, "") if tour else ""}
        if sites.get(cid) != rec:
            changed += 1
        sites[cid] = rec
    json.dump(sites, open(path, "w"), indent=0, sort_keys=True)
    print(f"{ok} schedules, {len(seen)} games, {sum(v['n'] for v in sites.values())} neutral, {changed} changed")


if __name__ == "__main__":
    main()
