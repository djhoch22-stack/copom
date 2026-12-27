#!/usr/bin/env python3
"""Weekly X post: top 25 (boys + girls) and top 10 by class, as images plus post text.

Usage: python3 scripts/xpost.py OUTPUT_FOLDER
Reads the saved ratings in site/data (never edits them). Writes 6 PNGs and posts.json: a thread of
3 posts, each with its text and images. Stops with an error if the ratings are more than 2 days old.
Needs Pillow and a Mac (Avenir Next font).
"""
import datetime as dt, json, os, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "copom-teal.vercel.app"
NAVY, GOLD, RED, WHITE = "#002868", "#ffd100", "#bf0a30", "#ffffff"
ROW, INK, SOFT = "#eef3fa", "#16202c", "#4b5868"
CLASSES = ["6A", "5A", "4A", "3A", "2A", "1A"]
W, H, M = 1080, 1350, 48
AVENIR = "/System/Library/Fonts/Avenir Next.ttc"
FACES = {}
for i in range(12):
    try:
        FACES[ImageFont.truetype(AVENIR, 20, index=i).getname()[1]] = i
    except OSError:
        break


def font(size, face="Medium"):
    return ImageFont.truetype(AVENIR, size, index=FACES[face])


def fit(d, text, width, size, face):
    while size > 14 and d.textlength(text, font=font(size, face)) > width:
        size -= 1
    return font(size, face)


def rec(t):
    return f"{t['w']}-{t['l']}"


def base(title, sub, note):
    im = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 150), fill=NAVY)
    d.rectangle((0, 150, W, 158), fill=GOLD)
    d.text((M, 62), title, font=font(54, "Bold"), fill=WHITE, anchor="lm")
    d.text((M, 116), sub, font=font(27), fill="#c9d6ea", anchor="lm")
    d.text((W - M, 75), "COPom", font=font(50, "Bold"), fill=GOLD, anchor="rm")
    d.rectangle((0, H - 58, W, H), fill=NAVY)
    d.text((M, H - 29), SITE, font=font(25, "Demi Bold"), fill=WHITE, anchor="lm")
    d.text((W - M, H - 29), note, font=font(21), fill="#c9d6ea", anchor="rm")
    return im, d


def top25(teams, who, sub):
    im, d = base(f"{who} Top 25", sub, "Rating = projected margin vs. an average Colorado team")
    y0, rh = 206, 43
    for x, s, a in ((M + 44, "Rank", "rm"), (780, "Class", "mm"), (890, "Record", "mm"), (W - M - 12, "Rating", "rm")):
        d.text((x + (14 if s == "Rank" else 0), 184), s, font=font(20, "Demi Bold"), fill=SOFT, anchor=a)
    for i, t in enumerate(teams):
        y = y0 + i * rh
        if i % 2 == 0:
            d.rectangle((M - 12, y, W - M + 12, y + rh), fill=ROW)
        c = y + rh / 2
        d.text((M + 44, c), str(t["rank"]), font=font(28, "Bold"), fill=RED if i == 0 else NAVY, anchor="rm")
        d.text((M + 74, c), t["name"], font=fit(d, t["name"], 580, 29, "Demi Bold"), fill=INK, anchor="lm")
        d.text((780, c), t["cls"], font=font(25), fill=SOFT, anchor="mm")
        d.text((890, c), rec(t), font=font(26), fill=INK, anchor="mm")
        d.text((W - M - 12, c), f"{t['em']:+.1f}", font=font(26, "Demi Bold"), fill=NAVY, anchor="rm")
    return im


def by_class(teams, who, classes, sub):
    im, d = base(f"{who} Top 10 by Class", sub, "Ranked by COPom rating")
    bh = 368
    for b, cls in enumerate(classes):
        y = 176 + b * bh
        d.rectangle((M - 12, y, M + 984, y + 50), fill=NAVY)
        d.text((M + 14, y + 25), "Class " + cls, font=font(31, "Bold"), fill=GOLD, anchor="lm")
        L = [t for t in teams if t["cls"] == cls][:10]
        for i, t in enumerate(L):
            x, c = M - 12 + (i // 5) * 504, y + 50 + (i % 5) * 60 + 30
            if i % 5 % 2 == 0:
                d.rectangle((x, c - 30, x + 492, c + 30), fill=ROW)
            d.text((x + 48, c), str(t["crank"]), font=font(29, "Bold"), fill=RED if i == 0 else NAVY, anchor="rm")
            d.text((x + 66, c), t["name"], font=fit(d, t["name"], 328, 29, "Demi Bold"), fill=INK, anchor="lm")
            d.text((x + 480, c), rec(t), font=font(26), fill=INK, anchor="rm")
    return im


def length(s):
    """X's count: links are 23, emoji 2."""
    s = s.replace(SITE, "x" * 23)
    return sum(2 if ord(c) > 0x1100 else 1 for c in s)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    today = dt.date.today()
    data = {}
    for who, path in (("Boys", "data.json"), ("Girls", "girls/data.json")):
        d = json.load(open(os.path.join(ROOT, "site", "data", path)))
        age = (today - dt.date.fromisoformat(d["meta"]["asof"])).days
        if age > 2:
            sys.exit(f"STOPPED: {who} ratings are {age} days old ({d['meta']['asof']})")
        T = sorted((t for t in d["teams"] if t.get("rank")), key=lambda t: t["rank"])
        for c in CLASSES:
            if sum(t["cls"] == c for t in T) < 10:
                sys.exit(f"STOPPED: fewer than 10 {who} teams in {c}")
        data[who] = T
    day = today.strftime("%B ") + str(today.day)
    sub = f"Colorado high school basketball, {day}, {today.year}"
    files = {}
    for who, T in data.items():
        w = who.lower()
        for name, im in ((f"{w}_top25", top25(T[:25], who, sub)), (f"{w}_6A-4A", by_class(T, who, CLASSES[:3], sub)),
                         (f"{w}_3A-1A", by_class(T, who, CLASSES[3:], sub))):
            files[name] = os.path.join(out, name + ".png")
            im.save(files[name])

    def lead(T, n=5):
        return "\n".join(f"{t['rank']}. {t['name']} ({rec(t)})" for t in T[:n])

    def ones(T):
        return "\n".join(f"{c}: {n['name']} ({rec(n)})" for c in CLASSES for n in [next(t for t in T if t["cls"] == c)])

    for n in (5, 4, 3):
        first = f"🏀 COPom Top 25, {day}\n\nBoys\n{lead(data['Boys'], n)}\n\nGirls\n{lead(data['Girls'], n)}\n\nFull ratings: {SITE}"
        if length(first) <= 280:
            break
    posts = [{"text": first, "images": [files["boys_top25"], files["girls_top25"]]}]
    for who in ("Boys", "Girls"):
        posts.append({"text": f"{who} top 10 by class. This week's No. 1 teams:\n\n{ones(data[who])}",
                      "images": [files[f"{who.lower()}_6A-4A"], files[f"{who.lower()}_3A-1A"]]})
    for p in posts:
        p["length"] = length(p["text"])
        if p["length"] > 280:
            sys.exit("STOPPED: a post is over 280 characters")
    json.dump(posts, open(os.path.join(out, "posts.json"), "w"), indent=1, ensure_ascii=False)
    for i, p in enumerate(posts, 1):
        print(f"--- post {i} ({p['length']} characters)\n{p['text']}\n" + "\n".join(p["images"]))
    print("READY")


if __name__ == "__main__":
    main()
