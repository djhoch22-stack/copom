"""Shared rating fit used by model.py (daily ratings) and tune.py (weekly self-tuning).

Model: points scored by team A vs team B
    pts = mu + O_A - D_B + hca * (home_A - home_B) / 2
fit by weighted ridge regression (normal equations) over rated finals before `asof`.
"""
import json, math, os, re, sys, datetime as dt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import ROOT, DATA, OUT, GENDER, BASEBALL, SOFTBALL, PAST, SEASON, PRIOR_SEASON

DEFAULT_PARAMS = {
    "half_life": 45.0,      # days; recency weight halves every half_life days (floor 50%)
    "blowout": 20.0,        # margins above this are down-weighted
    "prior_games": 2.5,     # pseudo-game weight of last season's rating at 0 rated games
    "prior_fade": 8.0,      # prior weight reaches zero at this many rated games
    "ridge": 0.4,           # shrink every team toward its prior target
    "oos_weight": 4.0,      # pseudo-games anchoring outside opponents to their MaxPreps rating
    "mode": "pts",          # "pts" = points per game; "eff" = per 100 possessions + tempo
}
DEFAULT_SIGMA = 12.5
GRACE_DAYS = 14         # schools with no games come off the site this long after the first game
# Baseball is rated on a square-root scale: x = RUN_K * sqrt(runs + RUN_C). The 12th run says less
# than the 2nd, and expected runs can't go negative. It beat plain runs (and logs) out of sample.
RUN_K, RUN_C = 4.0, 0.375
RUN_MU = 10.7 if SOFTBALL else 9.9     # average score on that scale: the baseline until games are played
if BASEBALL:
    # home_edge replaces the fitted home term when predicting: home teams win more often but skip
    # their last at-bat when ahead, so run margins hide their edge. tune.py picks it from wins.
    DEFAULT_PARAMS.update(blowout=11.0, ridge=2.0, prior_games=0.5, prior_fade=15.0, home_edge=0.5)
    DEFAULT_SIGMA = 4.2


def to_runs(f, x):
    """Expected runs for a fitted square-root-scale score x (f = a fit from Rater.fit)."""
    return (np.maximum(x, 0.0) ** 2 + f["resid_var"]) / RUN_K ** 2 - RUN_C


def projection(f, hp, ap, sigma):
    """Projected score and home win chance from a predict() pair, as saved for the site."""
    p = 0.5 * (1 + math.erf((hp - ap) / sigma / math.sqrt(2)))
    if BASEBALL:
        hp, ap = float(to_runs(f, hp)), float(to_runs(f, ap))
    hs, as_ = round(hp), round(ap)
    if hs == as_:
        if hp >= ap: hs += 1
        else: as_ += 1
    return {"hs": hs, "as": as_, "hp": round(p, 3), "m": round(hp - ap, 1)}


def load():
    teams = json.load(open(os.path.join(DATA, "teams.json")))
    games = json.load(open(os.path.join(DATA, f"games_{SEASON}.json")))
    # baseball: start.py's starting ratings (last season's rating + returning players) once they exist
    start = os.path.join(DATA, f"start_{SEASON}.json")
    prior_raw = json.load(open(start if os.path.exists(start) else os.path.join(DATA, f"prior_{PRIOR_SEASON}.json")))
    return teams, games, prior_raw


def on_site(teams, games, today):
    """Teams to rank and show. Every school counts until GRACE_DAYS after the season's first game;
    from then on, only schools with a game (played or scheduled). Hidden schools stay in teams.json
    and every run checks again, so one that adds a game comes back by itself."""
    if not games or (today - dt.date.fromisoformat(min(g["date"] for g in games))).days < GRACE_DAYS:
        return teams
    busy = {g[s]["sid"] for g in games for s in ("away", "home")}
    return {i: t for i, t in teams.items() if i in busy}


