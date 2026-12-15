"""Shared settings. COPOM_GENDER=girls switches every script to girls basketball
(MaxPreps URLs, season/class IDs, and separate data/output folders); default is boys."""
import os, datetime as dt

GENDER = os.environ.get("COPOM_GENDER", "boys")
assert GENDER in ("boys", "girls"), GENDER
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if GENDER == "boys":
    DATA = os.path.join(ROOT, "data")
    OUT = os.path.join(ROOT, "site", "data")
    SPORT = "basketball"                       # MaxPreps path segment after /<state>/
    SEASONS = {
        "2026-27": dict(ssid="a5dadf08-21fb-4889-bd84-1d0c6816e29a", start=dt.date(2026, 11, 20), end=dt.date(2027, 3, 15)),
        "2025-26": dict(ssid="ee7cf537-7394-4430-88ca-becaabda286c", start=dt.date(2025, 11, 20), end=dt.date(2026, 3, 15)),
    }
    CLASSES = {
        "1A": "27f343be-02bb-4827-bf35-61ad8e98e418",
        "2A": "feedab8c-3c6b-45ce-8bdf-9fbb6858b031",
        "3A": "16c91f69-dc21-4259-af55-296606c111e5",
        "4A": "31cfdac1-6c7f-4bfe-b497-b5170ba9d483",
        "5A": "a761adf1-cacf-4b48-9652-fe5b4ce08e51",
        "6A": "ad680c25-6629-4d87-aaa1-4a857cd58de5",
    }
else:
    DATA = os.path.join(ROOT, "data", "girls")
    OUT = os.path.join(ROOT, "site", "data", "girls")
    SPORT = "basketball/girls"
    SEASONS = {
        "2026-27": dict(ssid="e3e91f97-0b3e-4627-9b25-52d957e3aad5", start=dt.date(2026, 11, 20), end=dt.date(2027, 3, 15)),
    }
    CLASSES = {
        "1A": "5fd14ebf-ede0-434c-a94b-0733e9b1724d",
        "2A": "912fafa2-f83e-419d-9e41-e53ff6caf1e1",
        "3A": "ebe081f2-fd4c-4027-86d9-1a04fd9a4e7f",
        "4A": "275102e6-ff17-4d38-b08b-f86ffae019b3",
        "5A": "18c4379b-60e4-4e18-8be5-2cf27fa5543f",
        "6A": "6748582f-7246-4e18-8626-e7294dd85046",
    }

os.makedirs(DATA, exist_ok=True)
os.makedirs(OUT, exist_ok=True)


def mp(state, path):
    """MaxPreps URL for this sport, e.g. mp("co", "26-27/rankings/1/")."""
    return f"https://www.maxpreps.com/{state}/{SPORT}/{path}"
