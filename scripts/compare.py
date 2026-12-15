#!/usr/bin/env python3
"""Head-to-head: COPom vs Packard Power Rankings (packardpowerrankings.com).

On each run, for every game scheduled TODAY (Denver time) between two Colorado teams,
save Packard's prediction once, before tip-off, from its public matchup feed
(/api/predictions/<team1>/<team2>/<team1 home?>; false = neutral). COPom's own
prediction is the last projection made before game day (data/proj_history.json).

Then score both on the same set of finals: favorite-won %, average margin miss,
and Brier score. Writes data/compare_packard.json (saved predictions + team-name
map) and <site data>/compare.json (scores for the Methodology page).

(Massey Ratings is behind a bot check, so it can't be tracked automatically.)
"""
import json, os, re, sys, time, difflib, urllib.parse, urllib.request, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import DATA, OUT, GENDER
import core

API = "https://packardpowerrankings.com/api"
PK_GENDER = "mens" if GENDER == "boys" else "womens"
Q = f"sport_type=basketball&gender={PK_GENDER}&level=high_school"
UA = "Mozilla/5.0 (compatible; COPom ratings comparison)"
PATH = os.path.join(DATA, "compare_packard.json")


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def norm(s):
    s = s.lower().replace("&", " and ").replace("st.", "saint").replace("mt.", "mount")
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = re.sub(r"\b(high school|school|hs|the)\b", " ", s)
    return " ".join(s.split())


# MaxPreps name -> Packard name where the rules below can't tell
OVERRIDES = {
    "Bishop Machebeuf": "Machebeuf", "Cripple Creek-Victor": "Cripple Creek", "Fruita Monument": "Fruita",
    "Genoa-Hugo/Karval": "Genoa-Hugo", "Grand Junction Central": "GJ Central", "Kim/Branson": "Kim",
    "Montezuma-Cortez": "Cortez", "Robert F. Smith STEAM Academy": "RF Smith STEAM", "William Smith": "Smith",
    "Beth Eden Baptist": "Beth Eden", "DSST: Elevate Northeast": "Denver Science-Elevate",
    "Aurora West College Prep Academy": "Aurora West College Prep", "Victory Prep Academy": "Victory Prep",
    "Union Colony Prep": "Union Colony", "Ascent Classical Academy Northern Colorado": "Ascent Classical Northern",
}
GENERIC = r"\b(academy|charter|classical|school|community)\b"


def variants(name):
    """Ways Packard might write a MaxPreps school name, most specific first."""
    v = [name]
    if name.startswith("DSST: "):
        v.append("Denver Science-" + name[6:])
    v.append(re.sub(r"\b(academy|school)\b", " ", name, flags=re.I))
    v.append(re.sub(r"\b(academy|charter|school|prep)\b", " ", name, flags=re.I))
    v.append(re.sub(GENERIC, " ", name, flags=re.I))
    return v


def build_map(teams, store):
    """our team id -> Packard team name (kept in the store; only new teams are matched)."""
    m = store.setdefault("names", {})
    missing = [t for t in teams if not m.get(t)]
    if not missing:
        return m
    names = [x["team_name"] for x in fetch(f"{API}/predictions?{Q}")["data"]["teams"]]
    names = [n for n in names if not n.endswith(" JV") and not re.search(r" [A-Z]{2}$", n)]   # no JV / out-of-state
    by_norm = {}
    for n in names:
        by_norm.setdefault(norm(n), []).append(n)
    keys = list(by_norm)
    for t in missing:
        nm = teams[t]["name"]
        if nm in OVERRIDES and OVERRIDES[nm] in names:
            m[t] = OVERRIDES[nm]; continue
        hit = None
        for v in variants(nm):
            hit = by_norm.get(norm(v))
            if hit:
                break
        if not hit:
            close = difflib.get_close_matches(norm(nm), keys, 1, 0.88)
            hit = by_norm.get(close[0]) if close else None
        m[t] = hit[0] if hit and len(hit) == 1 else None
    seen = {}
    for t, v in m.items():
        if v:
            seen.setdefault(v, []).append(t)
    for v, ts in seen.items():
        if len(ts) > 1:          # keep only an exact name match, if any
            for t in ts:
                if norm(teams[t]["name"]) != norm(v):
                    m[t] = None
    return m


