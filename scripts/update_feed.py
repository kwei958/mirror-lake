"""Build feed.json: Yahoo Finance headlines (RSS: title, link, time only) and US stocks that set a 52-week high in the latest session."""
import json, os, re, sys, time, http.cookiejar, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
NY = ZoneInfo("America/New_York")
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
MIN_CAP = 2_000_000_000   # small, thinly traded names are left out
GROUPS = ["^GSPC", "^DJI,^IXIC", "^TNX", "NVDA,AVGO,AMD,MU,TSM", "AAPL,MSFT,GOOGL,AMZN,META,TSLA"]

def req(url, body=None):
    r = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    if body is not None:
        r.data = json.dumps(body).encode(); r.add_header("Content-Type", "application/json")
    for i in range(3):
        try:
            with op.open(r, timeout=25) as f: return f.read()
        except Exception as e:
            err = e; time.sleep(2 * (i + 1))
    raise err

def news():
    seen, lists = set(), []
    for g in GROUPS:
        out = []
        try: root = ET.fromstring(req("https://feeds.finance.yahoo.com/rss/2.0/headline?region=US&lang=en-US&s=" + urllib.parse.quote(g)))
        except Exception as e: print("rss", g, e, file=sys.stderr); continue
        for it in root.iter("item"):
            t = re.sub(r"\s+", " ", it.findtext("title") or "").strip()
            u = (it.findtext("link") or "").strip().split("?")[0]
            try: ts = int(parsedate_to_datetime(it.findtext("pubDate")).timestamp())
            except Exception: continue
            host = urllib.parse.urlparse(u).hostname or ""
            if not t or not u.startswith("https://") or not (host == "yahoo.com" or host.endswith(".yahoo.com")): continue
            if t.lower() in seen: continue
            seen.add(t.lower()); out.append({"t": t[:180], "u": u, "ts": ts})
        lists.append(sorted(out, key=lambda x: -x["ts"])[:10])
    return sorted((x for l in lists for x in l), key=lambda x: -x["ts"])[:30]

def translate(items, old):
    """Korean titles through DeepL. Titles already translated are reused, so only new ones use the quota."""
    done = {n["u"]: n["k"] for n in old if n.get("k")}
    for n in items:
        if n["u"] in done: n["k"] = done[n["u"]]
    key, todo = os.environ.get("DEEPL_KEY", "").strip(), [n for n in items if not n.get("k")]
    if not key or not todo: return print("translate: no key" if not key else "translate: nothing new")
    r = urllib.request.Request(("https://api-free.deepl.com" if key.endswith(":fx") else "https://api.deepl.com") + "/v2/translate",
        data=json.dumps({"text": [n["t"] for n in todo], "source_lang": "EN", "target_lang": "KO", "context": "US stock market news headlines"}).encode(),
        headers={"Authorization": "DeepL-Auth-Key " + key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=30) as f: out = json.load(f)["translations"]
        for n, x in zip(todo, out):
            if x["text"].strip(): n["k"] = x["text"].strip()[:180]
        print("translated", len(out), "titles,", sum(len(n["t"]) for n in todo), "characters")
    except Exception as e: print("translate failed:", e, file=sys.stderr)   # English titles stay; the next run tries again

def highs():
    try: op.open(urllib.request.Request("https://fc.yahoo.com", headers={"User-Agent": UA}), timeout=20)
    except Exception: pass   # answers 404 but sets the cookie
    crumb = req("https://query1.finance.yahoo.com/v1/test/getcrumb").decode()
    rows, off, total = {}, 0, 1
    while off < total and off < 6000:
        body = {"size": 250, "offset": off, "sortField": "intradaymarketcap", "sortType": "DESC", "quoteType": "EQUITY",
                "query": {"operator": "AND", "operands": [
                    {"operator": "EQ", "operands": ["region", "us"]},
                    {"operator": "OR", "operands": [{"operator": "EQ", "operands": ["exchange", x]} for x in ("NMS", "NYQ", "NGM", "NCM", "ASE")]},
                    {"operator": "GT", "operands": ["intradaymarketcap", MIN_CAP]}]},
                "userId": "", "userIdType": "guid"}
        res = json.loads(req("https://query1.finance.yahoo.com/v1/finance/screener?lang=en-US&region=US&formatted=false&crumb=" + urllib.parse.quote(crumb), body))["finance"]["result"][0]
        total = res["total"]
        if not res["quotes"]: break
        for q in res["quotes"]: rows[q["symbol"]] = q
        off += 250; time.sleep(.4)
    day = lambda q: datetime.fromtimestamp(q["regularMarketTime"], NY).date().isoformat()
    qs = [q for q in rows.values() if q.get("regularMarketTime") and q.get("regularMarketPrice")]
    if len(qs) < 500: raise RuntimeError(f"only {len(qs)} quotes")
    asof = max(day(q) for q in qs)
    out = []
    for q in qs:
        h, dh = q.get("fiftyTwoWeekHigh"), q.get("regularMarketDayHigh")
        if day(q) != asof or not h or not dh or dh < h * .9999: continue   # today's high is the highest of the year
        first = q.get("firstTradeDateMilliseconds")
        out.append({"s": q["symbol"], "n": (q.get("shortName") or q.get("longName") or "")[:40], "p": round(q["regularMarketPrice"], 2),
                    "c": round(q.get("regularMarketChangePercent") or 0, 2), "h": round(h, 2), "m": round((q.get("marketCap") or 0) / 1e9, 1),
                    "y": round(q["fiftyTwoWeekChangePercent"], 1) if q.get("fiftyTwoWeekChangePercent") is not None and first and time.time() - first / 1000 > 365 * 86400 else None})
    out.sort(key=lambda x: -x["m"])
    return {"asOf": asof, "open": any(q.get("marketState") == "REGULAR" for q in qs[:20]), "scanned": len(qs), "total": len(out), "list": out[:100]}

def main():
    try: old = json.load(open("feed.json", encoding="utf-8"))
    except Exception: old = {}
    new = {"news": old.get("news", []), "newsAt": old.get("newsAt"), "highs": old.get("highs"), "highsAt": old.get("highsAt")}
    now = int(datetime.now(timezone.utc).timestamp()); bad = 0
    try:
        n = news()
        if len(n) < 5: raise RuntimeError("too few headlines")
        translate(n, old.get("news", []))
        new["news"], new["newsAt"] = n, now
    except Exception as e: bad += 1; print("news failed:", e, file=sys.stderr)
    try: new["highs"], new["highsAt"] = highs(), now
    except Exception as e: bad += 1; print("highs failed:", e, file=sys.stderr)
    if bad == 2: sys.exit(1)
    json.dump(new, open("feed.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("news", len(new["news"]), "highs", (new["highs"] or {}).get("total"), "of", (new["highs"] or {}).get("scanned"), (new["highs"] or {}).get("asOf"))

if __name__ == "__main__": main()
