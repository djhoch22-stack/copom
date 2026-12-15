#!/usr/bin/env python3
"""Possessions per game from MaxPreps box scores. Each final's Stats tab usually has one
team's totals; possessions are ~equal for both teams, so one side is enough:
    poss = FGA - OReb + TO + 0.44 * FTA
Results are cached in data/boxscores.json. Every final is fetched once; one with no
usable box score yet is re-checked on every run (5 a day) for its first 2 days,
then once a day until it is 14 days old, since scorekeepers often enter stats late.
Values outside a plausible range or with unrecorded (zero) columns are discarded.
"""
import json, os, re, sys, time, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrape import get, DATA, SEASON

EVERY_RUN_DAYS = 2      # game this recent: re-check on every run
GIVE_UP_DAYS = 14       # stop looking after this
POSS_RANGE = (35, 100)


def team_totals(h):
    stats = {}
    for t in re.findall(r"<table.*?</table>", h, re.S):
        heads = [re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<th[^>]*>(.*?)</th>", t, re.S)]
        tot = re.search(r"Team Totals</th>(.*?)</tr>", t, re.S)
        if not tot or "Name" not in heads:
            continue
        vals = [re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", tot.group(1), re.S)]
        cols = heads[heads.index("Name") + 1:]
        for k, v in zip(cols, vals):
            if k in ("FGA", "FTA", "OReb", "TO", "Pts") and k not in stats:
                try:
                    stats[k] = float(v)
                except ValueError:
                    pass
    return stats


def possessions(s):
    if not all(k in s for k in ("FGA", "FTA", "OReb", "TO")):
        return None
    if s["FGA"] <= 0 or s["TO"] <= 0 or s["OReb"] <= 0:      # zero = column not kept by the scorer
        return None
    p = s["FGA"] - s["OReb"] + s["TO"] + 0.44 * s["FTA"]
    return round(p, 1) if POSS_RANGE[0] <= p <= POSS_RANGE[1] else None


def main(limit=None):
    teams = json.load(open(os.path.join(DATA, "teams.json")))
    games = json.load(open(os.path.join(DATA, f"games_{SEASON}.json")))
    path = os.path.join(DATA, "boxscores.json")
    box = json.load(open(path)) if os.path.exists(path) else {}
    today = dt.date.today()
    todo = []
    for g in games:
        if g["state"] != "boxscore" or not g["url"] or g["away"]["score"] is None:
            continue
        if g["away"]["sid"] not in teams and g["home"]["sid"] not in teams:
            continue
        b = box.get(g["id"])
        if b and b.get("poss"):
            continue
        if b:
            age = (today - dt.date.fromisoformat(g["date"])).days
            last = dt.date.fromisoformat(b["checked"][:10])
            if age > GIVE_UP_DAYS or (age > EVERY_RUN_DAYS and last >= today):
                continue
        todo.append(g)
    todo.sort(key=lambda g: g["date"])
    if limit:
        todo = todo[:limit]
    print(f"{len(todo)} games to fetch", file=sys.stderr)
    got = 0
    for i, g in enumerate(todo):
        try:
            s = team_totals(get(g["url"] + "&tab=Stats"))
        except Exception as e:
            print(f"  {g['id'][:8]}: {e}", file=sys.stderr)
            continue
        p = possessions(s)
        prev = box.get(g["id"], {})
        box[g["id"]] = {"poss": p, "checked": today.isoformat(), "checks": prev.get("checks", 0) + 1}
        got += p is not None
        if i % 100 == 0:
            print(f"  {i}/{len(todo)} ({got} with possessions)", file=sys.stderr)
            json.dump(box, open(path, "w"), indent=0, sort_keys=True)
        time.sleep(1.0)
    json.dump(box, open(path, "w"), indent=0, sort_keys=True)
    have = sum(1 for v in box.values() if v.get("poss"))
    print(f"fetched {len(todo)}, {got} new with possessions; {have}/{len(box)} games have possessions")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)