# tournament games MaxPreps shows as home/away with no venue posted, confirmed by hand
NEUTRAL_FIX = {"ebf949e1-efc4-476c-a5c3-3bec5c0d6f8a"}      # boys, Platte Valley-SkyView, Katte Classic, Dec 18 2026


def load_sites():
    """{contest_id: {"n": 1 if neutral site, "t": tournament name}} from sites.py (may be missing)."""
    p = os.path.join(DATA, "sites.json")
    return json.load(open(p)) if os.path.exists(p) else {}


def load_params():
    """Tuned settings if tune.py has produced them, else defaults."""
    p = os.path.join(DATA, "params.json")
    if os.path.exists(p):
        t = json.load(open(p))
        params = dict(DEFAULT_PARAMS, **t.get("params", {}))
        return params, t
    return dict(DEFAULT_PARAMS), None


def is_final(g):
    return g["state"] == "boxscore" and g["away"]["score"] is not None and g["home"]["score"] is not None


def load_json(name, default):
    p = os.path.join(DATA, name)
    return json.load(open(p)) if os.path.exists(p) else default


class Rater:
    """Holds the team index + last-season ratings; fits ratings as of any date.

    Teams 0..n_co-1 are classified Colorado schools (ranked). Teams after that are
    outside opponents (out-of-state / unclassified) that have a MaxPreps rating; they
    are fit too, anchored to that rating, so games against them count.

    mode "pts": ratings are points per game.  mode "eff": ratings are points per 100
    possessions plus a separate tempo fit (possessions from box scores where posted,
    otherwise estimated from the final score).
    """

    def __init__(self, teams, games, prior_raw):
        self.teams = teams
        self.co_ids = sorted(teams)
        self.n_co = len(self.co_ids)
        outside = load_json("outside.json", {"opponents": {}, "co_current": {}})
        self.outside = outside.get("opponents", {})
        self.co_current = outside.get("co_current", {})
        self.ids = self.co_ids + sorted(k for k in self.outside if k not in teams)
        self.idx = {t: i for i, t in enumerate(self.ids)}
        self.N = len(self.ids)
        self.is_co = np.arange(self.N) < self.n_co
        self.games = games
        self.sites = load_sites()
        box = load_json("boxscores.json", {})
        self.pr = np.array([prior_raw.get(t, {}).get("rating") if prior_raw.get(t, {}).get("rating") is not None else np.nan
                            for t in self.co_ids], dtype=float)
        self.cls = [teams[t]["cls"] for t in self.co_ids]
        self.out_rating = np.array([self.outside[t]["rating"] for t in self.ids[self.n_co:]], dtype=float)
        self.co_cur = np.array([self.co_current.get(t, np.nan) for t in self.co_ids], dtype=float)
        # all rated finals as arrays, sorted by date
        rg = [g for g in games if self.rated(g)]
        rg.sort(key=lambda g: g["date"])
        self.rg = rg
        self.g_date = np.array([dt.date.fromisoformat(g["date"]).toordinal() for g in rg])
        self.g_a = np.array([self.idx[g["away"]["sid"]] for g in rg], dtype=int)
        self.g_h = np.array([self.idx[g["home"]["sid"]] for g in rg], dtype=int)
        self.g_as = np.array([g["away"]["score"] for g in rg], dtype=float)
        self.g_hs = np.array([g["home"]["score"] for g in rg], dtype=float)
        if BASEBALL:
            self.g_as, self.g_hs = RUN_K * np.sqrt(self.g_as + RUN_C), RUN_K * np.sqrt(self.g_hs + RUN_C)
        self.g_neu = np.array([self.neutral(g) for g in rg], dtype=float)
        self.g_co = self.is_co[self.g_a] & self.is_co[self.g_h]          # both teams classified CO
        # possessions: observed where a box score exists, else estimated from the score
        obs = np.array([(box.get(g["id"]) or {}).get("poss") or np.nan for g in rg], dtype=float)
        self.g_obs = ~np.isnan(obs)
        tot = self.g_hs + self.g_as; mar = np.abs(self.g_hs - self.g_as)
        X = np.column_stack([np.ones(len(rg)), tot, mar])
        if self.g_obs.sum() >= 30:
            self.poss_coef = np.linalg.lstsq(X[self.g_obs], obs[self.g_obs], rcond=None)[0]
        else:
            self.poss_coef = np.array([20.0, 0.38, -0.05])
        est = X @ self.poss_coef
        self.g_poss = np.clip(np.where(self.g_obs, obs, est), 35, 100)

    def neutral(self, g):
        s = self.sites.get(g["id"], {})
        return 1 if s.get("n") or g["id"] in NEUTRAL_FIX or (not BASEBALL and self.third_school(g, s.get("t"))) else 0

    def third_school(self, g, venue):
        """Basketball: MaxPreps calls a game home/away when one school lists it with "@", even at a tournament somewhere
        else. If the posted venue ("Wiggins High School", "at Wiggins HS") is a Colorado school that isn't playing, it is neutral."""
        if not venue:
            return None
        if not hasattr(self, "_venue"):
            self._venue = sorted({t["name"] for t in self.teams.values()}, key=len, reverse=True)
        for m in (re.search(r"(?:@|\bat)\s+(?:the\s+)?(.+)$", venue, re.I), re.search(r"^(?:the\s+)?(.+?\s+(?:High\s+School|School|HS))\b", venue, re.I)):
            if not m:
                continue
            v = re.sub(r"[^a-z0-9 ]", "", m.group(1).lower()).strip()
            for n in self._venue:
                k = re.sub(r"[^a-z0-9 ]", "", n.lower())
                if re.match(re.escape(k) + r"(?: (?:middle |high |school|hs)|$)", v):
                    return n if n not in (g["home"]["name"], g["away"]["name"]) else None
        return None

    def rated(self, g):
        return is_final(g) and g["away"]["sid"] in self.idx and g["home"]["sid"] in self.idx \
            and g["away"]["sid"] != g["home"]["sid"] and not g.get("ff")      # forfeits carry no score information

    def _weights(self, sel, asof_ord, params):
        hs, as_ = self.g_hs[sel], self.g_as[sel]
        age = asof_ord - self.g_date[sel]
        w = 0.5 + 0.5 * 0.5 ** (age / params["half_life"])
        m = np.abs(hs - as_)
        b = params["blowout"]
        return np.where(m > b, w * np.maximum(0.35, b / np.maximum(m, 1e-9)), w)

    def _solve(self, sel, asof_ord, params, prior_em, n_rated, eff):
        N = self.N
        P = 2 * N + 2
        a, h = self.g_a[sel], self.g_h[sel]
        hs, as_ = self.g_hs[sel], self.g_as[sel]
        if eff:
            poss = self.g_poss[sel]
            hs, as_ = 100 * hs / poss, 100 * as_ / poss
        home = 1.0 - self.g_neu[sel]          # 0 for neutral-site games: no home-court term
        w = self._weights(sel, asof_ord, params)
        M = np.zeros((P, P)); r = np.zeros(P)
        MU, HC = 2 * N, 2 * N + 1

        def add_rows(o_idx, d_idx, hsign, y, ww):
            # row: O[o] - D[d] + mu + hsign*0.5*hca = y, weight ww
            cols = [o_idx, N + d_idx, np.full_like(o_idx, MU), np.full_like(o_idx, HC)]
            vals = [np.ones(len(o_idx)), -np.ones(len(o_idx)), np.ones(len(o_idx)), 0.5 * hsign]
            for ci, vi in zip(cols, vals):
                for cj, vj in zip(cols, vals):
                    np.add.at(M, (ci, cj), ww * vi * vj)
                np.add.at(r, ci, ww * vi * y)

        add_rows(h, a, home, hs, w)
        add_rows(a, h, -home, as_, w)
        pw = params["prior_games"] * np.maximum(0.0, 1 - n_rated / params["prior_fade"]) + params["ridge"]
        pw = np.where(self.is_co, pw, params.get("oos_weight", 4.0) + params["ridge"])   # outside teams: fixed anchor
        target = prior_em / 2
        di = np.arange(N)
        M[di, di] += pw; r[di] += pw * target
        M[N + di, N + di] += pw; r[N + di] += pw * target
        if BASEBALL:
            M[MU, MU] += 2.0; r[MU] += 2.0 * RUN_MU
        M[MU, MU] += 1e-6; M[HC, HC] += 1e-6
        x = np.linalg.solve(M, r)
        return x[:N], x[N:2 * N], x[MU], x[HC]

    def _tempo(self, sel, asof_ord, params):
        """poss = t0 + T_a + T_h; observed possessions weigh 1, score-estimated 0.3."""
        N = self.N
        a, h = self.g_a[sel], self.g_h[sel]
        y = self.g_poss[sel]
        w = self._weights(sel, asof_ord, params) * np.where(self.g_obs[sel], 1.0, 0.3)
        M = np.zeros((N + 1, N + 1)); r = np.zeros(N + 1)
        cols = [a, h, np.full_like(a, N)]
        for ci in cols:
            for cj in cols:
                np.add.at(M, (ci, cj), w)
            np.add.at(r, ci, w * y)
        di = np.arange(N)
        M[di, di] += 1.5            # shrink tempo toward average
        M[N, N] += 1e-6
        x = np.linalg.solve(M, r)
        return x[:N], float(x[N])

    def fit(self, asof, params):
        """Ratings using only rated finals dated <= asof (a date)."""
        eff = params.get("mode", "pts") == "eff"
        asof_ord = asof.toordinal()
        sel = self.g_date <= asof_ord
        n_rated = np.bincount(self.g_a[sel], minlength=self.N) + np.bincount(self.g_h[sel], minlength=self.N)
        nc = self.n_co
        # pass 1 (no prior; outside teams loosely held at 0) calibrates MaxPreps' scale onto ours
        p1 = dict(params, oos_weight=0.0)
        O1, D1, _, _ = self._solve(sel, asof_ord, p1, np.zeros(self.N), n_rated, eff)
        em1 = (O1 + D1)[:nc]
        n_co = n_rated[:nc]
        mask = (~np.isnan(self.pr)) & (n_co >= 5)
        pr_mean = np.nanmean(self.pr)
        dflt = 0.43 if BASEBALL else 0.5 * (1.8 if eff else 1.0)
        slope = float(np.polyfit(self.pr[mask] - pr_mean, em1[mask], 1)[0]) if mask.sum() > 30 else dflt
        slope = min(max(slope, 0.3 * (1.8 if eff else 1)), 1.5 * (1.8 if eff else 1))
        prior_em = np.where(np.isnan(self.pr), np.nan, (self.pr - pr_mean) * slope)
        med = {}
        for c in set(self.cls):
            v = [prior_em[i] for i in range(nc) if self.cls[i] == c and not np.isnan(prior_em[i])]
            med[c] = float(np.median(v)) if v else 0.0
        prior_em = np.array([prior_em[i] if not np.isnan(prior_em[i]) else med[self.cls[i]] for i in range(nc)])
        shift = prior_em.mean()
        prior_em -= shift
        # outside teams: their MaxPreps rating, mapped via CO teams' current MaxPreps ratings vs our pass-1 fit
        if self.N > nc:
            m2 = (~np.isnan(self.co_cur)) & (n_co >= 3)
            if m2.sum() > 30:
                cm = np.nanmean(self.co_cur[m2])
                k, c0 = np.polyfit(self.co_cur[m2] - cm, em1[m2], 1)
                out_em = (self.out_rating - cm) * k + c0 - em1[m2].mean()
            else:
                out_em = (self.out_rating - pr_mean) * slope
            prior_em = np.concatenate([prior_em, out_em])
        O, D, mu, hca = self._solve(sel, asof_ord, params, prior_em, n_rated, eff)
        res = {"O": O, "D": D, "mu": float(mu), "hca": float(hca), "prior_em": prior_em, "eff": eff,
               "slope": slope, "n_rated": n_rated, "n_games": int(sel.sum())}
        if eff:
            res["T"], res["t0"] = self._tempo(sel, asof_ord, params)
            res["avg_total"] = 2 * float(mu) * (res["t0"] + 2 * float(np.mean(res["T"][:nc]))) / 100
        else:
            res["avg_total"] = 2 * float(mu)
        if BASEBALL:
            hp, ap = self._raw_predict(res, self.g_h[sel], self.g_a[sel], self.g_neu[sel])
            r = np.concatenate([self.g_hs[sel] - hp, self.g_as[sel] - ap])
            res["resid_var"] = float(np.mean(r ** 2)) if len(r) >= 1000 else 9.0
            res["hca"] = float(params["home_edge"])
        res["total_shrink"] = float(params.get("total_shrink", 1.0))
        return res

    def predict(self, f, h, a, neutral, shrink=None):
        """Projected (home points, away points) for team index arrays/ints h, a.
        The margin is used as fit; the combined total is pulled toward the average total by
        total_shrink (fit out of sample by tune.py: raw totals overshoot in high-scoring matchups)."""
        hp, ap = self._raw_predict(f, h, a, neutral)
        k = f.get("total_shrink", 1.0) if shrink is None else shrink
        tot = f["avg_total"] + k * (hp + ap - f["avg_total"])
        mar = hp - ap
        return (tot + mar) / 2, (tot - mar) / 2

    def totals_backtest(self, params):
        """Out-of-sample (raw predicted total, actual total) for CO-vs-CO games."""
        pt, at = [], []
        for d in sorted(set(self.g_date.tolist())):
            day = (self.g_date == d) & self.g_co
            if not day.any():
                continue
            f = self.fit(dt.date.fromordinal(d - 1), params)
            hp, ap = self.predict(f, self.g_h[day], self.g_a[day], self.g_neu[day], shrink=1.0)
            pt.extend((hp + ap - f["avg_total"]).tolist()); at.extend((self.g_hs[day] + self.g_as[day] - f["avg_total"]).tolist())
        return np.array(pt), np.array(at)

    def _raw_predict(self, f, h, a, neutral):
        hc = f["hca"] * (1 - np.asarray(neutral, dtype=float))
        he = f["mu"] + f["O"][h] - f["D"][a] + hc / 2
        ae = f["mu"] + f["O"][a] - f["D"][h] - hc / 2
        if f["eff"]:
            poss = f["t0"] + f["T"][h] + f["T"][a]
            return he * poss / 100, ae * poss / 100
        return he, ae

    def backtest(self, params, start=None, min_games=1, co_only=True):
        """Out-of-sample: for each game day, fit on games before it and predict that day's games.
        Returns arrays of (predicted home margin, actual home margin, min games of the two teams).
        co_only scores only games between two classified CO teams, so settings that add
        outside games are compared on the same set of games."""
        days = sorted(set(self.g_date.tolist()))
        if start is not None:
            days = [d for d in days if d >= start.toordinal()]
        pm, am, ng = [], [], []
        for d in days:
            day = self.g_date == d
            if co_only:
                day &= self.g_co
            if not day.any():
                continue
            f = self.fit(dt.date.fromordinal(d - 1), params)
            a, h = self.g_a[day], self.g_h[day]
            hp, ap = self.predict(f, h, a, self.g_neu[day])
            pm.extend((hp - ap).tolist())
            am.extend((self.g_hs[day] - self.g_as[day]).tolist())
            nr = np.where(self.is_co, f["n_rated"], 99)
            ng.extend(np.minimum(nr[a], nr[h]).tolist())
        pm, am, ng = np.array(pm), np.array(am), np.array(ng)
        keep = ng >= min_games
        return pm[keep], am[keep], ng[keep]
