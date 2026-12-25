"""Shared settings. COPOM_GENDER=girls switches every script to girls basketball, and
COPOM_GENDER=baseball or softball to those sports (MaxPreps URLs, season/class IDs, and
separate data/output folders); default is boys basketball."""
import os, datetime as dt

GENDER = os.environ.get("COPOM_GENDER", "boys")
assert GENDER in ("boys", "girls", "baseball", "softball"), GENDER
SOFTBALL = GENDER == "softball"
BASEBALL = GENDER == "baseball" or SOFTBALL    # softball runs on the baseball code; SOFTBALL marks its own settings
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The live season in every sport. Until its data exists, the site opens baseball on the newest finished season.
# Softball is a fall sport: "2026-27" is fall 2026, already finished, so its next live season is 2027-28.
CURRENT = "2027-28" if SOFTBALL else "2026-27"
SEASON = os.environ.get("COPOM_SEASON", CURRENT)                       # season being worked on
PRIOR_SEASON = f"{int(SEASON[:4]) - 1}-{SEASON[2:4]}"                    # season its starting ratings come from
PAST = SEASON != CURRENT and SEASON < CURRENT     # an archived season: kept in its own <season>/ folder

if GENDER == "boys":
    DATA = os.path.join(ROOT, "data")
    OUT = os.path.join(ROOT, "site", "data")
    SPORT = "basketball"                       # MaxPreps path segment after /<state>/
    SEASONS = {
        "2026-27": dict(ssid="a5dadf08-21fb-4889-bd84-1d0c6816e29a", start=dt.date(2026, 11, 20), end=dt.date(2027, 3, 15)),
        "2025-26": dict(ssid="ee7cf537-7394-4430-88ca-becaabda286c", start=dt.date(2025, 11, 20), end=dt.date(2026, 3, 21)),
        "2024-25": dict(ssid="", start=dt.date(2024, 11, 20), end=dt.date(2025, 3, 22)),
        "2023-24": dict(ssid="", start=dt.date(2023, 11, 20), end=dt.date(2024, 3, 20)),
        "2022-23": dict(ssid="", start=dt.date(2022, 11, 20), end=dt.date(2023, 3, 20)),
        "2021-22": dict(ssid="", start=dt.date(2021, 11, 20), end=dt.date(2022, 3, 20)),
    }
    CLASSES = {
        "1A": "27f343be-02bb-4827-bf35-61ad8e98e418",
        "2A": "feedab8c-3c6b-45ce-8bdf-9fbb6858b031",
        "3A": "16c91f69-dc21-4259-af55-296606c111e5",
        "4A": "31cfdac1-6c7f-4bfe-b497-b5170ba9d483",
        "5A": "a761adf1-cacf-4b48-9652-fe5b4ce08e51",
        "6A": "ad680c25-6629-4d87-aaa1-4a857cd58de5",
    }
    if SEASON == "2025-26":
        CLASSES = {
            "1A": "e35db2ed-358c-4ddf-8f22-e4aab3c0a5a2",
            "2A": "1220982b-a5f1-454a-9669-c5c4b4f92d7f",
            "3A": "1b9a20e5-c2e4-4db0-acbd-e8e31c39c3d3",
            "4A": "533d237d-804b-4cc0-90c9-a777819f4e88",
            "5A": "ff12ed64-4704-473c-904f-631d76dbf9f8",
            "6A": "b5574a0c-7571-4d9a-bef0-86f91417c2e5",
        }
    elif SEASON == "2024-25":
        CLASSES = {
            "1A": "e12b24b8-5d53-4b9a-a92c-207fd8051ae1",
            "2A": "ec951f44-c1f0-4718-a319-981fb9aa3725",
            "3A": "a37fb56d-f9dc-444c-8dba-93f279277c0b",
            "4A": "447d34e2-cf0e-41ca-8ee4-1e17184c7d91",
            "5A": "1c06b4c5-9acb-4c6c-8f34-f105ecb39f2b",
            "6A": "db656809-b4ee-4f28-b8f5-8df79fdc6323",
        }
    elif SEASON == "2023-24":
        CLASSES = {
            "1A": "98550306-1fd7-4bdb-94ed-9e2e5b37df39",
            "2A": "71c01eb0-22d2-4763-b927-b389847e4f45",
            "3A": "100e611b-6e72-41c3-b18d-6cf7c9a53c2c",
            "4A": "2f034c1b-df4e-43e5-a562-7004b00b1dd0",
            "5A": "d3862482-7ca1-4283-94fe-43ee68b76d8f",
            "6A": "13a84429-6ef7-4def-aac3-c8ac405eabd8",
        }
    elif SEASON == "2022-23":
        CLASSES = {
            "1A": "87d0fdca-5798-495f-b124-118f83b00c2d",
            "2A": "c1fa2be3-e2ea-40bc-a6ab-8f3dcd9dc856",
            "3A": "32a564e6-0a9c-4c5c-a0e7-16ac5a7844f5",
            "4A": "3a807505-2f7e-44a5-bdf9-2ae0fe2f438d",
            "5A": "9bf95b77-0067-4b15-ad3c-dbf74cb0ad23",
            "6A": "bc4b764c-e11f-4f2a-a3cd-12ac0e3cd6a4",
        }
    elif SEASON == "2021-22":
        CLASSES = {
            "1A": "dd40637b-149c-49d4-9a42-cbc530a58635",
            "2A": "5f088420-8bac-4294-b5a0-f30cdf36f377",
            "3A": "ab98dea5-5335-48e3-b61f-09cfdaa99a7c",
            "4A": "2cff85eb-bd0f-4924-a0ad-18c0406a8edd",
            "5A": "88a9fe73-5eda-434d-8aec-7d69554d70ff",
        }
