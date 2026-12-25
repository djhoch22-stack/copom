#!/usr/bin/env python3
"""MaxPreps ratings for opponents outside our classified Colorado set (out-of-state
schools, unclassified Colorado schools), plus Colorado teams' current MaxPreps ratings
for calibrating that scale onto ours. Writes data/outside.json.

For each opponent we guess its state from the game URL slug ("...-johnson-ks"), then
page through that state's MaxPreps rankings (this season, then last season) until it's found.
"""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
from scrape import get, next_data, DATA, SEASON, SEASON_SLUG, mp
from config import BASEBALL, PAST, PRIOR_SEASON

LAST = PRIOR_SEASON[2:4] + "-" + PRIOR_SEASON[5:7] + "/"
# MaxPreps' bare /rankings/ is the season under way; a finished season needs its own path
CUR = SEASON_SLUG + "/" if BASEBALL or PAST else ""
WORKERS = 3 if BASEBALL or PAST else 1          # states fetched at once

PLACEHOLDER = {"varsity opponent", "tba", "opponent", "lprc"}


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def rankings(st, season_path, want, max_pages=80):
    """Page a state's rankings; stop once every wanted school is found. Returns {schoolId: rating}."""
    found, page = {}, 1
    while page <= max_pages:
        url = mp(st, f"{season_path}rankings/{page}/")
        try:
            pp = next_data(get(url))
        except Exception as e:
            print(f"  {st} {season_path or 'current'} p{page}: {e}", file=sys.stderr)
            break
        rl = (pp or {}).get("rankingsListData") or {}
        rows = rl.get("rankings") or []
        for r in rows:
            if r.get("rating") is not None:
                found[r["schoolId"]] = {"rating": r["rating"], "name": r["schoolName"], "record": r.get("overall")}
        total = rl.get("totalCount") or 0
        if not rows or page * 25 >= total or (want is not None and want <= set(found)):
            break
        page += 1
        time.sleep(1)
    return found


def main():
    teams = json.load(open(os.path.join(DATA, "teams.json")))
    games = json.load(open(os.path.join(DATA, f"games_{SEASON}.json")))
    need = {}                                   # sid -> {"name", "states": set}
    for g in games:
        a, h = g["away"], g["home"]
        if (a["sid"] in teams) == (h["sid"] in teams):
            continue
        o = a if a["sid"] not in teams else h
        if o["name"].strip().lower() in PLACEHOLDER:
            continue
        rec = need.setdefault(o["sid"], {"name": o["name"], "states": set()})
        slug = g["url"].split("/game/")[-1].split("/")[0] if "/game/" in g["url"] else ""
        if g["interstate"]:
            sides = [(side, re.search(r"-([a-z]{2})$", side)) for side in slug.split("-vs-")]
            hit = [m.group(1) for side, m in sides if m and side.startswith(slugify(o["name"])[:8])]
            rec["states"].update(hit or [m.group(1) for side, m in sides if m and m.group(1) != "co"])
        else:
            rec["states"].add("co")
    by_state = {}
    for sid, r in need.items():
        for st in (r["states"] or {"co"}):
            by_state.setdefault(st, set()).add(sid)
    print(f"{len(need)} outside opponents across {sorted(by_state)}", file=sys.stderr)

    out = {}
    def fetch(kv):
        st, sids = kv
        cur = rankings(st, CUR, sids)
        missing = sids - set(cur)
        return st, sids, cur, rankings(st, LAST, missing) if missing else {}

    with ThreadPoolExecutor(WORKERS) as ex:
        found = list(ex.map(fetch, sorted(by_state.items())))
    for st, sids, cur, last in found:
        for sid in sids:
            if sid in cur:
                out[sid] = dict(cur[sid], st=st, season="cur")
            elif sid in last:
                out[sid] = dict(last[sid], st=st, season="last")
        print(f"  {st}: {len(sids)} wanted, {sum(1 for s in sids if s in out)} rated", file=sys.stderr)

    # Colorado classified teams' current MaxPreps ratings, to map MaxPreps' scale onto ours
    co_cur = rankings("co", CUR, None)
    co_cur = {k: v["rating"] for k, v in co_cur.items() if k in teams}
    json.dump({"opponents": out, "co_current": co_cur}, open(os.path.join(DATA, "outside.json"), "w"), indent=0)
    print(f"{len(out)}/{len(need)} outside opponents rated; {len(co_cur)} CO calibration teams")


if __name__ == "__main__":
    main()
