#!/usr/bin/env python3
"""Class years (Fr., So., Jr., Sr.) from every team's MaxPreps roster page for a season -> data/.../rosters.json:
{school id: {athlete id: grade 9-12}}. Athlete ids match pitchers.py's box scores. Used to take graduated
seniors out of the next season's starting ratings. Run once per finished season (COPOM_SEASON=2025-26);
start.py refreshes the live season's and also saves newcomers.json, the names of players new to a school ("R. Smith").
"""
import html, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import DATA, PAST, PRIOR_SEASON
from scrape import SEASON_SLUG, get

GRADE = {"Fr.": 9, "So.": 10, "Jr.": 11, "Sr.": 12}
WORKERS = 3


def grades(page):
    out = {}
    for tr in re.findall(r"<tr\b.*?</tr>", page, re.S):
        a, g = re.search(r"careerid=(\w+)", tr), re.search(r"<td[^>]*>(Fr|So|Jr|Sr)\.</td>", tr)
        if a and g:
            out[a[1]] = GRADE[g[1] + "."]
    return out


def names(page):
    """{athlete id: "R. Smith"}, written the way box scores write names."""
    out = {}
    for a, n in re.findall(r'careerid=(\w+)"[^>]*>([^<]+)<', page):
        first, _, rest = html.unescape(n).strip().partition(" ")
        if rest:
            out[a] = f"{first[0]}. {rest.strip()}"
    return out


def main(refresh=False):
    teams = json.load(open(os.path.join(DATA, "teams.json")))
    path = os.path.join(DATA, "rosters.json")
    have = json.load(open(path)) if os.path.exists(path) else {}
    last_path = os.path.join(DATA, PRIOR_SEASON, "rosters.json")
    last = json.load(open(last_path)) if not PAST and os.path.exists(last_path) else None
    new_path = os.path.join(DATA, "newcomers.json")
    new = json.load(open(new_path)) if last is not None and os.path.exists(new_path) else {}

    def one(sid):
        try:
            page = get(f"{teams[sid]['link'].rstrip('/')}/{SEASON_SLUG}/roster/")
        except Exception as e:
            print(f"  {teams[sid]['name']}: {e}", file=sys.stderr)
            return sid, None, None
        time.sleep(0.3)
        return sid, grades(page), names(page)

    with ThreadPoolExecutor(WORKERS) as ex:
        for sid, g, nm in ex.map(one, [s for s in teams if refresh or s not in have]):
            if g is None or (not g and have.get(sid)):      # page down, or a roster that vanished: keep what we had
                continue
            have[sid] = g
            if last is not None:
                new[sid] = {a: nm[a] for a, y in g.items() if y > 9 and a in nm and a not in last.get(sid, {})}
    json.dump(have, open(path, "w"), separators=(",", ":"), sort_keys=True)
    if last is not None:
        json.dump({s: v for s, v in new.items() if v}, open(new_path, "w"), separators=(",", ":"), sort_keys=True)
    n = [len(v) for v in have.values() if v]
    print(f"{len(n)} of {len(teams)} teams list class years; {sum(n)} players, {sum(g == 12 for v in have.values() for g in v.values())} seniors")


if __name__ == "__main__":
    main()
