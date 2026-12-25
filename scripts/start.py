#!/usr/bin/env python3
"""Baseball starting ratings: last season's rating blended with what the players who are back produced, so graduated
seniors don't count -> data/baseball/start_<season>.json, which core.load() uses in place of prior_<season>.json.

Once a team posts its new roster on MaxPreps, two more things count: its share of freshmen (teams with more
freshmen finish lower), and transfers, whose production moves with them when the match is certain.
Weights were measured on 2022-2026. Replaying four springs day by day with weights learned on the other three,
the favorite won 71% of season openers instead of 69%, and win chances improved in every season.
"""
import datetime as dt, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import DATA, OUT, PAST, PRIOR_SEASON, SEASON, SOFTBALL, BASEBALL

RATING = 0.493                          # last season's rating alone
RETURN = (0.334, 0.959)                # rating, returning WAR per game (in ratings points)
ROSTER = (0.327, 0.85, -5.94)          # the same, plus the share of the new roster that is freshmen
FRESHMEN = 0.16                       # usual share
WAR_POINTS = 24.2                     # runs per win: turns WAR into runs
SLOPE = 0.43                          # core.py's preseason slope: ratings are saved so that it gives back these values
MIN_ROSTER = 9                        # players with a class year before a roster counts
ROSTERS_OPEN, ROSTERS_CLOSE = dt.date(2027, 2, 22), dt.date(2027, 3, 31)      # when to read the new rosters


def read(path, default=None):
    return json.load(open(path)) if os.path.exists(path) else default


def posted(new, old):
    """A real new roster: enough class years, and somebody who wasn't there last year (MaxPreps first copies the old one)."""
    return len(new) >= MIN_ROSTER and any(a not in old for a in new)


def moves(old, new, names, players):
    """{(old school, athlete id): new school} for players whose move is certain."""
    out, was, now = {}, {}, {}
    full = {s for s, v in new.items() if posted(v, old.get(s, {}))}
    for s in full:
        for a, g in new[s].items():
            if a not in old.get(s, {}):
                now.setdefault(a, []).append(s)
                if names.get(s, {}).get(a):
                    now.setdefault((names[s][a], g), []).append(s)
    for a, name, s in {(x[0], x[1].strip(), x[2]) for x in players}:
        g = old.get(s, {}).get(a)
        if g and g < 12:
            was.setdefault((name, g + 1), []).append((s, a))
            if s in full and a not in new[s] and len(now.get(a, ())) == 1:
                out[(s, a)] = now[a][0]
    # a transfer usually gets a new athlete id: same name and class year, and nobody else in the state fits
    for k, v in was.items():
        if len(v) == 1 and len(now.get(k, ())) == 1 and v[0][0] in full and v[0][1] not in new[v[0][0]]:
            out.setdefault(v[0], now[k][0])
    return out


def ratings(prior, old, new, names, players, played):
    """{school id: {"name", "rating", ...}} on the scale core.py expects."""
    moved = moves(old, new, names, players)
    back, seen = {}, {}
    for x in players:
        a, s = x[0], x[2]
        g = old.get(s, {}).get(a)
        c = seen.setdefault(s, [0, 0]); c[0] += 1; c[1] += g is not None
        if g and g < 12 and played.get(s):
            t = moved.get((s, a), s)
            back[t] = back.get(t, 0) + x[15] * WAR_POINTS / played[s]
    known = {s for s, (n, k) in seen.items() if n >= 9 and k >= 0.7 * n and played.get(s)}
    r = {s: v["rating"] for s, v in prior.items() if v.get("rating") is not None}
    mr = float(np.mean(list(r.values()))); mb = float(np.mean([back.get(s, 0) for s in known if s in r]))
    out = {}
    for s, v in r.items():
        row = {"name": prior[s]["name"]}
        z = RATING * (v - mr)
        if s in known:
            b = back.get(s, 0) - mb
            z = RETURN[0] * (v - mr) + RETURN[1] * b
            row["back"] = round(b, 2)
            n = new.get(s, {})
            if posted(n, old.get(s, {})):
                f = sum(g == 9 for g in n.values()) / len(n)
                z = ROSTER[0] * (v - mr) + ROSTER[1] * b + ROSTER[2] * (f - FRESHMEN)
                row["freshmen"] = round(f, 2)
        out[s] = dict(row, rating=round(z / SLOPE, 3))
    return out, moved


def main():
    if not BASEBALL or SOFTBALL or PAST:
        sys.exit("start.py is for the live baseball season")
    today = dt.date.fromisoformat(os.environ.get("COPOM_TODAY", dt.date.today().isoformat()))
    if ROSTERS_OPEN <= today <= ROSTERS_CLOSE:
        import rosters
        rosters.main(refresh=True)
    last, site = os.path.join(DATA, PRIOR_SEASON), os.path.join(OUT, PRIOR_SEASON)
    pl = read(os.path.join(site, "players.json"))
    teams = read(os.path.join(DATA, "teams.json"))
    prior = {s: v for s, v in read(os.path.join(DATA, f"prior_{PRIOR_SEASON}.json")).items() if s in teams}
    out, moved = ratings(prior, read(os.path.join(last, "rosters.json")), read(os.path.join(DATA, "rosters.json"), {}),
                         read(os.path.join(DATA, "newcomers.json"), {}), pl["h"] + pl["p"],
                         {t["id"]: t["w"] + t["l"] + (t.get("tie") or 0) for t in read(os.path.join(site, "data.json"))["teams"]})
    json.dump(out, open(os.path.join(DATA, f"start_{SEASON}.json"), "w"), indent=1, sort_keys=True)
    print(f"{len(out)} starting ratings; {sum('back' in v for v in out.values())} with returning players, "
          f"{sum('freshmen' in v for v in out.values())} with a new roster, {len(moved)} transfers")


if __name__ == "__main__":
    main()
