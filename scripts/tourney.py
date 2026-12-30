#!/usr/bin/env python3
"""State tournament outlook: Monte Carlo of the rest of the regular season plus the
CHSAA bracket, run from the current ratings. Writes site/data/tourney.json.

Each simulation:
  1. Plays every remaining scheduled game. Margin = projected margin + a per-sim
     rating error for each team + game-to-game noise (together matching the model's
     out-of-sample spread).
  2. League champions: best league record (league = same MaxPreps league; league games
     = games between two members). Per the CHSAA bulletin, only an OUTRIGHT champion of a
     league with 5+ teams gets an automatic berth, in its own class.
  3. CHSAA Rankings proxy: CHSAA selects and seeds with the MaxPreps ranking engine
     (margin capped at 20). We approximate it with a least-squares margin rating over the
     full simulated season, margins capped at 20 (r ~ 0.90 vs. the published CHSAA ratings).
  4. Field: auto-berths, then the best remaining by the proxy, up to the field size;
     seeded by the proxy (league-avoidance tweaks only happen in the projected bracket below).
  5. Bracket: 5A/6A = 40 teams (seeds 25-40 play in; higher seed hosts until the Great 8);
     4A-1A = 32 teams (four-team regionals hosted by seeds 1-8). Great 8 onward neutral.

It also writes one projected bracket per class (project_bracket): the most likely field, seeded
by average simulated rating, then moved for league matchups and travel (see bracket_rules.py).
"""
import json, os, sys, datetime as dt
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from bracket_rules import project_bracket, towns

SIMS = int(os.environ.get("COPOM_SIMS", 5000))
FIELD = {"6A": 40, "5A": 40, "4A": 32, "3A": 32, "2A": 32, "1A": 32}
MOV_CAP = 20
TEAM_SD = 5.0          # per-sim rating uncertainty (points)
MIN_LEAGUE = 5
MIN_GAMES = 18         # 2026-27 bulletin: games needed to qualify for the playoffs
GAME_SLACK = 3         # schedules on MaxPreps can still be missing a tournament's worth of games
OUT = os.path.join(core.OUT, "tourney.json")
# CHSAA seeding meetings: from here the real bracket exists, so the projected one comes off the site
SELECTION = {"6A": "2027-02-21", "5A": "2027-02-21"}
SELECTION_REST = "2027-02-28"


def bracket_order(n):
    """Seed order for a standard n-team bracket (1-based), e.g. n=4 -> [1,4,2,3]."""
    order = [1]
    while len(order) < n:
        m = len(order) * 2
        order = [x for s in order for x in (s, m + 1 - s)]
    return order


