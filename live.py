"""Collects real data for the Scout app and saves it to data.json."""
import json, os, re, time, unicodedata, urllib.parse
from datetime import datetime, timedelta, timezone
import scout

ROUNDUP = r"\b(every|ranked|funding funnel|weekly|round-?up)\b"
BAD_NEWS = r"\b(shut(s|ting)?[ -]?down|lay(s|ing)? ?offs?|bankrupt\w*)\b"
CITIES_ABROAD = r"\b(Karachi|Lahore|Dhaka|London|Riyadh|Cairo|Lagos)\b"

def gnews(query, country="IN"):
    return (f"https://news.google.com/rss/search?hl=en-{country}&gl={country}&ceid={country}:en&q="
            + urllib.parse.quote(query))

def key(title):
    plain = unicodedata.normalize("NFD", title)
    return scout.company("".join(c for c in plain if not unicodedata.combining(c)))

def name(title):
    head = title.rsplit(" - ", 1)[0]
    m = re.search(r"^(.*?)\s+(raises|raised|secures|bags|closes|gets|lands|in talks)\b", head, re.I)
    if not m:
        return head[:60]
    words = m.group(1).split()
    n = 2 if words[-1].lower() in {"ai", "labs", "robotics", "technologies", "tech", "drip", "miles"} else 1
    return " ".join(words[-n:])

def sector(head):
    if re.search(r"fintech|payment|wealth|lending|insur|finance|credit|invest", head, re.I):
        return "Fintech"
    if re.search(r"consumer|D2C|brand|fashion|food|beauty|health|pet|mobility|app\b|kiosk|wellness", head, re.I):
        return "Consumer"
    return "Other"

STAGES = [("Pre-Seed", r"pre[- ]?seed"), ("Pre-Series A", r"pre[- ]?series[- ]?a"), ("Seed extension", r"seed extension"),
          ("Seed", r"\bseed\b"), ("Series A", r"series[- ]a\b"), ("Series B", r"series[- ]b\b")]
GROUPS = [("Pets & family", r"\b(pet|baby|babies|kids?|children'?s?|parent\w*)\b"),
          ("Food & drink", r"\b(food|snacks?|tea|coffee|bakery|beverage|drinks?|grocery|protein|kitchen)\b"),
          ("Fashion & beauty", r"\b(fashion|apparel|jewellery|menswear|womenswear|beauty|skincare|cosmetics|makeup|footwear)\b"),
          ("Apps, travel & fitness", r"\b(app|apps|travel|flight|fitness|studios?|mobility)\b")]

def first_match(table, head, default):
    return next((label for label, pattern in table if re.search(pattern, head, re.I)), default)

def label_entry(s):
    s.setdefault("stage", first_match(STAGES, s["headline"], "Not disclosed"))
    s.setdefault("category", first_match(GROUPS, s["headline"], s["sector"]) if s["sector"] != "Fintech" else "Fintech")

def fetch(url, sources, label):
    for attempt in range(3):
        try:
            items = list(scout.parse(scout.get(url)))
            sources[label] = len(items)
            return items
        except Exception as e:
            print(label, "failed:", e)
            time.sleep(5 * (attempt + 1))
    sources[label] = None
    return []

def add_startups(found, items, today):
    for i in items:
        head = i["title"].rsplit(" - ", 1)[0]
        points = scout.score(i["title"])
        if points < 3 or re.search(BAD_NEWS, head, re.I) or re.search(ROUNDUP, head, re.I) or re.search(CITIES_ABROAD, head):
            continue
        if re.search(scout.ABROAD, head) and "India" not in head:
            continue
        k = key(i["title"])
        s = found.setdefault(k, {"id": k, "name": name(i["title"]), "headline": head, "link": i["link"],
                                 "points": points, "sector": sector(head), "first": today, "links": []})
        if i["link"] not in s["links"]:
            s["links"] = (s["links"] + [i["link"]])[-20:]

def main():
    now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    old = json.load(open("data.json")) if os.path.exists("data.json") else {}
    found = {s["id"]: s for s in old.get("startups", []) if not re.search(BAD_NEWS, s["headline"], re.I)}
    sources, items = {}, []
    for n, url in enumerate(scout.FEEDS, 1):
        items += fetch(url, sources, "Inc42" if "inc42" in url else f"Google News search {n}")
    before = len(found)
    add_startups(found, items, now.strftime("%Y-%m-%d"))
    for s in found.values():
        label_entry(s)
    news = {
        "india": fetch(gnews("India startup when:1d"), sources, "India news")[:25],
        "world": fetch(gnews("startup funding when:1d", "US"), sources, "World news")[:25],
    }
    if not items and not news["india"]:
        raise SystemExit("No feeds loaded")
    stamp = now.strftime("%d %b, %I:%M %p")
    runs = [[stamp, len(items), len(found) - before]] + old.get("runs", [])
    startups = sorted(found.values(), key=lambda s: (s["first"], s["points"]), reverse=True)[:100]
    for key_ in news:
        news[key_] = news[key_] or old.get("news", {}).get(key_, [])
    json.dump({"updated": stamp, "startups": startups, "news": news, "sources": sources,
               "runs": runs[:7]}, open("data.json", "w"))
    print(len(startups), "startups,", len(news["india"]), "India and", len(news["world"]), "world stories")

if __name__ == "__main__":
    main()
