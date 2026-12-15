# COPom — Colorado boys basketball ratings

KenPom/IndyPom-style opponent-adjusted ratings for every CHSAA boys varsity basketball team.

- `scripts/scrape.py` — public MaxPreps scoreboards (every date of the season) + class/league standings → `data/games_2026-27.json`, `data/teams.json`
- `scripts/prior.py` — last season's final MaxPreps ratings → `data/prior_2025-26.json` (early-season prior; run once)
- `scripts/model.py` — weighted ridge fit of points scored/allowed (AdjO/AdjD/AdjEM), projections, SOS, projected records → `site/data/data.json`; keeps `data/proj_history.json` so finals show their pregame projection
- `site/` — static site (no build): `index.html`, `app.js`, `styles.css`. Views via `?view=` (rankings, scoreboard, matchups, method) and `?team=<schoolId>`.

Update: `./update.sh` (then deploy `site/`). Preview: `cd site && python3 -m http.server 8731`.
