#!/usr/bin/env python3
"""Projected state brackets for baseball and softball (basketball's come from tourney.py).
Writes site/data/<sport>/tourney.json.

  1. Seeds: a stand-in for the final CHSAA Rankings (MaxPreps engine). Least-squares margin rating over
     the full schedule, margins capped at 10 runs: real results plus the expected margin of every game
     left. High school schedules fill in late, so a team short of a normal schedule has the missing
     games filled in at the level its current COPom rating expects.
  2. Field: the likeliest champion of each league with 5+ teams (in its own class), then the best seeds.
     1A baseball: two teams per district (one if it has fewer than 5), district champions seeded first.
  3. Placement: softball's head-to-head swaps, then the league and travel swaps in bracket_rules.py. The bulletins only let the bottom eight
     seeds move for travel.
  4. Regionals: four teams at each top seed. Baseball sends 8 winners to a double-elimination state
     tournament (double_elim below); softball sends both finalists to a 16-team bracket; 1A baseball plays one 16-team bracket.
  5. Best-of-3 finals (3A-5A baseball): Games 1, 2 and 3 use each team's No. 1, 2 and 3 pitcher (see starters).
Formats: 2026 baseball and softball bulletins, except the baseball state tournaments, which follow the
CHSAA baseball committee's 2027 brackets. Check everything when the 2027 bulletins come out.
"""
import datetime as dt, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core, pitchers
from config import BASEBALL, DATA, PRIOR_SEASON, SOFTBALL
from bracket_rules import DRAW, DRAW16, Rules, place, towns, win_prob

FIELD = {"5A": 32, "4A": 32, "3A": 32} if SOFTBALL else {"5A": 32, "4A": 32, "3A": 32, "2A": 32, "1A": 16}
MIN_GAMES = {"5A": 19, "4A": 19, "3A": 17} if SOFTBALL else {"5A": 17, "4A": 17, "3A": 15, "2A": 15, "1A": 10}
# the official bracket is out by then, so the projection comes off the site
SELECTION = {} if SOFTBALL else {"1A": "2027-05-05", "*": "2027-05-19"}
FULL = 21              # games in a normal regular season
MOV_CAP, SLACK, MIN_LEAGUE = 10, 3, 5
STAFF_GAMES = 8        # game dates with pitching stats before a team's own season replaces last season's staff
OUT = os.environ.get("COPOM_BRACKET_OUT") or os.path.join(core.OUT, "tourney.json")


def head_to_head(field, beat):
    """Softball only: back-to-back seeds trade places when the lower one won the head-to-head. Three or
    more seeds in a row that all played each other stay put. Swaps in place; hosts stay hosts."""
    out, k = [], 0
    played = lambda a, b: (a, b) in beat or (b, a) in beat
    while k < len(field) - 1:
        a, b = field[k], field[k + 1]
        run = 2
        while k + run < len(field) and all(played(field[k + run], field[k + x]) for x in range(run)):
            run += 1
        if played(a, b) and run >= 3:
            k += run
        elif k != 7 and beat.get((b, a), 0) > beat.get((a, b), 0):
            field[k], field[k + 1] = b, a
            out.append((b, k + 2, k + 1, a)); k += 2
        else:
            k += 1
    return out


def starters(teams, games):
    """{team id: [edge of its No. 1, 2, 3 starter]}, plus the usual edges under None for a team without three.
    Edges are pitchers.py's: how far a pitcher moves the opponent's score. The three most-used pitchers, best first.
    Until a team has STAFF_GAMES games of its own pitching stats, last season's staff without its seniors is used
    (rated against each other, because the starting ratings already leave the seniors out)."""
    def read(path):
        return json.load(open(path)) if os.path.exists(path) else {}
    last, site = os.path.join(DATA, PRIOR_SEASON), os.path.join(core.OUT, PRIOR_SEASON)
    grade = read(os.path.join(last, "rosters.json"))
    old = {g: {s: {a: r for a, r in staff.items() if grade.get(s, {}).get(a, 12) < 12} for s, staff in v.items()}
           for g, v in read(os.path.join(last, f"pitching_{PRIOR_SEASON}.json")).items()}
    staffs = pitchers.build(teams, read(os.path.join(last, f"games_{PRIOR_SEASON}.json")) or [], old,
                            read(os.path.join(site, "data.json")).get("meta", {}).get("O", {}))
    for t, v in read(os.path.join(core.OUT, "pitchers.json")).items():
        if len({o[0] for q in v for o in q["o"]}) >= STAFF_GAMES:
            staffs[t] = v
    out = {t: sorted((q["e"] for q in v[:3]), reverse=True) for t, v in staffs.items() if len(v) >= 3}      # v: most innings first
    out[None] = [float(np.mean([e[k] for e in out.values()])) for k in range(3)] if out else [0.0] * 3
    return out


