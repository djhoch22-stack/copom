# COPom — Colorado basketball, baseball and softball ratings

KenPom/IndyPom-style opponent-adjusted ratings for every CHSAA boys varsity basketball team.

- `scripts/scrape.py` — public MaxPreps scoreboards (every date of the season) + class/league standings → `data/games_2026-27.json`, `data/teams.json`
- `scripts/prior.py` — last season's final MaxPreps ratings → `data/prior_2025-26.json` (early-season prior; run once)
- `scripts/core.py` — shared rating fit + day-by-day out-of-sample backtest
- `scripts/tune.py` — weekly self-tuning: replays the season, searches model settings by log loss, fits win-prob sigma → `data/params.json` (only replaces settings if log loss improves ≥0.002)
- `scripts/model.py` — weighted ridge fit of points scored/allowed (AdjO/AdjD/AdjEM), projections, SOS, projected records → `site/data/data.json`; keeps `data/proj_history.json` so finals show their pregame projection
- `site/` — static site (no build): `index.html`, `app.js`, `styles.css`. Views via `?view=` (rankings, scoreboard, matchups, method) and `?team=<schoolId>`.

Update: `./update.sh` (`./update.sh --tune` to re-tune too; GitHub Actions tunes on the Monday 3:15am run, or via Run workflow → tune) (then deploy `site/`). Preview: `cd site && python3 -m http.server 8731`.

## Baseball

`COPOM_GENDER=baseball` runs the same scripts for boys baseball (`data/baseball/`, `site/data/baseball/`, pages under `/baseball`). Differences: scores are rated on a square-root scale (see `core.py`), home advantage is tuned from wins, and there are no possessions, bracket odds or Packard comparison. `scripts/pitchers.py` (run after `model.py`) reads each game's stats page and writes `pitchers.json` and `lineups.json` for the starting-pitcher and lineup pickers on the matchup page; saved projections don't use them. `scripts/players.py` (run after `pitchers.py`) turns the same box scores into `players.json`: wOBA, wRC+, FIP, FIP− and an estimated WAR for the Players page.

- Live season (2027): GitHub Actions updates it once a day (6am) from December 25, 2026, then on every run from March 1 to June 6, 2027 (the "Baseball" step in `update.yml`), and re-tunes it on Mondays. The site switches `/baseball/` to it on December 25, 2026 (`BASEBALL_OPENS` in `site/app.js`). Until then `/baseball/` shows 2026. Until CHSAA's first contest date (`FIRST_GAMES`, March 6, 2027) the W–L column shows projected records.
- Finished seasons sit in `data/baseball/<season>/` and `site/data/baseball/<season>/`: `past_season.py` → `prior.py` → `outside.py` → `tune.py` → `backfill.py` → `model.py` → `pitchers.py` → `players.py`
- `rosters.py` — class years from MaxPreps rosters → `data/baseball/<season>/rosters.json` (run once per finished season). `start.py` — 2027 starting ratings: last season's rating blended with what the returning (non-senior) players produced → `data/baseball/start_2026-27.json`, used in place of the prior file. The 6am run rebuilds it, and reads the new rosters daily from February 22 to March 31 to add freshman share and transfers
- Next season (2028): run `rosters.py` for 2027 after the season, update the roster dates in `start.py`, then add its season and class ids to `config.py`, move the 2027 files into `2026-27/` folders, change `CURRENT`, `LIVE`, `BASEBALL_OPENS`, `FIRST_GAMES` (also the date in the preseason note) and the dates in `update.yml`, run `prior.py` once, and copy last season's `params.json` in as the starting settings.

## Softball

`COPOM_GENDER=softball` runs the baseball code for softball (`data/softball/`, `site/data/softball/`, pages under `/softball`), with its own starting average, play values and pitcher/lineup effects (`SOFTBALL` in `config.py`, `core.py`, `pitchers.py` and `players.py`; `SB` in `site/app.js`). Differences from baseball: three classes (3A–5A), a 15/12/10 run rule after 3/4/5 innings, and no pitch-count or rest rules.

- Softball is a fall sport. Season keys follow MaxPreps' school year, so `2026-27` is fall 2026 and the site labels it 2026. All six seasons (2021–2026) are finished and sit in `<season>/` folders. Build them with the same commands as a finished baseball season.
- Projected bracket: `scripts/bracket.py` (add it to the softball step in `update.yml`). `site/data/softball/2026-27/tourney.json` is a look back made with `COPOM_TODAY=2026-10-11`; its `replay` counts come from comparing with CHSAA's real brackets. Set `SELECTION` in `bracket.py` for the new season.
- Next season (fall 2027, planned to open about May 1, 2027 once MaxPreps lists it): add `2027-28` with its season and class ids to `config.py`, run `prior.py` once, copy starting settings into `params.json`, add the season to `SEASONS.softball` and a first-contest date (CHSAA: August 12, 2027) in `site/app.js`, and add a softball step to `update.yml`.

`scripts/winchance_test.py` (basketball) checks whether win chances are too cautious once teams have 8+ games. It changes nothing.

## Past seasons

Finished seasons are kept at `/2025-26/` back to `/2021-22/` and the same under `/girls/` (the season menu in the page bar). They use final scores only, no box scores, so ratings are per game. To add one (example: 2020-21), add its MaxPreps class ids to `scripts/config.py`, then for each of `COPOM_GENDER=boys` and `girls`:

```
export COPOM_SEASON=2020-21
python3 scripts/past_season.py && python3 scripts/prior.py && python3 scripts/outside.py
python3 scripts/tune.py && python3 scripts/backfill.py && python3 scripts/model.py
```

and add the season to `SEASONS` in `site/app.js`. The scheduled refresh never touches past seasons.

## Projected brackets
`scripts/bracket_rules.py` holds CHSAA's placement rules (league swaps, travel swaps, who can move). `tourney.py` uses it for basketball and `bracket.py` for baseball and softball; both write `tourney.json`, shown on the State Tournament page. `data/towns.json` has town coordinates (US Census). Each projection stops on the `SELECTION` dates, when CHSAA sets the real bracket. The baseball format is from the 2026 bulletin: check it, the game minimums and the `SELECTION` dates when the 2027 bulletin comes out.

## Team stats (basketball)
`boxscores.py` keeps every team's stat line in `data/boxlines.json` (and `data/girls/`); `teamstats.py` turns them into `site/data[/girls]/teamstats.json` for the scouting report on each team page. Ranks and averages are worked out in the browser so they can switch between state and class.

Baseball state tournaments (2A–5A) use the baseball committee's 2027 brackets (`double_elim` in `bracket.py`): 2A crosses second-round losers and plays one championship game; 3A–5A never cross and end in a best-of-three series.
