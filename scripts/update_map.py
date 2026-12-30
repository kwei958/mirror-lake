"""Build map.json once per US session, after the close: a map of the S&P 500 (sector, market value, day's change) and the day's highlights with daily candles.
Runs inside feed.yml: every hour (does nothing when the session is already there) and again whenever the index closes in data.json are pushed."""
import json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime
import update_feed as F

SECTORS = {"Information Technology": "기술", "Communication Services": "통신·미디어", "Consumer Discretionary": "경기소비재", "Consumer Staples": "필수소비재", "Financials": "금융", "Health Care": "헬스케어",
           "Industrials": "산업재", "Energy": "에너지", "Utilities": "유틸리티", "Materials": "소재", "Real Estate": "부동산"}
TWO = {"GOOG", "GOOGL", "FOX", "FOXA", "NWS", "NWSA"}   # two share classes, each quoted with the value of the whole company

def sectors(old):
    if time.time() - old.get("secAt", 0) < 7 * 86400 and len(old.get("sec", {})) > 490: return old["sec"], old["secAt"]
    try:
        r = urllib.request.Request("https://en.wikipedia.org/w/index.php?action=raw&title=" + urllib.parse.quote("List of S&P 500 companies"), headers={"User-Agent": "mirror-lake-bot (https://github.com/kwei958/mirror-lake)"})
        with urllib.request.urlopen(r, timeout=25) as f: t = f.read().decode()
        t = t[t.index('id="constituents"'):]; t = t[:t.index("\n|}")]; sec = {}
        for row in t.split("\n|-")[1:]:
            m = F.MEMBER.search(row); s = next((s for s in SECTORS if re.search(r"\|\s*" + s + r"\s*(\||\n|$)", row)), None)
            if m and s: sec[m.group(1).replace(".", "-")] = SECTORS[s]
        if len(sec) < 490: raise ValueError(f"{len(sec)} sectors")
        return sec, int(time.time())
    except Exception as e:
        print("sectors:", e, file=sys.stderr)
        if len(old.get("sec", {})) > 400: return old["sec"], old["secAt"]
        raise

def candles(sym, asof, n=64):
    """The last n daily candles and the 50-day average line."""
    j = json.loads(F.req(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=6mo&interval=1d"))["chart"]["result"][0]
    q = j["indicators"]["quote"][0]; rows = []
    for t, o, h, l, c in zip(j["timestamp"], q["open"], q["high"], q["low"], q["close"]):
        if None in (o, h, l, c): continue
        rows.append((datetime.fromtimestamp(t, F.NY).date().isoformat(), o, h, l, c))
    rows = [r for r in rows if r[0] <= asof]
    if not rows or rows[-1][0] != asof or len(rows) < 60: raise ValueError(f"{sym}: last candle {rows[-1][0] if rows else None}, {len(rows)} rows")
    cl = [r[4] for r in rows]; ma = [sum(cl[i-49:i+1])/50 if i >= 49 else None for i in range(len(cl))]; k = max(0, len(rows)-n)
    g = lambda v: None if v is None else float(f"{v:.6g}")
    return {"d": [rows[k][0], rows[-1][0]], "k": [[g(x) for x in r[1:]] for r in rows[k:]], "a": [g(x) for x in ma[k:]]}

def main():
    root = json.load(open("constituents.json")); force = "--force" in sys.argv
    try: old = json.load(open("map.json", encoding="utf-8"))
    except Exception: old = {}
    try: F.op.open(urllib.request.Request("https://fc.yahoo.com", headers={"User-Agent": F.UA}), timeout=20)
    except Exception: pass
    crumb = F.req("https://query1.finance.yahoo.com/v1/test/getcrumb").decode()
    quote = lambda s: json.loads(F.req("https://query1.finance.yahoo.com/v7/finance/quote?crumb=" + urllib.parse.quote(crumb) + "&symbols=" + urllib.parse.quote(",".join(s))))["quoteResponse"]["result"]
    day = lambda q: datetime.fromtimestamp(q["regularMarketTime"], F.NY)
    g = quote(["^GSPC"])[0]; asof = day(g).date().isoformat()
    if g.get("marketState") == "REGULAR" or (day(g).hour, day(g).minute) < (13, 0): print("market open, map waits for the close"); return
    if old.get("asOf") == asof and not force: print("map already has", asof); return
    sec, at = sectors(root); sp, nq = set(root["sp"]), set(root["nq"]); syms, qs = sorted(sp | nq), {}
    for i in range(0, len(syms), 150):
        for q in quote(syms[i:i+150]): qs[q["symbol"]] = q
        time.sleep(.4)
    ok = {s: q for s, q in qs.items() if q.get("regularMarketTime") and day(q).date().isoformat() == asof and q.get("regularMarketChangePercent") is not None and q.get("marketCap")}
    if len(ok) < len(syms) * .95: raise RuntimeError(f"only {len(ok)} of {len(syms)} quotes for {asof}")
    names = sorted(set(sec.values())); name = lambda q: (q.get("shortName") or q.get("longName") or q["symbol"])[:32].strip()
    m = [[s, name(q), names.index(sec[s]), round(q["marketCap"] / 1e9 / (2 if s in TWO else 1), 1), round(q["regularMarketChangePercent"], 2)] for s, q in ok.items() if s in sp and s in sec]
    m.sort(key=lambda x: -x[3])
    if len(m) < 470: raise RuntimeError(f"only {len(m)} stocks on the map")
    ranked = sorted((s for s in ok if s not in ("GOOG", "FOX", "NWS")), key=lambda s: -ok[s]["regularMarketChangePercent"])
    vol = lambda s: ok[s].get("regularMarketVolume", 0) / max(1, ok[s].get("averageDailyVolume3Month") or 1)
    picks = [("up", s) for s in ranked[:4]] + [("dn", s) for s in ranked[::-1][:4]]; used = {s for _, s in picks}
    picks += [("vol", s) for s in sorted((s for s in ranked if s not in used and (ok[s].get("averageDailyVolume3Month") or 0) > 3e5), key=lambda s: -vol(s))[:4]]
    H = []
    for t, s in [("ix", "^GSPC"), ("ix", "^NDX")] + picks:
        q = quote([s])[0] if t == "ix" else ok[s]
        try: H.append({"t": t, "s": s, "n": name(q), "p": round(q["regularMarketPrice"], 2), "c": round(q["regularMarketChangePercent"], 2), "v": round(vol(s), 1) if t != "ix" else None, **candles(s, asof)})
        except Exception as e: print("candles:", e, file=sys.stderr)
        time.sleep(.25)
    if sum(h["t"] == "ix" for h in H) < 2 or len(H) < 8: raise RuntimeError(f"only {len(H)} highlight charts")
    json.dump({"asOf": asof, "at": int(time.time()), "sectors": names, "m": m, "h": H}, open("map.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    root["sec"], root["secAt"] = sec, at; json.dump(root, open("constituents.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print("map", asof, len(m), "stocks,", len(H), "charts")

if __name__ == "__main__": main()
