#!/usr/bin/env python3
"""Build a finished season's games, teams and sites from every team's MaxPreps schedule page.

MaxPreps' daily scoreboards only serve the current season, so scrape.py can't collect a past
one. Team schedule pages keep every season. Writes the same files scrape.py and sites.py do:
data/<sport>/games_<season>.json, teams.json and sites.json. Pages are cached in data/cache/.
"""
import html, json, os, re, sys, time, uuid
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import CLASSES, SEASON, SEASONS, mp
from scrape import DATA, CACHE, SEASON_SLUG, get, next_data

START, END = SEASONS[SEASON]["start"].isoformat(), SEASONS[SEASON]["end"].isoformat()
PAGES = os.path.join(CACHE, "schedules_" + SEASON)
os.makedirs(PAGES, exist_ok=True)
ROW_RE = re.compile(r'<tr class="[^"]*"><td><a aria-label.*?</tr>', re.S)
CLASS_BY_ID = {v: k for k, v in CLASSES.items()}


def cached(name, url):
    p = os.path.join(PAGES, name + ".html")
    if not os.path.exists(p):
        h = get(url)
        open(p, "w").write(h)
        time.sleep(0.5)
    return open(p).read()


def full(link):
    """MaxPreps leaves the year out of its newest season's links; add it so every season's look alike."""
    if not link or "/local/" in link or re.search(r"/\d\d-\d\d/", link):
        return link
    return re.sub(r"(/schedule)?/?$", "", link) + f"/{SEASON_SLUG}/schedule/"


def one(pat, s, default=""):
    m = re.search(pat, s, re.S)
    return html.unescape(m.group(1)) if m else default