def main():
    today = dt.date.fromisoformat(os.environ.get("COPOM_TODAY", dt.date.today().isoformat()))
    teams, games, prior = core.load()
    shown = core.on_site(teams, games, today)       # schools with no games can't make a bracket
    R = core.Rater(teams, games, prior)
    params, tune = core.load_params()
    f = R.fit(today, params)
    sigma = float(tune["sigma"]) if tune and tune.get("sigma") else core.DEFAULT_SIGMA
    game_sd = float(np.sqrt(max(sigma ** 2 - 2 * TEAM_SD ** 2, 25.0)))
    N, nc, idx = R.N, R.n_co, R.idx
    rng = np.random.default_rng(int(today.strftime("%Y%m%d")))

    # ---- games: completed (fixed margins) + remaining (simulated)
    fin_h, fin_a, fin_m = [], [], []
    rem_h, rem_a, rem_neu = [], [], []
    for g in games:
        h, a = g["home"]["sid"], g["away"]["sid"]
        if h not in idx or a not in idx or h == a:
            continue
        if core.is_final(g) and dt.date.fromisoformat(g["date"]) <= today:
            fin_h.append(idx[h]); fin_a.append(idx[a]); fin_m.append(g["home"]["score"] - g["away"]["score"])
        elif g["state"] == "pregame" and dt.date.fromisoformat(g["date"]) > today - dt.timedelta(days=1):
            rem_h.append(idx[h]); rem_a.append(idx[a]); rem_neu.append(R.neutral(g))
    fin_h, fin_a, fin_m = np.array(fin_h), np.array(fin_a), np.array(fin_m, dtype=float)
    rem_h, rem_a = np.array(rem_h, dtype=int), np.array(rem_a, dtype=int)
    hp, ap = R.predict(f, rem_h, rem_a, np.array(rem_neu, dtype=float))
    rem_pred = np.asarray(hp - ap, dtype=float)
    G1, G2 = len(fin_m), len(rem_pred)
    listed = dict.fromkeys(R.co_ids, 0)              # games on the schedule, for the 18-game rule
    for g in games:
        if g["state"] == "pregame" or core.is_final(g):
            for sd in ("home", "away"):
                if g[sd]["sid"] in listed:
                    listed[g[sd]["sid"]] += 1
    print(f"{G1} completed, {G2} remaining games; {SIMS} sims; game sd {game_sd:.1f}", file=sys.stderr)

    shift = rng.normal(0, TEAM_SD, size=(N, SIMS))
    shift[nc:] *= 0.5
    rem_m = rem_pred[:, None] + shift[rem_h] - shift[rem_a] + rng.normal(0, game_sd, size=(G2, SIMS))
    rem_m = np.where(np.abs(rem_m) < 0.5, np.where(rem_m >= 0, 1.0, -1.0), np.round(rem_m))   # no ties

    # ---- CHSAA Rankings proxy over the whole season: r = K @ capped margins
    all_h = np.concatenate([fin_h, rem_h]); all_a = np.concatenate([fin_a, rem_a])
    A = np.zeros((G1 + G2, N))
    A[np.arange(G1 + G2), all_h] = 1; A[np.arange(G1 + G2), all_a] = -1
    lam = np.where(R.is_co, 0.05, 1.0)
    K = np.linalg.solve(A.T @ A + np.diag(lam), A.T)                       # N x G
    cap = np.vstack([np.repeat(np.clip(fin_m, -MOV_CAP, MOV_CAP)[:, None], SIMS, 1),
                     np.clip(rem_m, -MOV_CAP, MOV_CAP)])
    rank_score = K @ cap                                                   # N x SIMS
    rank_score[:nc] += rng.normal(0, 0.01, size=(nc, SIMS))                # break exact ties

    # ---- leagues and outright champions
    league_of = [teams[t].get("league") for t in R.co_ids]
    members = {}
    for i, lg in enumerate(league_of):
        if lg:
            members.setdefault(lg, []).append(i)
    is_lg = lambda h, a: h < nc and a < nc and league_of[h] and league_of[h] == league_of[a]
    lw = np.zeros((nc, SIMS)); lg_ = np.zeros((nc, SIMS))
    for h, a, m in zip(fin_h, fin_a, fin_m):
        if is_lg(h, a):
            lg_[h] += 1; lg_[a] += 1; lw[h if m > 0 else a] += 1
    for k, (h, a) in enumerate(zip(rem_h, rem_a)):
        if is_lg(h, a):
            lg_[h] += 1; lg_[a] += 1
            lw[h] += rem_m[k] > 0; lw[a] += rem_m[k] < 0
    lpct = np.where(lg_ > 0, lw / np.maximum(lg_, 1), -1)
    champ = np.zeros((nc, SIMS), dtype=bool)          # outright league title
    auto = np.zeros((nc, SIMS), dtype=bool)           # automatic berth (league of 5+)
    for lg, mem in members.items():
        mem = np.array(mem)
        # a team with only a few games listed can't win the league on a 1-0 record
        full = np.array([listed[R.co_ids[i]] >= MIN_GAMES - GAME_SLACK for i in mem]) & (lg_[mem, 0] >= lg_[mem, 0].max() / 2)
        p = np.where(full[:, None], lpct[mem], -1)     # members x SIMS
        best = p.max(0)
        top = (p == best) & (best >= 0)
        outright = top.sum(0) == 1
        win = top & outright
        champ[mem] |= win
        if len(mem) >= MIN_LEAGUE:
            auto[mem] |= win

    # ---- per-class selection, seeding and bracket
    pace = (f["t0"] + 2 * float(np.mean(f["T"][:nc]))) if f["eff"] else 100.0
    hca_pts = f["hca"] * pace / 100 if f["eff"] else f["hca"]
    out = {"asof": today.isoformat(), "sims": SIMS, "classes": {}, "field": FIELD,
           "teamSd": TEAM_SD, "gameSd": round(game_sd, 1), "movCap": MOV_CAP, "minGames": MIN_GAMES}
    for c, F in FIELD.items():
        ci = np.array([i for i in range(nc) if R.cls[i] == c and R.co_ids[i] in shown])
        n = len(ci)
        # neutral-floor margin matrix within class
        Hh, Aa = np.meshgrid(ci, ci, indexing="ij")
        nh, na = R.predict(f, Hh.ravel(), Aa.ravel(), np.ones(Hh.size))
        Mn = np.asarray(nh - na).reshape(n, n)
        Tn = np.asarray(nh + na).reshape(n, n)
        # selection per sim
        seeds = np.zeros((SIMS, F), dtype=int)        # local index (into ci), seed order
        ok = np.array([listed[R.co_ids[i]] >= MIN_GAMES - GAME_SLACK for i in ci])
        rs = np.where(ok[:, None], rank_score[ci], -1e6)     # n x SIMS; too few games = last in line
        au = auto[ci] & ok[:, None]
        for s in range(SIMS):
            order = np.argsort(-rs[:, s])
            a_ = [k for k in order if au[k, s]][:F]
            rest = [k for k in order if not au[k, s]][:F - len(a_)]
            fld = np.array(a_ + rest)
            seeds[s] = fld[np.argsort(-rs[fld, s])]
        sh = shift[ci]                                 # n x SIMS
        cols = np.arange(SIMS)

        def play(x, y, x_home, y_home):
            """x, y: (SIMS,) local team indices (x = better seed). Returns winners."""
            m = Mn[x, y] + sh[x, cols] - sh[y, cols] + hca_pts * (x_home.astype(float) - y_home.astype(float))
            m = m + rng.normal(0, game_sd, size=SIMS)
            return np.where(m >= 0, x, y)

        reach = {k: np.zeros(n) for k in ("field", "auto", "top8", "r16", "g8", "f4", "final", "champ")}
        seed_sum = np.zeros(n); seed_cnt = np.zeros(n)
        for s in range(SIMS):
            seed_sum[seeds[s]] += np.arange(1, F + 1); seed_cnt[seeds[s]] += 1
        for k in range(F):
            np.add.at(reach["field"], seeds[:, k], 1)
            if k < 8:
                np.add.at(reach["top8"], seeds[:, k], 1)
        reach["auto"] = au.sum(1).astype(float)

        # slot list for a 32-team main bracket: (team array, seed number array)
        if F == 40:
            main = [None] * 32
            for sd in range(1, 25):
                main[sd - 1] = (seeds[:, sd - 1], np.full(SIMS, sd))
            for sd in range(25, 33):                   # play-in: sd vs 65-sd, higher seed hosts
                x, y = seeds[:, sd - 1], seeds[:, 64 - sd]
                w = play(x, y, np.ones(SIMS, bool), np.zeros(SIMS, bool))
                main[sd - 1] = (w, np.where(w == x, sd, 65 - sd))
        else:
            main = [(seeds[:, sd - 1], np.full(SIMS, sd)) for sd in range(1, 33)]
        slots = [main[sd - 1] for sd in bracket_order(32)]
        rnd = 0
        while len(slots) > 1:
            rnd += 1
            nxt = []
            for j in range(0, len(slots), 2):
                (t1, s1), (t2, s2) = slots[j], slots[j + 1]
                better = s1 <= s2
                x = np.where(better, t1, t2); y = np.where(better, t2, t1)
                sx = np.minimum(s1, s2); sy = np.maximum(s1, s2)
                if len(slots) <= 8:                    # Great 8 onward: neutral
                    xh = yh = np.zeros(SIMS, bool)
                elif F == 40:                          # higher seed hosts
                    xh, yh = np.ones(SIMS, bool), np.zeros(SIMS, bool)
                else:                                  # regionals at the pod's top seed (1-8)
                    xh, yh = sx <= 8, np.zeros(SIMS, bool)
                w = play(x, y, xh, yh)
                ws = np.where(w == x, sx, sy)
                nxt.append((w, ws))
            slots = nxt
            survivors = np.concatenate([t for t, _ in slots])
            key = {16: "r16", 8: "g8", 4: "f4", 2: "final", 1: "champ"}.get(len(slots))
            if key:
                np.add.at(reach[key], survivors, 1)

        rows = []
        for k in range(n):
            i = ci[k]; tid = R.co_ids[i]
            row = {"id": tid, "league": league_of[i],
                   "lg": round(float(champ[i].mean()), 4),
                   "auto": round(reach["auto"][k] / SIMS, 4),
                   "seed": round(seed_sum[k] / seed_cnt[k], 1) if seed_cnt[k] else None}
            for key in ("field", "top8", "r16", "g8", "f4", "final", "champ"):
                row[key] = round(reach[key][k] / SIMS, 4)
            rows.append(row)
        rows.sort(key=lambda r: (-r["champ"], -r["final"], -r["f4"], -r["g8"], -r["field"]))
        out["classes"][c] = {"field": F, "teams": rows,
                             "leagues5": sorted({league_of[i] for i in ci if league_of[i] and len(members[league_of[i]]) >= MIN_LEAGUE})}
        # ---- one projected bracket: likeliest champion of each 5+ league, then the best average ratings
        avg = rs.mean(1)
        apct = au.mean(1)
        fav = {}
        for k in range(n):
            lg = league_of[ci[k]]
            # the league's likeliest outright champion may play in another class
            if lg and len(members[lg]) >= MIN_LEAGUE and apct[k] > 0 and apct[k] >= max(auto[i].mean() for i in members[lg]):
                fav.setdefault(lg, k)
        order = [int(k) for k in np.argsort(-avg) if ok[k]]
        autos = [k for k in order if k in fav.values()][:F]
        rest = [k for k in order if k not in autos]
        field = sorted(autos + rest[:F - len(autos)], key=lambda k: -avg[k])
        lgs = [league_of[i] for i in ci]
        where = towns([teams[R.co_ids[i]] for i in ci])
        B = project_bracket(F, field, avg, lgs, lambda a, b: float(Mn[a, b]), lambda a, b: float(Tn[a, b]), hca_pts, sigma, where)
        tid = lambda k: R.co_ids[ci[k]]
        out["classes"][c]["bracket"] = {
            "line": [tid(k) for k in B["line"]], "auto": [tid(k) for k in autos],
            "moves": [[tid(a), frm, to, tid(b), tid(opp)] for a, frm, to, b, opp in B["moves"]],
            "travel": [[tid(a), frm, to, tid(b), miles] for a, frm, to, b, miles in B["travel"]],
            "left": B["left"], "playin": B["playin"], "rounds": B["rounds"],
            "out": [tid(k) for k in rest[F - len(autos):][:4]],
            "short": [[tid(k), listed[tid(k)]] for k in field if listed[tid(k)] < MIN_GAMES]}
        if today.isoformat() >= SELECTION.get(c, SELECTION_REST):
            del out["classes"][c]["bracket"]
        print(f"   bracket: {len(autos)} auto, {len(B['moves'])} moved, {len(B['left'])} league games left", file=sys.stderr)
        top = rows[0]
        print(f"{c}: {n} teams, field {F}; favorite {teams[top['id']]['name']} {top['champ']:.1%}", file=sys.stderr)
    json.dump(out, open(OUT, "w"), separators=(",", ":"))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
