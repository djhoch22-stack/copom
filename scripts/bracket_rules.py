"""Projected bracket placement shared by tourney.py (basketball) and bracket.py (baseball, softball).

CHSAA seeds every team by rating, then the committee moves a few:
  * League matchups in the first round. Swap the conflicted team with the closest-rated neighbor,
    then the next closest; if no allowed swap works, the matchup stays (2026-27 basketball bulletin).
  * Travel. The bulletins let low seeds move for geography but give no formula, so this copies what
    the committee has done. Baseball 2026: it swapped two neighbors to save about 340 miles, and left
    neighbor swaps worth 212, 188 and 119 alone. Basketball 2026: the biggest neighbor swap left unused
    was worth 257. Two-spot swaps worth 250-490 were left alone too, so those need a much bigger saving.
Hosts (seeds 1-8) never move. Distances are town to town, straight line plus 25% for roads.
"""
import json, math, os, re
from config import ROOT

# seed lines top to bottom as the bulletins draw them
DRAW = [1, 32, 16, 17, 8, 25, 9, 24, 5, 28, 12, 21, 4, 29, 13, 20,
        2, 31, 15, 18, 7, 26, 10, 23, 6, 27, 11, 22, 3, 30, 14, 19]
DRAW16 = [1, 16, 8, 9, 4, 13, 5, 12, 2, 15, 7, 10, 3, 14, 6, 11]
TRAVEL_1, TRAVEL_2 = 275, 500      # miles a one-spot / two-spot swap must save


def towns(teams):
    """[(lat, lon) or None] from the town in each team's MaxPreps address."""
    pl = json.load(open(os.path.join(ROOT, "data", "towns.json")))
    out = []
    for t in teams:
        m = re.search(r"/co/([^/]+)/", t.get("link") or "")
        out.append(pl.get(m.group(1)) if m else None)
    return out


def miles(a, b):
    la, lo, lb, lp = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lb - la) / 2) ** 2 + math.cos(la) * math.cos(lb) * math.sin((lp - lo) / 2) ** 2
    return 3959 * 2 * math.asin(math.sqrt(h)) * 1.25


class Rules:
    """Who can move, by field. limit(seed) = spots for a league conflict; geo(seed) = spots for travel."""

    def __init__(self, F, diamond=False):
        self.F, self.diamond = F, diamond
        self.total = {40: 65, 32: 33, 16: 17}[F]         # first-round opponents add up to this
        self.first = 25 if F == 40 else 1                # 40 teams: only the play-in is protected
        self.hosts = 4 if F == 16 else 8

    def limit(self, s):
        if self.F == 40:
            return 1 if s >= 25 else 0
        if s <= self.hosts:
            return 0
        return 2 if s >= 17 and not self.diamond else 1

    def geo(self, s):
        if self.F != 32:
            return 0
        if self.diamond:
            return 1 if s >= 25 else 0                   # "the bottom eight teams may be moved"
        return 2 if s >= 17 else 0

    def host(self, s):
        """Seed that hosts this line's four-team regional (32 teams)."""
        return s if s <= 8 else 17 - s if s <= 16 else s - 16 if s <= 24 else 33 - s