elif SOFTBALL:
    DATA = os.path.join(ROOT, "data", "softball")
    OUT = os.path.join(ROOT, "site", "data", "softball")
    SPORT = "softball/fall"
    SEASONS = {f"{y}-{y - 1999}": dict(ssid="", start=dt.date(y, 8, 1), end=dt.date(y, 10, 31)) for y in range(2021, 2027)}
    # class ids change every season
    CLASSES = {
        "2026-27": {
            "3A": "91f52e68-71d5-4cec-afa8-30fd7b356933",
            "4A": "c4f7bfd4-fa63-4e52-a422-76946e67677d",
            "5A": "82d1f244-1fd9-44f6-a572-de8989a58bcc",
        },
        "2025-26": {
            "3A": "a8bc1240-ac66-4d36-9a0c-caac42e14aa3",
            "4A": "b8308550-452b-4e92-9b38-0a2bfa2fd7c5",
            "5A": "3e89e8d8-5dd5-4717-8f65-875381a2dc21",
        },
        "2024-25": {
            "3A": "0194d3f7-683f-4387-a2bf-1894381547f7",
            "4A": "6e72fe79-07d2-42f4-a6ff-0f757531bf07",
            "5A": "4f8eb86f-026b-4eef-9727-b869ecffdd8a",
        },
        "2023-24": {
            "3A": "5adf9049-a143-4d05-aa3e-bad3287ac1a4",
            "4A": "eb7a87b0-5f93-48d8-a206-bc94ed22fabf",
            "5A": "32f1c9a1-40e1-40c8-b5e0-095140fb7e59",
        },
        "2022-23": {
            "3A": "3e799f05-3db9-4117-88b4-f1896050c368",
            "4A": "3091ff2b-f46d-40dc-8258-96e0a7d47b6b",
            "5A": "926d2813-30e7-4777-97f5-062970c671c2",
        },
        "2021-22": {
            "3A": "9a014250-3f1c-4925-8e02-67d77d569548",
            "4A": "047d2990-7071-4d18-a005-37fb0833b82b",
            "5A": "e87bf753-596b-4b4b-a75a-8f5ee43714a6",
        },
    }[SEASON]
