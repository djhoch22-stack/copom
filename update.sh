#!/bin/bash
# Refresh scores/schedules from MaxPreps and rebuild ratings + site/data/data.json
# (pass --tune to also re-tune model settings first)
set -e
cd "$(dirname "$0")"
python3 scripts/scrape.py 2026-27
python3 scripts/sites.py
python3 scripts/outside.py
python3 scripts/boxscores.py
[ "$1" = "--tune" ] && python3 scripts/tune.py
python3 scripts/model.py
python3 scripts/tourney.py
