"""Shared rating fit used by model.py (daily ratings) and tune.py (weekly self-tuning).

Model: points scored by team A vs team B
    pts = mu + O_A - D_B + hca * (home_A - home_B) / 2
fit by weighted ridge regression (normal equations) over rated finals before `asof`.
"""
import json, os, datetime as dt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
SEASON = "2026-27"

DEFAULT_PARAMS = {
    "half_life": 45.0,      # days; recency weight halves every half_life days (floor 50%)
    "blowout": 20.0,        # margins above this are down-weighted
    "prior_games": 2.5,     # pseudo-game weight of last season's rating at 0 rated games
    "prior_fade": 8.0,      # prior weight reaches zero at this many rated games
    "ridge": 0.4,           # shrink every team toward its prior target
}
DEFAULT_SIGMA = 12.5


def load():
    teams = json.load(open(os.path.join(DATA, "teams.json")))
    games = json.load(open(os.path.join(DATA, f"games_{SEASON}.json")))
    prior_raw = json.load(open(os.path.join(DATA, "prior_2025-26.json")))
    return teams, games, prior_raw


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


class Rater:
    """Holds the team index + last-season ratings; fits ratings as of any date."""

    def __init__(self, teams, games, prior_raw):
        self.teams = teams
        self.ids = sorted(teams)
        self.idx = {t: i for i, t in enumerate(self.ids)}
        self.N = len(self.ids)
        self.games = games
        self.sites = load_sites()
        self.pr = np.array([prior_raw.get(t, {}).get("rating") if prior_raw.get(t, {}).get("rating") is not None else np.nan
                            for t in self.ids], dtype=float)
        self.cls = [teams[t]["cls"] for t in self.ids]
        # all rated finals as arrays, sorted by date
        rg = [g for g in games if self.rated(g)]
        rg.sort(key=lambda g: g["date"])
        self.rg = rg
        self.g_date = np.array([dt.date.fromisoformat(g["date"]).toordinal() for g in rg])
        self.g_a = np.array([self.idx[g["away"]["sid"]] for g in rg], dtype=int)
        self.g_h = np.array([self.idx[g["home"]["sid"]] for g in rg], dtype=int)
        self.g_as = np.array([g["away"]["score"] for g in rg], dtype=float)
        self.g_hs = np.array([g["home"]["score"] for g in rg], dtype=float)
        self.g_neu = np.array([self.neutral(g) for g in rg], dtype=float)

    def neutral(self, g):
        return 1 if self.sites.get(g["id"], {}).get("n") else 0

    def rated(self, g):
        return is_final(g) and g["away"]["sid"] in self.idx and g["home"]["sid"] in self.idx \
            and g["away"]["sid"] != g["home"]["sid"]

    def _solve(self, sel, asof_ord, params, prior_em, n_rated):
        N = self.N
        P = 2 * N + 2
        a, h = self.g_a[sel], self.g_h[sel]
        hs, as_ = self.g_hs[sel], self.g_as[sel]
        home = 1.0 - self.g_neu[sel]          # 0 for neutral-site games: no home-court term
        age = asof_ord - self.g_date[sel]
        w = 0.5 + 0.5 * 0.5 ** (age / params["half_life"])
        m = np.abs(hs - as_)
        b = params["blowout"]
        w = np.where(m > b, w * np.maximum(0.35, b / np.maximum(m, 1e-9)), w)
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
        target = prior_em / 2
        di = np.arange(N)
        M[di, di] += pw; r[di] += pw * target
        M[N + di, N + di] += pw; r[N + di] += pw * target
        M[MU, MU] += 1e-6; M[HC, HC] += 1e-6
        x = np.linalg.solve(M, r)
        return x[:N], x[N:2 * N], x[MU], x[HC]

    def fit(self, asof, params):
        """Ratings using only rated finals dated <= asof (a date)."""
        asof_ord = asof.toordinal()
        sel = self.g_date <= asof_ord
        n_rated = np.bincount(self.g_a[sel], minlength=self.N) + np.bincount(self.g_h[sel], minlength=self.N)
        # pass 1 (no prior) calibrates last season's MaxPreps rating onto this margin scale
        O1, D1, _, _ = self._solve(sel, asof_ord, params, np.zeros(self.N), n_rated)
        em1 = O1 + D1
        mask = (~np.isnan(self.pr)) & (n_rated >= 5)
        pr_mean = np.nanmean(self.pr)
        slope = float(np.polyfit(self.pr[mask] - pr_mean, em1[mask], 1)[0]) if mask.sum() > 30 else 0.5
        slope = min(max(slope, 0.3), 1.5)
        prior_em = np.where(np.isnan(self.pr), np.nan, (self.pr - pr_mean) * slope)
        med = {}
        for c in set(self.cls):
            v = [prior_em[i] for i in range(self.N) if self.cls[i] == c and not np.isnan(prior_em[i])]
            med[c] = float(np.median(v)) if v else 0.0
        prior_em = np.array([prior_em[i] if not np.isnan(prior_em[i]) else med[self.cls[i]] for i in range(self.N)])
        prior_em -= prior_em.mean()
        O, D, mu, hca = self._solve(sel, asof_ord, params, prior_em, n_rated)
        return {"O": O, "D": D, "mu": float(mu), "hca": float(hca), "prior_em": prior_em,
                "slope": slope, "n_rated": n_rated, "n_games": int(sel.sum())}

    def backtest(self, params, start=None, min_games=1):
        """Out-of-sample: for each game day, fit on games before it and predict that day's games.
        Returns arrays of (predicted home margin, actual home margin, min games of the two teams)."""
        days = sorted(set(self.g_date.tolist()))
        if start is not None:
            days = [d for d in days if d >= start.toordinal()]
        pm, am, ng = [], [], []
        for d in days:
            prev = dt.date.fromordinal(d - 1)
            f = self.fit(prev, params)
            day = self.g_date == d
            a, h = self.g_a[day], self.g_h[day]
            hc = f["hca"] * (1 - self.g_neu[day])
            pred = (f["mu"] + f["O"][h] - f["D"][a] + hc / 2) - (f["mu"] + f["O"][a] - f["D"][h] - hc / 2)
            pm.extend(pred.tolist())
            am.extend((self.g_hs[day] - self.g_as[day]).tolist())
            ng.extend(np.minimum(f["n_rated"][a], f["n_rated"][h]).tolist())
        pm, am, ng = np.array(pm), np.array(am), np.array(ng)
        keep = ng >= min_games
        return pm[keep], am[keep], ng[keep]
