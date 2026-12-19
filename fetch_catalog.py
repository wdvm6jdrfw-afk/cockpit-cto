#!/usr/bin/env python3
"""Collecte unique via GitHub Actions : cours, historiques, fondamentaux, ratios, actualités (catalog_data.json)
et page de consensus Bourseur (consensus.html). Le cockpit ne lit plus que ces fichiers."""
import json, math, os, time, datetime as dt
import yfinance as yf

SYMBOLS = ["TE.PA","AI.PA","TTE.PA","DEFS.PA","DG.PA","CSSPX.MI","BN.PA","FDJU.PA","KO","SIE.DE","DSY.PA","SJPE.AS","ISFA.AS","AINF.PA","CAP.PA","QTOP.PA","ACA.PA","NVDA","AAPL","MSFT","AMZN","GOOGL","AVGO","META","TSLA","JPM","BRK-B","NFLX","COST","ASML.AS","SAP.DE","ALV.DE","SAN.MC","IBE.MC","SU.PA","BBVA.MC","AIR.PA","SAF.PA","BNP.PA","MC.PA","OR.PA","SAN.PA","CS.PA","HSBA.L","SHEL.L","AZN.L","RR.L","ULVR.L","BATS.L","BP.L","GSK.L","NG.L","RIO.L","TSM","005930.KS","000660.KS","ORCL","MU","AMD","PLTR","CSCO","IBM","INTC","AMAT","LRCX","CRM","KLAC","LLY","JNJ","ABBV","ROG.SW","NOVN.SW","MRK","NOVO-B.CO","UNH","ABT","TMO","ISRG","AMGN","GILD","PFE","VRTX","BSX","DHR","V","MA","BAC","0939.HK","1398.HK","MS","RY","GS","8306.T","WFC","C","TD","CBA.AX","UBSG.SW","2222.SR","XOM","CVX","0857.HK","0883.HK","COP","PBR","ENB","EQNR.OL","CNQ","0386.HK","WMB","SLB","EOG","ENI.MI","SU","KMI","GE","CAT","RTX","HON","ETN","LMT","BA","UNP","DE","GD","NOC","RHM.DE","BA.L","HWM","UPS","EURUSD=X"]

def num(v):
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    except Exception:
        return None

def symbols():
    out = list(SYMBOLS)
    try:
        for g in json.load(open("panel.json", encoding="utf-8")).get("groups", []):
            out += [i[1] for i in g.get("items", [])]
    except Exception as e:
        print("panel.json absent ou illisible :", e)
    return list(dict.fromkeys(out))

FUND = {
 "annualTotalRevenue": ("income_stmt", "Total Revenue"), "annualOperatingIncome": ("income_stmt", "Operating Income"),
 "annualDilutedEPS": ("income_stmt", "Diluted EPS"), "annualNetIncome": ("income_stmt", "Net Income"),
 "annualEBITDA": ("income_stmt", "EBITDA"), "annualTotalDebt": ("balance_sheet", "Total Debt"),
 "annualCashAndCashEquivalents": ("balance_sheet", "Cash And Cash Equivalents"),
 "annualStockholdersEquity": ("balance_sheet", "Stockholders Equity"), "annualFreeCashFlow": ("cashflow", "Free Cash Flow"),
}
RATIOS = ("trailingPE", "forwardPE", "pegRatio", "returnOnEquity", "dividendYield", "payoutRatio")

def series(df):
    df = df.dropna(subset=["Close"])
    return [[int(i.timestamp()), round(float(v), 4)] for i, v in df["Close"].items()]

def collect(sym):
    t = yf.Ticker(sym)
    d = {}
    day = t.history(period="1y", interval="1d", auto_adjust=False).dropna(subset=["Close"])
    if len(day) < 2:
        raise RuntimeError("pas de cours")
    last, prev = day.iloc[-1], day.iloc[-2]
    d["price"] = num(last["Close"]); d["prevClose"] = num(prev["Close"])
    d["time"] = int(day.index[-1].timestamp()); d["day"] = day.index[-1].strftime("%Y-%m-%d")
    try:
        d["currency"] = t.fast_info["currency"]
    except Exception:
        d["currency"] = "USD" if "." not in sym else "EUR"
    d["bars"] = [[int(i.timestamp()), num(r["High"]), num(r["Low"]), num(r["Close"])] for i, r in day.tail(8).iterrows()]
    d["daily"] = series(day)
    try:
        d["intra"] = series(t.history(period="7d", interval="30m", auto_adjust=False))
    except Exception as e:
        print(sym, "intraday", e); d["intra"] = []
    try:
        cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=366)
        d["divs"] = [[int(i.timestamp()), num(v)] for i, v in t.dividends.items() if i.to_pydatetime() > cutoff]
    except Exception:
        d["divs"] = []
    f = {}
    try:
        frames = {k: getattr(t, k) for k in ("income_stmt", "balance_sheet", "cashflow")}
        for key, (frame, row) in FUND.items():
            df = frames[frame]
            if df is not None and row in df.index:
                vals = [v for v in (num(x) for x in df.loc[row].tolist()[::-1]) if v is not None]
                if vals: f[key] = vals
    except Exception as e:
        print(sym, "fondamentaux", e)
    d["fundamentals"] = f
    try:
        info = t.info or {}
        d["ratios"] = {k: num(info.get(k)) for k in RATIOS if num(info.get(k)) is not None}
    except Exception as e:
        print(sym, "ratios", e); d["ratios"] = {}
    news = []
    try:
        for n in (t.news or [])[:10]:
            c = n.get("content", n)
            title = c.get("title")
            url = (c.get("canonicalUrl") or {}).get("url") or c.get("link") or (c.get("clickThroughUrl") or {}).get("url")
            if title and url:
                news.append({"title": title, "url": url, "publisher": (c.get("provider") or {}).get("displayName") or c.get("publisher", ""),
                             "date": str(c.get("pubDate") or c.get("providerPublishTime") or "")[:10]})
    except Exception as e:
        print(sym, "news", e)
    d["news"] = news
    return d

out = {"updated": dt.datetime.now(dt.timezone.utc).isoformat(), "symbols": {}}
for s in symbols():
    try:
        out["symbols"][s] = collect(s); print("OK", s)
    except Exception as e:
        print("ECHEC", s, e)
    time.sleep(0.3)
if out["symbols"]:
    with open("catalog_data.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
else:
    print("Aucune donnee collectee : catalog_data.json conserve")

try:
    import requests
    r = requests.get("https://bourseur.fr/objectif-cours", headers={"User-Agent": "Mozilla/5.0 (compatible; cockpit-bot)"}, timeout=30)
    if r.ok and len(r.text) > 500:
        open("consensus.html", "w", encoding="utf-8").write(r.text); print("consensus.html ecrit")
    else:
        print("Consensus ignore : HTTP", r.status_code)
except Exception as e:
    print("Consensus ignore :", e)
