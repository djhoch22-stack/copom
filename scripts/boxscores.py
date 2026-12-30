#!/usr/bin/env python3
"""Possessions per game from MaxPreps box scores. Each final's Stats tab usually has one
team's totals (either side; both are averaged when present); possessions are ~equal for both
teams, so one side is enough:
    poss = FGA - OReb + TO + 0.44 * FTA
Results are cached in data/boxscores.json. Every final is fetched once. A game that does
not yet have usable stats for BOTH teams is re-checked on every run (5 a day) until it is
10 days old, then once a week for the rest of the season, since scorekeepers often enter
stats late (or only one side does).
Values outside a plausible range or with unrecorded (zero) columns are discarded.

The same pages also give each team's full stat line, kept in data/boxlines.json as
{game id: {team id: [LINE columns in order]}} for scripts/teamstats.py.
"""
import json, os, re, sys, time, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrape import get, DATA, SEASON

EVERY_RUN_DAYS = 10     # game this recent and missing a team's stats: re-check every run
WEEKLY_DAYS = 7         # older than that: re-check once a week
POSS_RANGE = (35, 100)
# Bump when the reader learns to find more box scores: every game still without one is then
# re-checked once, whatever its age. v2 = also reads the second team's stats (Dec 2026).
READER_VERSION = 2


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
            if k in KEYS and k not in stats:
                try:
                    stats[k] = float(v)
                except ValueError:
                    pass
    return stats


LINE = ("FGM", "FGA", "3PM", "3PA", "FTM", "FTA", "OReb", "DReb", "Ast", "Stl", "Blk", "TO", "PF", "Pts")
KEYS = LINE


def _walk_totals(o, out):
    """Collect each stat column's team total ("overallValue") from MaxPreps' stats JSON."""
    if isinstance(o, dict):
        k, v = o.get("header"), o.get("overallValue")
        if k in KEYS and k not in out and v not in (None, ""):
            try:
                out[k] = float(v)
            except (TypeError, ValueError):
                pass
        for x in o.values():
            _walk_totals(x, out)
    elif isinstance(o, list):
        for x in o:
            _walk_totals(x, out)
    return out


def teams_totals(h):
    """{team id: totals} for EVERY team that has stats on the page. The page's table only shows the first
    team; the second team's box score (e.g. home team blank, visitors entered theirs) lives in
    the embedded statsByTeamId data and is only displayed after clicking that team."""
    out = {}
    s = h.replace('\\"', '"')
    i = s.find('"statsByTeamId":')
    if i >= 0:
        try:
            d, _ = json.JSONDecoder().raw_decode(s, i + len('"statsByTeamId":'))
            out = {i: t for i, t in ((i, _walk_totals(v, {})) for i, v in d.items() if v) if t}
        except ValueError:
            pass
    if not out:
        t = team_totals(h)
        out = {"?": t} if t else {}          # table only: the page doesn't say whose it is
    return out


def game_possessions(totals):
    """(possessions, number of teams with usable totals); possessions averaged if both do."""
    ps = [p for p in map(possessions, totals.values()) if p]
    return (round(sum(ps) / len(ps), 1) if ps else None), len(ps)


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
    lpath = os.path.join(DATA, "boxlines.json")
    lines = json.load(open(lpath)) if os.path.exists(lpath) else {}
    today = dt.date.today()
    todo = []
    for g in games:
        if g["state"] != "boxscore" or not g["url"] or g["away"]["score"] is None:
            continue
        if g["away"]["sid"] not in teams and g["home"]["sid"] not in teams:
            continue
        b = box.get(g["id"])
        if b and b.get("teams", 0) >= 2 and g["id"] in lines:
            continue                                   # both teams' stats in: done
        if b and g["id"] in lines and b.get("v") == READER_VERSION:
            age = (today - dt.date.fromisoformat(g["date"])).days
            last = dt.date.fromisoformat(b["checked"][:10])
            if age > EVERY_RUN_DAYS and (today - last).days < WEEKLY_DAYS:
                continue
        todo.append(g)
    todo.sort(key=lambda g: g["date"])
    if limit:
        todo = todo[:limit]
    print(f"{len(todo)} games to fetch", file=sys.stderr)
    got = 0

    def save():
        json.dump(box, open(path, "w"), indent=0, sort_keys=True)
        with open(lpath, "w") as f:                    # one game per line keeps the history small
            f.write("{\n" + ",\n".join(f'{json.dumps(k)}:{json.dumps(lines[k], separators=(",", ":"))}' for k in sorted(lines)) + "\n}\n")

    for i, g in enumerate(todo):
        try:
            tot = teams_totals(get(g["url"] + "&tab=Stats"))
            p, n = game_possessions(tot)
        except Exception as e:
            print(f"  {g['id'][:8]}: {e}", file=sys.stderr)
            continue
        new = {i: [int(t.get(k, 0)) for k in LINE] for i, t in tot.items() if i != "?" and t.get("FGA")}
        lines[g["id"]] = dict(lines.get(g["id"], {}), **new)
        prev = box.get(g["id"], {})
        if p is None and prev.get("poss"):              # never lose a value we already had
            p, n = prev["poss"], max(prev.get("teams", 1), 1)
        got += p is not None and not prev.get("poss")
        box[g["id"]] = {"poss": p, "teams": n, "checked": today.isoformat(),
                        "checks": prev.get("checks", 0) + 1, "v": READER_VERSION}
        if i % 100 == 0:
            print(f"  {i}/{len(todo)} ({got} with possessions)", file=sys.stderr)
            save()
        time.sleep(1.0)
    save()
    have = sum(1 for v in box.values() if v.get("poss"))
    both = sum(1 for v in box.values() if v.get("teams", 0) >= 2)
    print(f"fetched {len(todo)}, {got} new with possessions; {have}/{len(box)} games have possessions"
          f" ({both} with both teams)")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)