def score(rows, key):
    """rows: finals with predictions; key picks ('copom'|'packard') -> (home win prob, home margin)."""
    if not rows:
        return None
    hp = [r[key]["hp"] for r in rows]; m = [r[key]["m"] for r in rows]
    act = [r["hs"] - r["as"] for r in rows]
    won = [1.0 if a > 0 else 0.0 for a in act]
    return {"games": len(rows),
            "correct": sum(1 for p, a in zip(hp, act) if (p >= 0.5) == (a > 0)),
            "mae": round(sum(abs(x - a) for x, a in zip(m, act)) / len(rows), 2),
            "brier": round(sum((p - w) ** 2 for p, w in zip(hp, won)) / len(rows), 4)}


def main():
    today = dt.date.fromisoformat(os.environ.get("COPOM_TODAY", dt.date.today().isoformat()))
    teams, games, _ = core.load()
    sites = core.load_sites()
    store = json.load(open(PATH)) if os.path.exists(PATH) else {}
    preds = store.setdefault("preds", {})
    names = build_map(teams, store)
    # 1) save Packard's pregame prediction for today's games
    new = 0
    for g in games:
        h, a = g["home"]["sid"], g["away"]["sid"]
        if g["date"] != today.isoformat() or g["state"] != "pregame" or g["id"] in preds:
            continue
        if not (names.get(h) and names.get(a)):
            continue
        neutral = bool(sites.get(g["id"], {}).get("n"))
        url = f"{API}/predictions/{urllib.parse.quote(names[h])}/{urllib.parse.quote(names[a])}/{'false' if neutral else 'true'}?{Q}"
        try:
            d = fetch(url)
            hs, as_ = float(d[names[h]]), float(d[names[a]])
            hp = float(d["win_probability"][names[h]])
        except Exception as e:
            print(f"  {names[h]} vs {names[a]}: {e}", file=sys.stderr)
            continue
        preds[g["id"]] = {"date": g["date"], "hs": round(hs, 1), "as": round(as_, 1), "hp": round(hp, 4),
                          "m": round(hs - as_, 1), "neutral": neutral, "saved": dt.datetime.now().isoformat(timespec="minutes")}
        new += 1
        time.sleep(0.6)
    json.dump(store, open(PATH, "w"), indent=0, sort_keys=True)
    # 2) score both models on the same finals
    hist = json.load(open(os.path.join(DATA, "proj_history.json"))) if os.path.exists(os.path.join(DATA, "proj_history.json")) else {}
    rows = []
    for g in games:
        p, c = preds.get(g["id"]), hist.get(g["id"])
        if not (p and c and core.is_final(g)) or c.get("asof", "") >= g["date"]:
            continue
        rows.append({"hs": g["home"]["score"], "as": g["away"]["score"], "packard": p,
                     "copom": {"hp": c["hp"], "m": c["m"]}})
    out = {"since": min((p["date"] for p in preds.values()), default=None), "asof": today.isoformat(),
           "copom": score(rows, "copom"), "packard": score(rows, "packard"),
           "unmatched": sorted(teams[t]["name"] for t, v in names.items() if not v and t in teams)}
    json.dump(out, open(os.path.join(OUT, "compare.json"), "w"), indent=0)
    mapped = sum(1 for v in names.values() if v)
    print(f"Packard: {new} new predictions saved; {mapped}/{len(teams)} teams matched; scored {len(rows)} games "
          f"COPom={out['copom']} Packard={out['packard']}")


if __name__ == "__main__":
    main()
