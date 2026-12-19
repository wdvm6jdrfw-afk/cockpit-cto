#!/usr/bin/env python3
"""Collecte gratuite des cours, historiques, dividendes, fondamentaux et actualités (Yahoo Finance via yfinance)."""
import json, math, datetime as dt
import yfinance as yf

SYMBOLS = ["TE.PA","AI.PA","TTE.PA","DEFS.PA","DG.PA","CSSPX.MI","BN.PA","FDJU.PA","KO","SIE.DE",
           "DSY.PA","SJPE.AS","ISFA.AS","AINF.PA","CAP.PA","QTOP.PA","ACA.PA","NVDA"]
FUND = {
 "annualTotalRevenue": ("income_stmt", "Total Revenue"),
 "annualOperatingIncome": ("income_stmt", "Operating Income"),
 "annualDilutedEPS": ("income_stmt", "Diluted EPS"),
 "annualNetIncome": ("income_stmt", "Net Income"),
 "annualEBITDA": ("income_stmt", "EBITDA"),
 "annualTotalDebt": ("balance_sheet", "Total Debt"),
 "annualCashAndCashEquivalents": ("balance_sheet", "Cash And Cash Equivalents"),
 "annualStockholdersEquity": ("balance_sheet", "Stockholders Equity"),
 "annualFreeCashFlow": ("cashflow", "Free Cash Flow"),
}

def num(v):
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    except Exception:
        return None

def news_items(t):
    out = []
    try:
        for n in (t.news or [])[:10]:
            c = n.get("content", n)
            title = c.get("title")
            url = (c.get("canonicalUrl") or {}).get("url") or c.get("link") or (c.get("clickThroughUrl") or {}).get("url")
            if not title or not url:
                continue
            out.append({"title": title, "url": url,
                        "publisher": (c.get("provider") or {}).get("displayName") or c.get("publisher", ""),
                        "date": str(c.get("pubDate") or c.get("providerPublishTime") or "")[:10]})
    except Exception as e:
        print("news", e)
    return out

def collect(sym):
    t = yf.Ticker(sym)
    d = {}
    daily = t.history(period="10d", interval="1d", auto_adjust=False).dropna(subset=["Close"])
    if len(daily) < 2:
        raise RuntimeError("pas de cours")
    last, prev = daily.iloc[-1], daily.iloc[-2]
    d["price"] = num(last["Close"]); d["prevClose"] = num(prev["Close"])
    d["day"] = daily.index[-1].strftime("%Y-%m-%d")
    d["bar"] = {"h": num(prev["High"]), "l": num(prev["Low"]), "c": num(prev["Close"]), "date": daily.index[-2].strftime("%Y-%m-%d")}
    try:
        d["currency"] = t.fast_info["currency"]
    except Exception:
        d["currency"] = "USD" if "." not in sym else "EUR"
    wk = t.history(period="1y", interval="1wk", auto_adjust=False).dropna(subset=["Close"])
    d["history"] = [{"d": i.strftime("%Y-%m-%d"), "v": round(float(v), 4)} for i, v in wk["Close"].items()]
    d["hi"] = num(wk["High"].max()); d["lo"] = num(wk["Low"].min())
    try:
        divs = t.dividends
        cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=366)
        d["dividends"] = [{"d": i.strftime("%Y-%m-%d"), "a": num(v)} for i, v in divs.items() if i.to_pydatetime() > cutoff]
    except Exception as e:
        print(sym, "dividendes", e); d["dividends"] = []
    f = {}
    try:
        frames = {k: getattr(t, k) for k in ("income_stmt", "balance_sheet", "cashflow")}
        for key, (frame, row) in FUND.items():
            df = frames[frame]
            if df is not None and row in df.index:
                vals = [num(v) for v in df.loc[row].tolist()[::-1]]
                vals = [v for v in vals if v is not None]
                if vals:
                    f[key] = vals
    except Exception as e:
        print(sym, "fondamentaux", e)
    d["fundamentals"] = f
    d["news"] = news_items(t)
    return d

out = {"updated": dt.datetime.now(dt.timezone.utc).isoformat(), "symbols": {}}
for s in SYMBOLS:
    try:
        out["symbols"][s] = collect(s); print("OK", s)
    except Exception as e:
        print("ECHEC", s, e)
if not out["symbols"]:
    raise SystemExit("Aucune donnée collectée : data.json conservé")
with open("data.json", "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
