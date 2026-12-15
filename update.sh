#!/bin/bash
# Refresh scores/schedules from MaxPreps and rebuild ratings + site/data/data.json
set -e
cd "$(dirname "$0")"
python3 scripts/scrape.py 2026-27
python3 scripts/model.py