elif BASEBALL:
    DATA = os.path.join(ROOT, "data", "baseball")
    OUT = os.path.join(ROOT, "site", "data", "baseball")
    SPORT = "baseball"
    SEASONS = {
        "2026-27": dict(ssid="0e872276-ae3c-4868-8b66-cb53e9727cfb", start=dt.date(2027, 3, 1), end=dt.date(2027, 6, 5)),
        "2025-26": dict(ssid="1278779e-84df-4e60-8d03-db0024535aa6", start=dt.date(2026, 3, 1), end=dt.date(2026, 5, 31)),
        "2024-25": dict(ssid="", start=dt.date(2025, 3, 1), end=dt.date(2025, 6, 7)),
        "2023-24": dict(ssid="", start=dt.date(2024, 3, 1), end=dt.date(2024, 6, 8)),
        "2022-23": dict(ssid="", start=dt.date(2023, 3, 1), end=dt.date(2023, 6, 10)),
        "2021-22": dict(ssid="", start=dt.date(2022, 3, 1), end=dt.date(2022, 6, 11)),
    }
    # class ids change every season
    CLASSES = {
        "2026-27": {
            "1A": "463bb320-9ad2-4d4d-a730-8b994f447932",
            "2A": "d6816607-d73c-4626-b0c6-3fecd32fd14b",
            "3A": "02021c92-f29f-4caf-a251-3d7a529462f6",
            "4A": "49753043-f019-46f7-8002-e12e27d35c0c",
            "5A": "6edb7101-2b22-4617-b7de-c45926564548",
        },
        "2025-26": {
            "1A": "44700ca7-4825-465e-90d1-dd63dd676165",
            "2A": "c58b665b-2b3c-402e-9f64-cdbbbaeaf52e",
            "3A": "d8b9b460-f266-4933-88c8-f4c721d051af",
            "4A": "bc52ff32-8b3d-40c8-ad59-4117d7db57db",
            "5A": "0fef1d75-f709-496a-987c-51afae314dd4",
        },
        "2024-25": {
            "1A": "9789b6d8-1c31-4335-a3fa-3bde2a1c8ed2",
            "2A": "e6a51ddf-3ebd-4c35-9af5-b9822635ad35",
            "3A": "1b6936fa-c040-49a1-9968-1e5862ff8868",
            "4A": "dcbee617-e3a7-4e34-a090-5b1d847b0bce",
            "5A": "600b74d4-ac8d-48ad-a801-85d1a0beacf1",
        },
        "2023-24": {
            "1A": "cf0d8aff-bb97-4796-abb6-a2caadce02d5",
            "2A": "b303b7b0-f17e-408e-a481-f73730b4c191",
            "3A": "349a755c-5890-45f8-b2e9-14f2cd8aebc4",
            "4A": "89cb901b-dd22-46ad-b409-0f2bf316b7a1",
            "5A": "2f80f9aa-ce38-40b3-89f5-5b6dc686d392",
        },
        "2022-23": {
            "1A": "38db4c83-256a-4174-a99f-4d945f239710",
            "2A": "7d3fdcff-de84-4fa0-a71c-4c9233f21745",
            "3A": "35b9de5c-a403-4c8c-96b3-3b2ab0780818",
            "4A": "ab361c36-dd46-4f48-9451-fef138e128ec",
            "5A": "8f8fe7c5-3a7a-4e58-9c73-cc756ecde061",
        },
        "2021-22": {
            "1A": "99755908-acff-4469-b522-bd6246f40393",
            "2A": "aa0abe51-f885-4957-8714-14df21720008",
            "3A": "9e416977-04ca-436c-a727-e97c04440263",
            "4A": "0a09e4cd-56b6-47f5-abf2-a6c30b93aa2d",
            "5A": "c8eb8d86-6ee3-4897-9805-f6e7657890ed",
        },
    }[SEASON]
