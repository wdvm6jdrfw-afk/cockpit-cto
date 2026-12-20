#!/usr/bin/env python3
"""Collecte gratuite des cours, historiques, dividendes, fondamentaux et actualités (Yahoo Finance via yfinance)."""
import json, math, datetime as dt
import yfinance as yf

SYMBOLS = ["TE.PA","AI.PA","TTE.PA","DEFS.PA","DG.PA","CSSPX.MI","BN.PA","FDJU.PA","KO","SIE.DE",
           "DSY.PA","SJPE.AS","ISFA.AS","AINF.PA","CAP.PA","QTOP.PA","ACA.PA","NVDA",
           "PG","LAT.PA","INDW.PA"]
# Symboles de repli quand Yahoo ne renvoie rien pour le symbole principal (la clé publiée reste le symbole principal)
ALT = {"AINF.PA": ["AINF-EUR.PA", "AINF.MI"], "QTOP.PA": ["QTOP-EUR.PA", "QTOP.MI"]}
ETFS = {"DEFS.PA", "CSSPX.MI", "SJPE.AS", "ISFA.AS", "AINF.PA", "QTOP.PA", "INDW.PA"}
BENCH = {"CSSPX.MI": "^GSPC", "SJPE.AS": "^N225", "ISFA.AS": "^FTSE", "QTOP.PA": "^NDX",
         "AINF.PA": "NVDA", "DEFS.PA": "RHM.DE"}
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

def etf_info(t):
    out = {}
    try:
        info = t.info or {}
        for k in ("netExpenseRatio", "annualReportExpenseRatio", "totalAssets", "yield", "ytdReturn",
                  "category", "fundFamily", "longName", "navPrice"):
            v = info.get(k)
            if v is not None:
                out[k] = v if isinstance(v, str) else num(v)
    except Exception as e:
        print("info", e)
    try:
        fd = t.funds_data
        try:
            out["description"] = (fd.description or "")[:600]
        except Exception:
            pass
        try:
            th = fd.top_holdings
            out["holdings"] = [{"n": str(r.get("Name", i)), "w": num(r.get("Holding Percent"))}
                               for i, r in th.head(10).iterrows()]
        except Exception as e:
            print("holdings", e)
        try:
            sw = fd.sector_weightings
            out["sectors"] = {k: num(v) for k, v in (sw or {}).items() if num(v)}
        except Exception as e:
            print("sectors", e)
    except Exception as e:
        print("funds_data", e)
    return out

def collect(sym, base=None):
    base = base or sym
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
    if base in ETFS:
        d["etf"] = True
        d["fund"] = etf_info(t)
        if not d["news"] and base in BENCH:
            d["news"] = news_items(yf.Ticker(BENCH[base]))
            d["newsSource"] = BENCH[base]
    return d

out = {"updated": dt.datetime.now(dt.timezone.utc).isoformat(), "symbols": {}}
for s in SYMBOLS:
    for cand in [s] + ALT.get(s, []):
        try:
            out["symbols"][s] = collect(cand, s)
            if cand != s:
                out["symbols"][s]["alias"] = cand
            print("OK", s, "" if cand == s else "(via " + cand + ")")
            break
        except Exception as e:
            print("ECHEC", cand, e)
if not out["symbols"]:
    raise SystemExit("Aucune donnée collectée : data.json conservé")
with open("data.json", "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
