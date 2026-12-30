#!/usr/bin/env python3
"""Team scouting stats for basketball (KenPom-style), from the stat lines in data/boxlines.json.
Writes site/data[/girls]/teamstats.json, shown on each team's page.

A team's offense comes from its own stat lines and its defense from its opponents' lines, so one
side's box score is enough for most stats. Rebounding, block and non-steal turnover rates need both.
Every rate is season totals over season totals, not an average of games.
"""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from boxscores import LINE, POSS_RANGE, possessions

MIN_ATT = 20           # attempts before a 3P% or FT% is shown
MIN_G = 3              # games with the needed columns before a stat is shown
# order of the values in the file; mirrored by TSTATS in site/app.js
STATS = ("ppp", "efg", "to", "or", "ftr", "p3", "p2", "ft", "blk", "stl", "nst", "r3", "ast", "d3", "d2", "d1")


def clean(line, score):
    """A usable stat line as a dict, with None for columns the scorer didn't keep; or None."""
    s = dict(zip(LINE, line))
    if abs(s["Pts"] - score) > max(4, 0.1 * score):                            # not the whole team, or the wrong game
        return None
    if s["FGA"] < 20 or s["FGM"] > 0.8 * s["FGA"] or s["FTM"] > s["FTA"] or s["3PM"] > s["FGM"]:
        return None
    if s["3PA"] < max(s["3PM"], 1) or s["3PA"] > s["FGA"] or (s["3PA"] == s["3PM"] and s["3PM"] > 2):
        s["3PA"] = None                                                        # threes not tracked
    if s["FTA"] == s["FTM"] and s["FTM"] > 9:
        s["FTA"] = None
    for k in ("OReb", "DReb", "TO", "Ast", "Stl"):                             # zero = not kept
        s[k] = s[k] or None
    s["poss"] = None
    if None not in (s["OReb"], s["TO"], s["FTA"]):
        s["poss"] = possessions(s)
    return s


def rates(own, opp, pts):
    """{stat: (numerator, denominator)} for one side's offense in one game; own/opp may be None."""
    r = {}
    poss = [x["poss"] for x in (own, opp) if x and x["poss"]]
    poss = sum(poss) / len(poss) if poss else None
    if poss:
        r["ppp"] = pts, poss
    if own:
        three = own["3PA"] is not None
        if three:
            r["efg"] = own["FGM"] + 0.5 * own["3PM"], own["FGA"]
            r["p3"] = own["3PM"], own["3PA"]
            r["p2"] = own["FGM"] - own["3PM"], own["FGA"] - own["3PA"]
            r["r3"] = own["3PA"], own["FGA"]
            tot = 2 * own["FGM"] + own["3PM"] + own["FTM"]
            r["d3"], r["d2"], r["d1"] = (3 * own["3PM"], tot), (2 * (own["FGM"] - own["3PM"]), tot), (own["FTM"], tot)
        if own["FTA"] is not None:
            r["ftr"] = own["FTA"], own["FGA"]
            r["ft"] = own["FTM"], own["FTA"]
        if own["TO"] and poss:
            r["to"] = own["TO"], poss
        if own["Ast"]:
            r["ast"] = own["Ast"], own["FGM"]
        if opp:
            if own["OReb"] and opp["DReb"]:
                r["or"] = own["OReb"], own["OReb"] + opp["DReb"]
            if three and opp["Blk"] is not None:
                r["blk"] = opp["Blk"], own["FGA"] - own["3PA"]
            if own["TO"] and opp["Stl"] and poss and own["TO"] >= opp["Stl"]:      # else the two scorebooks disagree
                r["nst"] = own["TO"] - opp["Stl"], poss
    if opp and opp["Stl"] and poss:
        r["stl"] = opp["Stl"], poss
    return r


def main():
    teams, games, _ = core.load()
    lines = core.load_json("boxlines.json", {})
    blk = collections.Counter()                                                # teams that never enter a block don't track them
    for g in lines.values():
        for t, ln in g.items():
            blk[t] += ln[LINE.index("Blk")]
    acc = {t: [collections.defaultdict(lambda: [0.0, 0.0, 0]) for _ in "od"] for t in teams}
    n = {t: [0, 0, 0] for t in teams}                                          # finals, own lines, opponents' lines
    bad = 0
    for g in games:
        if not core.is_final(g) or g.get("ff"):
            continue
        got, sc = lines.get(g["id"], {}), {}
        for side in ("home", "away"):
            t = g[side]["sid"]
            c = clean(got[t], g[side]["score"]) if t in got else None
            bad += t in got and c is None
            if c and not blk[t]:
                c["Blk"] = None
            sc[side] = c
        for me, them in (("home", "away"), ("away", "home")):
            t = g[me]["sid"]
            if t not in teams:
                continue
            n[t][0] += 1; n[t][1] += bool(sc[me]); n[t][2] += bool(sc[them])
            for k, (a, b, sa) in enumerate(((sc[me], sc[them], g[me]["score"]), (sc[them], sc[me], g[them]["score"]))):
                for s, (x, y) in rates(a, b, sa).items():
                    if y > 0:
                        z = acc[t][k][s]
                        z[0] += x; z[1] += y; z[2] += 1

    def val(z, s):
        return None if z[2] < MIN_G or z[1] <= 0 or (s in ("p3", "ft") and z[1] < MIN_ATT) else round(100 * z[0] / z[1], 2)
    out = {t: {"n": n[t], "o": [val(acc[t][0][s], s) for s in STATS], "d": [val(acc[t][1][s], s) for s in STATS]} for t in teams if n[t][0]}
    json.dump({"min": MIN_G, "stats": STATS, "t": out}, open(os.path.join(core.OUT, "teamstats.json"), "w"), separators=(",", ":"))
    full = sum(1 for t in out.values() if t["o"][1] is not None)
    print(f"team stats: {len(out)} teams, {full} with offense, {sum(1 for t in out.values() if t['d'][1] is not None)} with defense; {bad} stat lines set aside")


if __name__ == "__main__":
    main()