def best_of_3(p):
    """(series win chance, chance of a third game) from one team's chance in each game."""
    split = p[0] * (1 - p[1]) + (1 - p[0]) * p[1]
    return p[0] * p[1] + split * p[2], split


def double_elim(s8, game, num, cross, series):
    """Eight-team double elimination in two halves (seeds 1-8-4-5 and 2-7-3-6), favorites winning.
    2A (cross): each second-round loser drops into the other half; one championship game.
    3A-5A (series = function (a, b) -> [(a's win chance, [a's runs, b's runs])] for Games 1-3): the halves
    never cross; best-of-three championship.
    The unbeaten team in a semifinal has to lose twice to go out. Scores are always for one game."""
    def play(a, b, best=lambda p: p):
        a, b = sorted((a, b), key=lambda t: num[t])
        w, p, s = game(a, b)
        return w, (b if w == a else a), [num[a], num[b], num[w], round(best(p), 3)] + s
    halves = []
    for s in ((1, 8, 4, 5), (2, 7, 3, 6)):
        t = [s8[k - 1] for k in s]
        w1, l1, g1 = play(t[0], t[1]); w2, l2, g2 = play(t[2], t[3])
        w3, l3, g3 = play(w1, w2)
        w4, _, g4 = play(l1, l2)
        halves.append({"w": w3, "l": l3, "e": w4, "first": [g1, g2], "second": g3, "elim1": g4})
    for k, h in enumerate(halves):
        h["e2"], _, h["elim2"] = play(halves[1 - k]["l"] if cross else h["l"], h["e"])
        # one win for the unbeaten team, two for the other (in 2A a stronger team can drop in from the other half)
        x, y = sorted((h["w"], h["e2"]), key=lambda t: num[t])
        fav, p, s = game(x, y)
        adv = 1 - (1 - p) ** 2 if fav == h["w"] else 1 - p * p          # unbeaten team's chance to advance
        h["win"] = h["w"] if adv >= 0.5 else h["e2"]
        h["semi"] = [num[x], num[y], num[h["win"]], round(max(adv, 1 - adv), 3)] + s
        h["unbeaten"] = num[h["w"]]
    a, b = sorted((halves[0]["win"], halves[1]["win"]), key=lambda t: num[t])
    extra = {}
    if series:
        gs = series(a, b)
        p, g3 = best_of_3([x[0] for x in gs])
        champ = a if p >= 0.5 else b
        final = [num[a], num[b], num[champ], round(max(p, 1 - p), 3)] + gs[0][1]
        extra = {"games": [x[1] for x in gs], "g3": round(g3, 3)}      # projected scores; chance of a third game
    else:
        champ, _, final = play(a, b)
    keep = ("first", "second", "elim1", "elim2", "semi", "unbeaten")
    return champ, {"cross": cross, "series": bool(series), "halves": [{k: h[k] for k in keep} for h in halves], "final": final, **extra}


