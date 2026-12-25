# COPom — Colorado boys basketball ratings

KenPom/IndyPom-style opponent-adjusted ratings for every CHSAA boys varsity basketball team.

- `scripts/scrape.py` — public MaxPreps scoreboards (every date of the season) + class/league standings → `data/games_2026-27.json`, `data/teams.json`
- `scripts/prior.py` — last season's final MaxPreps ratings → `data/prior_2025-26.json` (early-season prior; run once)
- `scripts/core.py` — shared rating fit + day-by-day out-of-sample backtest
- `scripts/tune.py` — weekly self-tuning: replays the season, searches model settings by log loss, fits win-prob sigma → `data/params.json` (only replaces settings if log loss improves ≥0.002)
- `scripts/model.py` — weighted ridge fit of points scored/allowed (AdjO/AdjD/AdjEM), projections, SOS, projected records → `site/data/data.json`; keeps `data/proj_history.json` so finals show their pregame projection
- `site/` — static site (no build): `index.html`, `app.js`, `styles.css`. Views via `?view=` (rankings, scoreboard, matchups, method) and `?team=<schoolId>`.

Update: `./update.sh` (`./update.sh --tune` to re-tune too; GitHub Actions tunes on the Monday 3:15am run, or via Run workflow → tune) (then deploy `site/`). Preview: `cd site && python3 -m http.server 8731`.

## Baseball

`COPOM_GENDER=baseball` runs the same scripts for boys baseball (`data/baseball/`, `site/data/baseball/`, pages under `/baseball`). Differences: scores are rated on a square-root scale (see `core.py`), home advantage is tuned from wins, and there are no possessions, bracket odds or Packard comparison. `scripts/pitchers.py` (run after `model.py`) reads each game's stats page and writes `pitchers.json` for the starting-pitcher picker on the matchup page; saved projections don't use starters.

- Finished season (2026, shown until 2027 games start): `past_season.py` → `prior.py` → `outside.py` → `tune.py` → `backfill.py` → `model.py` → `pitchers.py`
- Live season (from March 2027): set `SEASON` for baseball to `"2026-27"` in `config.py`, run `prior.py` once and delete `data/baseball/proj_history.json`, then `scrape.py` → `sites.py` → `outside.py` → `tune.py` → `model.py` → `pitchers.py` on each update. **Not in the GitHub Actions workflow yet.**

## Past seasons

Finished seasons are kept at `/2025-26/`, `/2024-25/` and the same under `/girls/` (the season menu in the page bar). They use final scores only, no box scores, so ratings are per game. To add one (example: 2023-24), add its MaxPreps class ids to `scripts/config.py`, then for each of `COPOM_GENDER=boys` and `girls`:

```
export COPOM_SEASON=2023-24
python3 scripts/past_season.py && python3 scripts/prior.py && python3 scripts/outside.py
python3 scripts/tune.py && python3 scripts/backfill.py && python3 scripts/model.py
```

and add the season to `SEASONS` in `site/app.js`. The scheduled refresh never touches past seasons.