else:
    DATA = os.path.join(ROOT, "data", "girls")
    OUT = os.path.join(ROOT, "site", "data", "girls")
    SPORT = "basketball/girls"
    SEASONS = {
        "2026-27": dict(ssid="e3e91f97-0b3e-4627-9b25-52d957e3aad5", start=dt.date(2026, 11, 20), end=dt.date(2027, 3, 15)),
        "2025-26": dict(ssid="", start=dt.date(2025, 11, 20), end=dt.date(2026, 3, 21)),
        "2024-25": dict(ssid="", start=dt.date(2024, 11, 20), end=dt.date(2025, 3, 22)),
        "2023-24": dict(ssid="", start=dt.date(2023, 11, 20), end=dt.date(2024, 3, 20)),
        "2022-23": dict(ssid="", start=dt.date(2022, 11, 20), end=dt.date(2023, 3, 20)),
        "2021-22": dict(ssid="", start=dt.date(2021, 11, 20), end=dt.date(2022, 3, 20)),
    }
    CLASSES = {
        "1A": "5fd14ebf-ede0-434c-a94b-0733e9b1724d",
        "2A": "912fafa2-f83e-419d-9e41-e53ff6caf1e1",
        "3A": "ebe081f2-fd4c-4027-86d9-1a04fd9a4e7f",
        "4A": "275102e6-ff17-4d38-b08b-f86ffae019b3",
        "5A": "18c4379b-60e4-4e18-8be5-2cf27fa5543f",
        "6A": "6748582f-7246-4e18-8626-e7294dd85046",
    }
    if SEASON == "2025-26":
        CLASSES = {
            "1A": "6b130aab-96fe-4601-a0ff-f1f0be414893",
            "2A": "9d9aa225-161d-4231-8a50-0ff88b895ee9",
            "3A": "cc5b0d4b-9aaa-4898-91c3-9b565cb7d1e8",
            "4A": "45bf2a17-2a6f-4aec-b58c-437802b955d5",
            "5A": "17e086cc-ba14-427d-9371-18623a2d6afb",
            "6A": "2d1f49eb-d241-407f-9999-0e4a9f0f3916",
        }
    elif SEASON == "2024-25":
        CLASSES = {
            "1A": "2470e29c-6e44-47f1-a392-b98aa00c0b19",
            "2A": "5804a5e6-bb5d-4b8e-9503-f989aeadface",
            "3A": "8920444f-2d13-4ebb-aa61-5a3ced4a38b8",
            "4A": "438a19a5-466d-40f6-bd3d-2e6cf0ca7328",
            "5A": "a145f8e5-6859-4fdb-9ecb-c6ecf3e6eff5",
            "6A": "34ad5deb-c435-4400-9ac1-83de02bea1d9",
        }
    elif SEASON == "2023-24":
        CLASSES = {
            "1A": "135f8357-fa33-43dc-b910-d2398ac7416f",
            "2A": "89c8e7c2-16ee-4b15-b766-24770f375ff9",
            "3A": "5f2ae366-2055-460e-9593-46a4364967f1",
            "4A": "a006956d-024f-407f-9633-3607da0fc158",
            "5A": "187ac865-aa59-40ac-8192-0b50973b4f09",
            "6A": "791f99bd-5f67-42c2-be43-9c42da326ac3",
        }
    elif SEASON == "2021-22":
        CLASSES = {
            "1A": "b85b97a7-db81-4a59-bafe-7d4722295af3",
            "2A": "a0f0ec5d-db5a-4acf-bd7d-d38314f8882d",
            "3A": "6ec4710a-979f-450c-9aeb-e643039f77b2",
            "4A": "a82e14d0-679b-408f-a1b2-5a821c610310",
            "5A": "fca46b9d-4126-45f7-9bd7-7e53bf9eec39",
        }
    elif SEASON == "2022-23":
        CLASSES = {
            "1A": "064356ca-98ec-4b4c-8198-d668af805070",
            "2A": "95e0ad43-077d-4e76-bd38-db11f356daca",
            "3A": "4a0da296-b281-4540-a2d4-81b49f84d4df",
            "4A": "9da5e150-3e8d-4010-bb55-6e0578f00b96",
            "5A": "2b3daa8a-d33a-49ed-a4fd-9684985d65c2",
            "6A": "f11ca2e9-7e67-4f23-801e-03fc02f0beac",
        }

if PAST:
    DATA, OUT = os.path.join(DATA, SEASON), os.path.join(OUT, SEASON)
os.makedirs(DATA, exist_ok=True)
os.makedirs(OUT, exist_ok=True)


def mp(state, path):
    """MaxPreps URL for this sport, e.g. mp("co", "26-27/rankings/1/")."""
    return f"https://www.maxpreps.com/{state}/{SPORT}/{path}"
