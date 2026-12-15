#!/bin/bash
# Refresh scores/schedules from MaxPreps and rebuild ratings for boys and girls
# (site/data/ and site/data/girls/). Pass --tune to also re-tune model settings first;
# pass boys or girls to do just one.
set -e
cd "$(dirname "$0")"
genders="boys girls"
for a in "$@"; do case "$a" in boys|girls) genders="$a";; esac; done
for g in $genders; do
  export COPOM_GENDER=$g
  python3 scripts/scrape.py 2026-27
  python3 scripts/sites.py
  python3 scripts/outside.py
  python3 scripts/boxscores.py
  case " $* " in *" --tune "*) python3 scripts/tune.py;; esac
  python3 scripts/model.py
  python3 scripts/tourney.py
  python3 scripts/compare.py || echo "compare ($g) failed; skipped"
done