def main():
    assert BASEBALL, "basketball brackets come from tourney.py"
    today = dt.date.fromisoformat(os.environ.get("COPOM_TODAY", dt.date.today().isoformat()))
    teams, games, prior = core.load()
    shown = core.on_site(teams, games, today)
    R = core.Rater(teams, games, prior)
    params, tune = core.load_params()
    f = R.fit(today, params)
    sigma = float(tune["sigma"]) if tune and tune.get("sigma") else core.DEFAULT_SIGMA
    N, nc, idx = R.N, R.n_co, R.idx
    K2 = core.RUN_K ** 2
    z = np.array([-1.65, -1.04, -.67, -.39, -.13, .13, .39, .67, 1.04, 1.65])      # normal deciles

    def expect(h, a, neu):
        """(home win chance, expected capped run margin). x is a square-root scale, so hr - ar = (hx+ax)(hx-ax)/K^2."""
        hp, ap = R.predict(f, h, a, neu)
        m = float(hp - ap)
        return win_prob(m, sigma), float(np.mean(np.clip(float(hp + ap) * (m + sigma * z) / K2, -MOV_CAP, MOV_CAP)))

    league = [(teams[t].get("league") or "").strip() or None for t in R.co_ids]
    members = {}
    for i, lg in enumerate(league):
        if lg:
            members.setdefault(lg, []).append(i)
    listed = np.zeros(N); lw = np.zeros(nc); lg_n = np.zeros(nc); met = set()
    H, A, M = [], [], []
    beat = {}                                   # (winner, loser) -> games
    for g in games:
        h, a = idx.get(g["home"]["sid"]), idx.get(g["away"]["sid"])
        d = dt.date.fromisoformat(g["date"])
        done = core.is_final(g) and d <= today
        if not done and (g["state"] != "pregame" or d < today):
            continue
        for i in (h, a):
            if i is not None:
                listed[i] += 1
        if h is None or a is None or h == a:
            continue
        if done:
            m = g["home"]["score"] - g["away"]["score"]; p = 1.0 if m > 0 else 0.0 if m < 0 else 0.5
            if m:
                k = (h, a) if m > 0 else (a, h)
                beat[k] = beat.get(k, 0) + 1
            m = float(np.clip(m, -MOV_CAP, MOV_CAP))
        else:
            p, m = expect(h, a, R.neutral(g))
        H.append(h); A.append(a); M.append(m)
        if h < nc and a < nc and league[h] and league[h] == league[a]:
            lg_n[h] += 1; lg_n[a] += 1; lw[h] += p; lw[a] += 1 - p; met.add((min(h, a), max(h, a)))
    # league games not on the schedule yet: one against each member
    for lg, mem in members.items():
        for x, i in enumerate(mem):
            for j in mem[x + 1:]:
                if (min(i, j), max(i, j)) not in met:
                    p, _ = expect(i, j, 1)
                    lg_n[i] += 1; lg_n[j] += 1; lw[i] += p; lw[j] += 1 - p
    lpct = lw / np.maximum(lg_n, 1)

    # stand-in for the final CHSAA Rankings
    em = f["O"] + f["D"]
    tot = 2 * f["mu"]
    level = np.clip(tot * em / K2, -MOV_CAP * 1.5, MOV_CAP * 1.5)          # runs vs an average team
    fill = np.where(R.is_co, 0.05 + np.maximum(0, FULL - listed), 1.0)
    G = np.zeros((len(H), N)); r_ = np.arange(len(H))
    G[r_, H] = 1; G[r_, A] = -1
    score = np.linalg.solve(G.T @ G + np.diag(fill), G.T @ np.array(M) + fill * level)

    arms = {} if SOFTBALL else starters(teams, games)

    def series(i, j):
        """Games 1-3 on a neutral field, each team's No. 1, 2 and 3 starter in turn: [(i's win chance, [runs, runs])]."""
        hp, ap = (float(x) for x in R.predict(f, i, j, 1))
        res = []
        for ei, ej in zip(*(arms.get(R.co_ids[t], arms[None]) for t in (i, j))):
            x, y = hp - ej, ap - ei
            r = [float(core.to_runs(f, x)), float(core.to_runs(f, y))]
            s = [round(v) for v in r]
            if s[0] == s[1]:                                   # no ties: the closer of one more run for the favorite or one fewer for the other
                w = 0 if x >= y else 1
                if s[w] + 0.5 - r[w] <= r[1 - w] - s[1 - w] + 0.5:
                    s[w] += 1
                else:
                    s[1 - w] -= 1
            res.append((win_prob(x - y, sigma), s))
        return res

    out = {"asof": today.isoformat(), "diamond": True, "classes": {}}
    for c, F in FIELD.items():
        cut = SELECTION.get(c) or SELECTION.get("*")
        if cut and today.isoformat() >= cut and not os.environ.get("COPOM_BRACKET_OUT"):
            continue
        ci = [i for i in range(nc) if R.cls[i] == c and R.co_ids[i] in shown]
        need = MIN_GAMES[c]
        posted = float(np.median(listed[ci])) >= need          # most schedules are in: hold teams to the minimum
        ok = [i for i in ci if not posted or listed[i] >= need - SLACK]
        order = sorted(ok, key=lambda i: -score[i])
        fixed, champs = 0, []
        districts = F == 16
        if districts:
            autos = []
            for lg in sorted({league[i] for i in order if league[i] and "District" in league[i]}):
                mem = [i for i in order if league[i] == lg]
                champs.append(mem[0]); autos += mem[:2 if len(mem) >= 5 else 1]
            champs.sort(key=lambda i: -score[i])
        else:
            autos = []
            for lg, mem in members.items():
                pool = [i for i in mem if R.co_ids[i] in shown]
                if len(pool) < MIN_LEAGUE or "District" in lg:
                    continue
                best = max(pool, key=lambda i: (round(lpct[i], 6), score[i]))
                if best in order:
                    autos.append(best)
            champs = autos
        autos = sorted(autos, key=lambda i: -score[i])[:F]
        rest = [i for i in order if i not in autos]
        field = sorted(autos + rest[:F - len(autos)], key=lambda i: -score[i])
        F_ = len(field)
        if F_ < F:
            print(f"{c}: only {F_} teams; no bracket", file=sys.stderr)
            continue
        if districts:                                          # district champions are seeds 1-5
            field = champs + [i for i in field if i not in champs]
            fixed = len(champs)
        h2h = head_to_head(field, beat) if SOFTBALL else []
        rules = Rules(F, diamond=True)
        xy = towns([teams[t] for t in R.co_ids])
        line, moves, travel, left = place(field, score, league, rules, xy, fixed)

        def game(i, j, hosts=()):
            """Better seed first; a host keeps home field, everything else is neutral."""
            hp, ap = R.predict(f, i, j, 0 if i in hosts else 1)
            m = float(hp - ap)
            s = core.projection(f, float(hp), float(ap), sigma)
            return (i if m >= 0 else j), round(win_prob(abs(m), sigma), 3), [s["hs"], s["as"]]

        hosts = set(line[:rules.hosts])
        sd = {t: k + 1 for k, t in enumerate(line)}
        cur = [line[s - 1] for s in (DRAW16 if districts else DRAW)]
        rounds, finals = [], []
        for _ in range(2):
            gs, nxt = [], []
            for x in range(0, len(cur), 2):
                a, b = sorted(cur[x:x + 2], key=lambda t: sd[t])
                w, p, s = game(a, b, hosts)
                gs.append([sd[a], sd[b], sd[w], p] + s); nxt.append(w)
            rounds.append(gs); cur = nxt
        finals = rounds[1]
        # state tournament: st = [(team, seed shown)], in bracket order
        win = [line[g[2] - 1] for g in finals]
        lose = [line[g[0] + g[1] - g[2] - 1] for g in finals]
        if districts:
            st, form = [(t, sd[t]) for t in win], "single"
        elif SOFTBALL:
            region = {t: k for k, g in enumerate(finals) for t in (line[g[0] - 1], line[g[1] - 1])}
            s16 = sorted(win, key=lambda t: sd[t]) + sorted(lose, key=lambda t: sd[t])
            for u in range(8, 0, -1):                          # a region's two qualifiers can't open against each other
                l = 17 - u
                if region[s16[u - 1]] == region[s16[l - 1]]:
                    y = l + 1 if l < 16 else l - 1
                    s16[l - 1], s16[y - 1] = s16[y - 1], s16[l - 1]
            st, form = [(s16[s - 1], s) for s in DRAW16], "single"
        else:
            s8 = sorted(win, key=lambda t: sd[t])
            st, form = [(s8[s - 1], s) for s in (1, 8, 4, 5, 2, 7, 3, 6)], "double"
        num = dict(st); cur = [t for t, _ in st]; srounds = []; de = None
        if form == "double":
            champ, de = double_elim(s8, game, num, cross=c == "2A", series=None if c == "2A" else series)
            srounds = [[g for h in de["halves"] for g in h["first"]], [h["second"] for h in de["halves"]], [de["final"]]]
            cur = [champ]
        while len(cur) > 1:
            gs, nxt = [], []
            for x in range(0, len(cur), 2):
                a, b = sorted(cur[x:x + 2], key=lambda t: num[t])
                w, p, s = game(a, b)
                gs.append([num[a], num[b], num[w], p] + s); nxt.append(w)
            srounds.append(gs); cur = nxt
        tid = lambda i: R.co_ids[i]
        out["classes"][c] = {"field": F, "bracket": {
            "line": [tid(i) for i in line], "auto": [tid(i) for i in champs],
            "moves": [[tid(a), x, y, tid(b), tid(o)] for a, x, y, b, o in moves],
            "travel": [[tid(a), x, y, tid(b), mi] for a, x, y, b, mi in travel],
            "h2h": [[tid(a), x, y, tid(b)] for a, x, y, b in h2h],
            "left": left, "playin": [], "rounds": rounds,
            "state": {"form": form, "line": {n: tid(t) for t, n in st}, "rounds": srounds, **({"de": de} if de else {})},
            "out": [tid(i) for i in rest[F - len(autos):][:4]], "posted": posted, "need": need,
            "short": [[tid(i), int(listed[i])] for i in field if posted and listed[i] < need]}}
        print(f"{c}: {len(ci)} teams, {len(champs)} champions, {len(moves)} league moves, {len(travel)} travel moves, "
              f"{len(left)} league games left; favorite {teams[tid(cur[0])]['name']}", file=sys.stderr)
    json.dump(out, open(OUT, "w"), separators=(",", ":"))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
