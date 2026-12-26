import json, os, time, urllib.request, urllib.parse
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))

def fetch(sym):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           + urllib.parse.quote(sym + ".NS") + "?range=1y&interval=1d")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    d = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0]
    q = d["indicators"]["quote"][0]
    bars = []
    for i, t in enumerate(d["timestamp"]):
        b = {k: q[k][i] for k in ("open", "high", "low", "close", "volume")}
        if all(b.values()):
            b["date"] = datetime.fromtimestamp(t, IST).strftime("%Y-%m-%d")
            bars.append(b)
    return bars

rows, failed = [], []
symbols = [s.strip().upper() for s in open("symbols.txt") if s.strip()]
for s in symbols:
    try:
        bars = fetch(s)[-160:]
        if bars:
            rows.append([s, [[b["date"]] + [round(b[k], 2) for k in ("open", "high", "low", "close")]
                             + [b["volume"]] for b in bars]])
        else:
            failed.append(s)
    except Exception as ex:
        print(s, ex)
        failed.append(s)
    time.sleep(0.3)
if len(failed) == len(symbols):
    raise SystemExit("किसी भी स्टॉक का डेटा नहीं मिला")
os.makedirs("site", exist_ok=True)
json.dump(dict(updated=datetime.now(IST).strftime("%d-%m-%Y %H:%M"),
               total=len(symbols), failed=failed, stocks=rows),
          open("site/data.json", "w"), separators=(",", ":"))
print(len(rows), "stocks")
