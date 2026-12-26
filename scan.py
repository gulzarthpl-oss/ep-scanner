import json, os, time, urllib.request, urllib.parse
from datetime import datetime, timedelta, timezone

GAP, VOLX, MAX_RUN, LOOKBACK = 4, 3, 30, 30
MIN_PRICE, MIN_TURNOVER_CR, MAX_RANGE = 50, 5, 10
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

def avg(x):
    return sum(x) / len(x)

def analyse(sym, b):
    n = len(b) - 1
    if n < 70:
        return None
    for e in range(n, max(64, n - LOOKBACK), -1):
        av = avg([x["volume"] for x in b[e-50:e]])
        p, c = b[e-1]["close"], b[e]
        gap = (c["open"] / p - 1) * 100
        volx = c["volume"] / av
        run = (p / b[e-64]["close"] - 1) * 100
        if (gap >= GAP and volx >= VOLX and run <= MAX_RUN
                and c["close"] >= (c["high"] + c["low"]) / 2
                and c["close"] >= MIN_PRICE and av * p / 1e7 >= MIN_TURNOVER_CR):
            break
    else:
        return None
    last, days, gap_low = b[n], n - e, b[e]["low"]
    status, entry, sl = "WAIT", None, gap_low
    if any(x["close"] < gap_low for x in b[e+1:]):
        status = "FAILED"
    elif days == 0:
        status = "NEW"
    elif days >= 3:
        base = max(x["high"] for x in b[e:n])
        recent = b[max(e + 1, n - 5):n]
        hi = max(x["high"] for x in recent)
        lo = min(x["low"] for x in recent)
        tight = (hi / lo - 1) * 100 <= MAX_RANGE
        near = any(abs(last["close"] / avg([x["close"] for x in b[-m:]]) - 1) <= 0.04
                   for m in (10, 20))
        av = avg([x["volume"] for x in b[n-50:n]])
        if tight and last["close"] > hi and last["volume"] > av:
            status = "BREAKOUT" if last["close"] > base else "RANGE BREAKOUT"
            entry, sl = last["close"], min(lo, last["low"])
        elif tight and near and last["close"] >= lo:
            status, entry, sl = "READY", hi, lo
    r = lambda v: None if v is None else round(v, 2)
    return dict(symbol=sym, status=status, epDate=b[e]["date"], days=days,
                gap=r(gap), volx=r(volx), run=r(run), price=r(last["close"]),
                entry=r(entry), sl=r(sl), gapLow=r(gap_low))

rows, failed = [], []
symbols = [s.strip().upper() for s in open("symbols.txt") if s.strip()]
for s in symbols:
    try:
        row = analyse(s, fetch(s))
        if row:
            rows.append(row)
    except Exception as ex:
        print(s, ex)
        failed.append(s)
    time.sleep(0.3)
if len(failed) == len(symbols):
    raise SystemExit("किसी भी स्टॉक का डेटा नहीं मिला")
os.makedirs("site", exist_ok=True)
json.dump(dict(updated=datetime.now(IST).strftime("%d-%m-%Y %H:%M"),
               total=len(symbols), failed=failed, rows=rows),
          open("site/data.json", "w"))
print(len(rows), "setups")