def place(field, rating, league, rules, where=None, fixed=0):
    """field: teams in true-seed order. Returns (teams by bracket line, league moves, travel moves,
    league matchups left in place). The top `fixed` seeds can't move at all."""
    F, total, first = rules.F, rules.total, rules.first
    line = list(field)                                  # line[k] = team on seed line k+1
    orig = {t: k + 1 for k, t in enumerate(field)}
    top = lambda x: min(x, total - x)
    clash = lambda u: bool(league[line[u - 1]]) and league[line[u - 1]] == league[line[total - u - 1]]
    limit = lambda s: 0 if s <= fixed else rules.limit(s)
    moves, left, travel = [], [], []

    def swap(x, y):
        line[x - 1], line[y - 1] = line[y - 1], line[x - 1]

    for u in range(first, total // 2 + 1):
        l = total - u
        if not clash(u):
            continue
        cands = []
        for me in (l, u):                                # the lower seed moves first
            for step in (1, 2):
                near = [x for x in (me - step, me + step) if first <= x <= F]
                near.sort(key=lambda x: abs(rating[line[x - 1]] - rating[line[me - 1]]))
                cands += [(me, x) for x in near]
        for me, x in cands:
            a, b = line[me - 1], line[x - 1]
            if top(me) == top(x) or abs(x - orig[a]) > limit(orig[a]) or abs(me - orig[b]) > limit(orig[b]):
                continue
            had = clash(top(x))
            swap(me, x)
            if not clash(top(me)) and (had or not clash(top(x))):
                moves.append((a, me, x, b, line[total - me - 1]))
                break
            swap(me, x)
        else:
            left.append((u, l))

    if where:
        settled = {t for m in moves for t in (m[0], m[3])}     # don't undo a league fix
        while True:
            best = None
            for x in range(1, F):
                for step in (1, 2):
                    y = x + step
                    if y > F:
                        continue
                    a, b = line[x - 1], line[y - 1]
                    ha, hb = line[rules.host(x) - 1], line[rules.host(y) - 1] if F == 32 else None
                    if a in settled or b in settled or abs(y - orig[a]) > rules.geo(orig[a]) or abs(x - orig[b]) > rules.geo(orig[b]):
                        continue
                    if not all(where[t] for t in (a, b, ha, hb)):
                        continue
                    save = miles(where[a], where[ha]) + miles(where[b], where[hb]) - miles(where[a], where[hb]) - miles(where[b], where[ha])
                    if save < (TRAVEL_1 if step == 1 else TRAVEL_2) or (best and save <= best[0]):
                        continue
                    n0 = clash(top(x)) + clash(top(y))
                    swap(x, y)
                    if clash(top(x)) + clash(top(y)) <= n0:
                        best = (save, x, y)
                    swap(x, y)
            if not best:
                break
            save, x, y = best
            travel.append((line[x - 1], x, y, line[y - 1], int(round(save, -1))))
            settled |= {line[x - 1], line[y - 1]}
            swap(x, y)
    return line, moves, travel, left


def win_prob(m, sigma):
    return 0.5 * (1 + math.erf(m / sigma / math.sqrt(2)))


def score(total, m):
    """Whole-number projected score for the two sides of a game, from its total and margin; never a tie."""
    a, b = round((total + m) / 2), round((total - m) / 2)
    if a == b:
        a, b = (a + 1, b) if m >= 0 else (a, b + 1)
    return [a, b]


def project_bracket(F, field, rating, league, margin, total, hca, sigma, where):
    """Basketball: teams on their lines, then the favorite advanced through every round.
    Each game is [seed, seed, winner, win chance, score, score]."""
    line, moves, travel, left = place(field, rating, league, Rules(F), where)

    def game(a, b, rnd):                                 # a, b = seed lines; rnd 0 = play-in
        a, b = min(a, b), max(a, b)
        home = rnd < 3 and (F == 40 or a <= 8)           # Great 8 onward is neutral
        m = margin(line[a - 1], line[b - 1]) + (hca if home else 0)
        return [a, b, a if m >= 0 else b, round(win_prob(abs(m), sigma), 3)] + score(total(line[a - 1], line[b - 1]), m)

    playin, into = [], {}
    if F == 40:
        for sd in range(25, 33):
            g = game(sd, 65 - sd, 0)
            playin.append(g); into[sd] = g[2]
    cur = [into.get(s, s) for s in DRAW]
    rounds = []
    while len(cur) > 1:
        gs = [game(cur[i], cur[i + 1], len(rounds) + 1) for i in range(0, len(cur), 2)]
        rounds.append(gs); cur = [g[2] for g in gs]
    return dict(line=line, moves=moves, travel=travel, left=left, playin=playin, rounds=rounds)
