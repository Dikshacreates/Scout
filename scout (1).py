"""Scout: weekly shortlist of Indian consumer startups from public news feeds."""
import json, os, re, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import date

QUERIES = ["India consumer startup raises seed", "India consumer app pre-seed funding",
           "India D2C brand raises seed", "India consumer AI startup launch"]
FEEDS = ["https://news.google.com/rss/search?hl=en-IN&gl=IN&ceid=IN:en&q="
         + urllib.parse.quote(q + " when:7d") for q in QUERIES] + ["https://inc42.com/feed/"]
# Your thesis, as points. Change these: they are your judgement, not the computer's.
SIGNALS = {r"\bpre-?seed\b": 3, r"\bseed\b": 3, r"\bconsumer\b": 2, r"\bAI\b": 2,
           r"\bapp\b": 1, r"\bD2C\b": 1, r"\bSeries [C-H]\b": -4, r"\bIPO\b": -5}
THESIS = "Early-stage Indian consumer startups with a frequent habit and a clear payer."

def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data, headers or {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()

def parse(xml):
    for i in ET.fromstring(xml).iter("item"):
        yield {"title": (i.findtext("title") or "").strip(), "link": (i.findtext("link") or "").strip()}

def score(title):
    title = title.rsplit(" - ", 1)[0]  # ignore the publisher's name
    return sum(p for pat, p in SIGNALS.items() if re.search(pat, title, 0 if "AI" in pat else re.I))

def brief(items):
    """Optional AI notes. Runs only if an API key is set."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key or not items:
        return ""
    prompt = (f"Thesis: {THESIS}\nFor each headline that names a startup give: name, what it does, "
              "one reason to meet, one risk, one question for the founder. Use only the headline; "
              "write 'unknown' rather than guess.\n" + "\n".join(i["title"] for i in items))
    body = json.dumps({"model": "claude-haiku-5-5", "max_tokens": 2000,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    try:
        out = json.loads(get("https://api.anthropic.com/v1/messages", body,
              {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}))
        return "".join(b.get("text", "") for b in out["content"])
    except Exception as e:
        return f"AI notes failed: {e}"

# Headlines naming these places are skipped. Add to this when one slips through.
ABROAD = r"\b(Serbia\w*|Saudi|UAE|Dubai|Egypt\w*|US|UK|Europe\w*|Africa\w*|Nigeria\w*|Singapore|Israel\w*|China|Pakistan\w*)\b"

def company(title):
    """Best guess at the startup's name, so one deal shows up once."""
    head = title.rsplit(" - ", 1)[0]
    m = re.search(r"^(.*?)\s+(raises|raised|secures|bags|closes|gets|lands)\b", head, re.I)
    if not m:
        return re.sub(r"\W+", "", head.lower())
    words = m.group(1).split()
    generic = {"ai", "labs", "robotics", "technologies", "tech", "health"}
    n = 2 if words[-1].lower() in generic else 1
    return re.sub(r"\W+", "", "".join(words[-n:]).lower())

def shortlist(items, seen, limit=10):
    picked, names = [], set()
    for i in sorted(items, key=lambda x: -score(x["title"])):
        head = i["title"].rsplit(" - ", 1)[0]
        k = company(i["title"])
        if i["link"] in seen or k in seen or k in names or score(head) < 3:
            continue
        if re.search(ABROAD, head) and "India" not in head:
            continue
        names.add(k)
        picked.append(i)
    return picked[:limit]

def main():
    seen = set(json.load(open("seen.json"))) if os.path.exists("seen.json") else set()
    items, errors = [], []
    for url in FEEDS:
        try:
            items += parse(get(url))
        except Exception as e:
            errors.append(f"- {url}: {e}")
    if not items:
        raise SystemExit("No feeds loaded:\n" + "\n".join(errors))
    top = shortlist(items, seen)
    lines = [f"# Scout shortlist, {date.today()}", ""]
    lines += [f"- **{score(i['title'])}** [{i['title']}]({i['link']})" for i in top] or ["No new matches."]
    notes = brief(top)
    if notes:
        lines += ["", "## AI notes (check before trusting)", notes]
    if errors:
        lines += ["", "## Feeds that failed"] + errors
    open("report.md", "w").write("\n".join(lines))
    json.dump(sorted(seen | {i["link"] for i in top} | {company(i["title"]) for i in top}), open("seen.json", "w"))
    print("\n".join(lines))

if __name__ == "__main__":
    main()
