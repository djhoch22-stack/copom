#!/usr/bin/env python3
"""Scrape Colorado boys or girls (COPOM_GENDER) varsity basketball teams (by class) and every game
(final + scheduled) for a season from MaxPreps' public pages.

Writes data/raw_teams.json and data/raw_games.json. Date pages are cached in
data/cache/ so re-runs only refetch recent/future days.
"""
import json, os, re, sys, time, html, base64, uuid, datetime as dt, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
from config import ROOT, DATA, SEASONS, CLASSES, GENDER, mp
CACHE = os.path.join(DATA, "cache")
os.makedirs(CACHE, exist_ok=True)

SEASON = sys.argv[1] if len(sys.argv) > 1 else config.SEASON
SSID = SEASONS[SEASON]["ssid"]
SEASON_START, SEASON_END = SEASONS[SEASON]["start"], SEASONS[SEASON]["end"]
SEASON_SLUG = SEASON[2:4] + "-" + SEASON[5:7]     # "26-27"
SEASON_PREFIX = str(SEASON_START.year)          # cache files for this season start with e.g. "2026-1" / "2027-"
ZERO = "00000000-0000-0000-0000-000000000000"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))


def next_data(h):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', h, re.S)
    return json.loads(m.group(1))["props"]["pageProps"] if m else None


def scrape_teams():
    """Class membership from each class standings hub; league membership from each league hub."""
    teams = {}
    for cls, did in CLASSES.items():
        pp = next_data(get(mp("co", f"{SEASON_SLUG}/class/x/?statedivisionid={did}")))
        rows = pp["layoutProps"]["tableData"]
        for r in rows:
            teams[r["schoolId"]] = {
                "id": r["schoolId"], "name": r["schoolName"], "cls": cls, "league": None,
                "mascot": (r.get("schoolMascotUrl") or "").split("?")[0],
                "link": r.get("teamCanonicalUrl", ""),
            }
        print(f"  {cls}: {len(rows)}", file=sys.stderr)
        time.sleep(1)
    # leagues: union of league dropdowns across cached date pages
    leagues = {}
    for f in sorted(os.listdir(CACHE)):
        if not f.startswith(SEASON_PREFIX):
            continue
        for lid, name in re.findall(r'<option value="([0-9a-f-]{36})" data-qsb="ssid=%s" >([^<]+)<' % SSID, open(os.path.join(CACHE, f)).read()):
            leagues[lid] = html.unescape(name)
    for lid, name in sorted(leagues.items(), key=lambda x: x[1]):
        if name in ("Freelance",):
            continue
        pp = next_data(get(mp("co", f"{SEASON_SLUG}/league/x/?leagueid={lid}")))
        rows = (pp or {}).get("layoutProps", {}).get("tableData") or []
        for r in rows:
            t = teams.get(r["schoolId"])
            if t:
                t["league"] = name
        print(f"  league {name}: {len(rows)}", file=sys.stderr)
        time.sleep(1)
    return teams


GAME_RE = re.compile(
    r'<li class="c" data-teams="([^"]*)"[^>]*data-contest-id="([^"]+)"\s*>'
    r'<div class="contest-box-item" data-contest-state="([^"]*)"[^>]*>'
    r'<(?:a href="([^"]*)"|span)[^>]*>\s*<ul class="teams" >((?:(?!</ul>).)*)</ul>'
    r'(?:\s*<div class="details" >(.*?)</div>)?', re.S)     # no details box = no start time yet
TEAM_RE = re.compile(
    r'<li data-result="(\d)"[^>]*>(?:<div class="score" >(\d+)</div>)?(?:<div class="record" >[^<]*</div>)?'
    r'(?:<span class="(?:image|letter)"[^>]*>[^<]*</span>)?'
    r'\s*<div class="name" >(?:<span class="rank" >[^<]*</span>)?\s*([^<]*)</div>', re.S)


def scrape_day(d, use_cache):
    path = os.path.join(CACHE, d.isoformat() + ".html")
    if use_cache and os.path.exists(path):
        h = open(path).read()
    else:
        h = get(mp("co", f"scores/?date={d.month}/{d.day}/{d.year}"))
        open(path, "w").write(h)
        time.sleep(1.2)
    games = []
    for m in GAME_RE.finditer(h):
        tids, cid, state, href, body, details = m.groups()
        ts = TEAM_RE.findall(body)
        if len(ts) != 2:
            continue
        side = []
        # data-teams holds the two school GUIDs (little-endian base64), in reverse display order
        sids = [str(uuid.UUID(bytes_le=base64.urlsafe_b64decode(x + "=="))) for x in tids.split(",")][::-1]
        if len(sids) != 2 or ZERO in sids:
            continue
        for (res, score, name), sid in zip(ts, sids):
            side.append({"sid": sid, "name": html.unescape(name.strip()),
                         "score": int(score) if score else None})
        details = re.sub(r"<[^>]+>", " ", details or "")
        details = re.sub(r"\s+", " ", html.unescape(details)).strip()
        # MaxPreps serves another day's scoreboard for dates with no games, so trust the date in
        # the game's own URL (/12-27-2026/ or /1-2-2027/) and drop games from other dates.
        um = re.search(r"/(\d{1,2})-(\d{1,2})-(\d{4})/", href or "")
        if um:
            gdate = dt.date(int(um.group(3)), int(um.group(1)), int(um.group(2)))
            if gdate != d:
                continue
        games.append({
            "id": cid, "date": d.isoformat(), "state": state, "details": details,
            "url": html.unescape(href or ""), "interstate": "/inter-state/" in href,
            "away": side[0], "home": side[1],
        })
    return games


def main():
    today = dt.date.today()
    games = {}
    d = SEASON_START
    while d <= SEASON_END:
        # past days older than 10 days are stable -> cached; recent + future refetch
        use_cache = (today - d).days > 10
        for g in scrape_day(d, use_cache):
            games[g["id"]] = g
        d += dt.timedelta(days=1)
        if d.day == 1:
            print(f"  through {d}", file=sys.stderr)
    # Games just entered on MaxPreps: a team's page shows them hours before the daily scoreboards do.
    # Used only through "until", and only while the scoreboards don't have the game yet.
    path = os.path.join(ROOT, "scripts", "added_games.json")
    added = json.load(open(path)).get(GENDER, {}) if os.path.exists(path) else {}
    if today.isoformat() <= added.get("until", ""):
        for g in added["games"]:
            if g["date"].startswith(SEASON_PREFIX) and g["id"] not in games:
                games[g["id"]] = g
                print(f"  added from team page: {g['away']['name']} at {g['home']['name']} {g['date']}", file=sys.stderr)
    print(f"{len(games)} games", file=sys.stderr)
    json.dump(sorted(games.values(), key=lambda g: (g["date"], g["id"])),
              open(os.path.join(DATA, f"games_{SEASON}.json"), "w"), indent=1)
    if SEASON == config.SEASON:
        print("teams…", file=sys.stderr)
        teams = scrape_teams()
        if config.BASEBALL:          # MaxPreps lists schools without a team; keep the ones with games
            playing = {g[s]["sid"] for g in games.values() for s in ("away", "home")}
            teams = {i: t for i, t in teams.items() if i in playing}
        print(f"{len(teams)} teams, {sum(1 for t in teams.values() if t['league'])} with league", file=sys.stderr)
        json.dump(teams, open(os.path.join(DATA, "teams.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