def main():
    # every ranked team, from the season's statewide rankings
    listed, page = {}, 1
    while True:
        rl = next_data(cached(f"rankings_{page}", mp("co", f"{SEASON_SLUG}/rankings/{page}/")))["rankingsListData"]
        for r in rl.get("rankings") or []:
            r["teamLink"] = full(r["teamLink"])
            listed[r["schoolId"]] = r
        if not rl.get("rankings") or len(listed) >= (rl.get("totalCount") or 0):
            break
        page += 1
    # an old-style /local/ link means MaxPreps no longer has the page; the team's opponents still list its games
    with ThreadPoolExecutor(3) as ex:
        pages = dict(zip(listed, ex.map(lambda kv: "" if "/local/" in kv[1]["teamLink"] else cached(kv[0], kv[1]["teamLink"]), listed.items())))

    teams, league_ids, no_class = {}, {}, []
    for sid, r in listed.items():
        h = pages[sid]
        cls = CLASS_BY_ID.get(one(r'/%s/class/[^"\\]*statedivisionid=([0-9a-f-]{36})' % SEASON_SLUG, h))
        if not cls:
            no_class.append(r["schoolName"]); continue
        lid = one(r'/%s/league/[^"\\]*leagueid=([0-9a-f-]{36})' % SEASON_SLUG, h)
        teams[sid] = {"id": sid, "name": r["schoolName"], "cls": cls, "league": lid or None,
                      "mascot": (r.get("schoolMascotUrl") or "").split("?")[0],
                      "link": r["teamLink"].split(SEASON_SLUG)[0]}
        if lid:
            league_ids[lid] = one(r'(https://www.maxpreps.com/[^"\\]*/league/[^"\\]*leagueid=%s)' % lid, h)

    for lid, url in league_ids.items():
        h = cached("league_" + lid, url)
        league_ids[lid] = re.sub(r"\s+", " ", one(r'"name":"(\dA[^"]*)"', h)).strip()
    for t in teams.values():
        t["league"] = league_ids.get(t["league"])
        if t["league"] == "Freelance":
            t["league"] = None

    # opponents without a Colorado page of their own are identified by their schedule link
    by_path = {re.sub(r"^https://www\.maxpreps\.com", "", r["teamLink"]): s for s, r in listed.items()}
    games, sites, odd = {}, {}, []
    for sid in listed:
        for tr in ROW_RE.findall(pages[sid]):
            cid, url = one(r"\?c=([0-9a-f-]{36})", tr), one(r'href="([^"]*/game/[^"]*)"', tr)
            dm = re.search(r"/(\d+)-(\d+)-(\d{4})/", url)
            dm = dm and (dm[3], dm[1], dm[2])
            if not cid:                       # a game against a team with an old-style page: no year in the link
                cid, url = one(r"contestid=([0-9a-f-]{36})", tr), one(r'href="(/local/contest/[^"]*)"', tr)
                md = re.search(r'aria-label="(\d+)/(\d+) ', tr)
                dm = md and (int(SEASON[:4]) + (int(md[1]) < 7), md[1], md[2])
            if not cid or not dm:
                continue
            date = f"{dm[0]}-{int(dm[1]):02d}-{int(dm[2]):02d}"
            if not START <= date <= END:
                continue
            opath = full(one(r'OpponentLink[^>]*href="([^"]*)"', tr))
            osid = by_path.get(opath) or one(r"/school-mascot/\w/\w/\w/([0-9a-f-]{36})", tr) or str(uuid.uuid5(uuid.NAMESPACE_URL, opath or cid))
            raw = one(r'class="name">([^<]*)', tr)
            hat = one(r'class="hat">([^<]*)', tr).strip()
            res, sm = one(r'class="result (\w)">', tr), re.match(r"(\d+)-(\d+)", one(r'class="score">([^<]*)<', tr))
            g = games.setdefault(cid, {"id": cid, "date": date, "url": "https://www.maxpreps.com" + url if url.startswith("/") else url,
                                       "interstate": "/inter-state/" in url, "sides": {}, "opp": {}, "score": None, "ff": False})
            g["ff"] |= bool(re.search(r"\(FF\)|forfeit", tr, re.I))
            g["sides"][sid] = hat
            g["opp"][sid] = (osid, raw.replace("*", "").strip(), "***" in raw)
            if sm:
                hi, lo = sorted((int(sm.group(1)), int(sm.group(2))), reverse=True)
                if hi == lo and res in ("W", "L") and (hi == 0 or re.search(r"\(FF\)|forfeit", tr, re.I)):
                    hi, lo, g["ff"] = 2, 0, True    # a forfeit entered as 0-0: use the official 2-0 so the winner gets the win
                sc = {sid: lo, osid: hi} if res == "L" else {sid: hi, osid: lo}
                if g["score"] and g["score"] != sc:
                    odd.append(cid)
                g["score"] = sc
    out = []
    for g in games.values():
        first = sorted(g["sides"])[0]
        other = g["opp"][first][0]
        # home = the side whose opponent lists "@", or the only listed side unless it lists "@"
        at = [s for s, hat in g["sides"].items() if hat == "@"]
        away = at[0] if at else other
        home = first if away == other else other
        name = lambda s: listed[s]["schoolName"] if s in listed else next((n for o, n, _ in g["opp"].values() if o == s), "")
        sc = g["score"] or {}
        out.append({"id": g["id"], "date": g["date"], "state": "boxscore" if sc else "unknown", "details": "Final" if sc else "",
                    "url": g["url"], "interstate": g["interstate"], **({"ff": True} if g["ff"] else {}),
                    "away": {"sid": away, "name": name(away), "score": sc.get(away)},
                    "home": {"sid": home, "name": name(home), "score": sc.get(home)}})
        hats = set(g["sides"].values())
        sites[g["id"]] = {"n": 1 if (hats == {"vs"} if len(g["sides"]) == 2 else any(t for _, _, t in g["opp"].values())) else 0, "t": ""}
    out.sort(key=lambda g: (g["date"], g["id"]))
    json.dump(out, open(os.path.join(DATA, f"games_{SEASON}.json"), "w"), indent=1)
    json.dump(teams, open(os.path.join(DATA, "teams.json"), "w"), indent=1)
    json.dump(sites, open(os.path.join(DATA, "sites.json"), "w"), indent=0, sort_keys=True)
    print(f"{len(teams)} teams, {sum(1 for t in teams.values() if t['league'])} with a league, no class: {no_class}")
    print(f"{len(out)} games, {sum(g['state'] == 'boxscore' for g in out)} with scores, {sum(bool(g.get('ff')) for g in out)} forfeits, "
          f"{sum(s['n'] for s in sites.values())} neutral, {len(odd)} where the two schedules disagree on the score")


if __name__ == "__main__":
    main()
