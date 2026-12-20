#!/usr/bin/env python3
"""Échéances à venir (résultats, dividendes) : Yahoo Finance via yfinance + events_manual.json + panel.json -> events.json.
Exécuté chaque jour par .github/workflows/update-events.yml. Les échéances passées sont supprimées à chaque exécution.
Périmètres : CTO, watchlist (UNIVERSE), valeurs du Catalogue de fiches valeurs (panel.json), macro (events_manual.json)."""
import json, datetime as dt, os, time

UNIVERSE = {
 "TE.PA": ("Technip Energies", "NL0014559478", "Europe", "Industrie", "CTO"),
 "AI.PA": ("Air Liquide", "FR0000120073", "Europe", "Industrie", "CTO"),
 "TTE.PA": ("TotalEnergies", "FR0000120271", "Europe", "Énergie", "CTO"),
 "DG.PA": ("Vinci", "FR0000125486", "Europe", "Infrastructures", "CTO"),
 "BN.PA": ("Danone", "FR0000120644", "Europe", "Consommation de base", "CTO"),
 "FDJU.PA": ("FDJ United", "FR0013451333", "Europe", "Consommation discrétionnaire", "CTO"),
 "KO": ("Coca-Cola", "US1912161007", "États-Unis", "Consommation de base", "CTO"),
 "SIE.DE": ("Siemens", "DE0007236101", "Europe", "Industrie", "CTO"),
 "DSY.PA": ("Dassault Systèmes", "FR0014003TT8", "Europe", "Technologie", "CTO"),
 "CAP.PA": ("Capgemini", "FR0000125338", "Europe", "Technologie", "CTO"),
 "ACA.PA": ("Crédit Agricole", "FR0000045072", "Europe", "Finance", "CTO"),
 "NVDA": ("NVIDIA", "US67066G1040", "États-Unis", "Technologie", "CTO"),
 "ALV.DE": ("Allianz", "DE0008404005", "Europe", "Assurance", "CTO"),
 "GEV": ("GE Vernova", "", "États-Unis", "Industrie", "Watchlist"),
 "SU.PA": ("Schneider Electric", "", "Europe", "Industrie", "Watchlist"),
}

EU_COUNTRIES = {"France", "Allemagne", "Pays-Bas", "Espagne", "Italie", "Suisse", "Danemark", "Norvège",
                "Irlande", "Royaume-Uni", "Zone euro"}
SUFFIX_MARKET = {"PA": "Europe", "DE": "Europe", "AS": "Europe", "MC": "Europe", "MI": "Europe", "L": "Europe",
                 "SW": "Europe", "CO": "Europe", "OL": "Europe", "HK": "Chine", "T": "Japon",
                 "KS": "Corée du Sud", "AX": "Australie", "SR": "Arabie saoudite"}

def market_of(ticker, country, region):
    c = country or region or ""
    if c in EU_COUNTRIES:
        return "Europe"
    if c and c != "International":
        return c
    suf = ticker.rsplit(".", 1)[1] if "." in ticker else ""
    return SUFFIX_MARKET.get(suf, "États-Unis")

def catalogue_universe(panel):
    uni = {}
    for g in panel.get("groups", []):
        for it in g.get("items", []):
            if len(it) < 3:
                continue
            name, tk, sec = it[0], it[1], it[2]
            u = uni.setdefault(tk, {"name": name, "sector": sec, "country": "", "region": g.get("region", "")})
            if g.get("col") == "pays" and len(it) > 3:
                u["country"] = it[3]
    out = {}
    for tk, u in uni.items():
        if tk in UNIVERSE:
            continue
        out[tk] = (u["name"], "", market_of(tk, u["country"], u["region"]), u["sector"], "Catalogue")
    return out

def to_date(x):
    if isinstance(x, dt.datetime):
        return x.date()
    if isinstance(x, dt.date):
        return x
    try:
        return dt.date.fromisoformat(str(x)[:10])
    except Exception:
        return None

def fmt(d):
    return d.strftime("%d/%m/%Y")

def auto_events(today, universe):
    import yfinance as yf
    out = []
    for sym, (name, isin, m, s, p) in universe.items():
        try:
            cal = yf.Ticker(sym).calendar or {}
        except Exception as e:
            print("ECHEC", sym, e); continue
        base = {"v": name, "i": isin, "sym": sym, "m": m, "s": s, "p": p}
        dates = sorted({to_date(x) for x in (cal.get("Earnings Date") or []) if to_date(x)})
        dates = [d for d in dates if d >= today]
        if dates:
            out.append({**base, "d": dates[0].isoformat(), "t": "Résultats", "c": 0,
                        "w": "vers le " + fmt(dates[0]), "l": "Publication de résultats (date estimée, Yahoo Finance)"})
        for key, label in (("Ex-Dividend Date", "Détachement du dividende"), ("Dividend Date", "Paiement du dividende")):
            d = to_date(cal.get(key))
            if d and d >= today:
                out.append({**base, "d": d.isoformat(), "t": "Dividende", "c": 1, "l": label + " (Yahoo Finance)"})
        time.sleep(0.15)
    return out

def merge(auto, manual, today):
    iso = today.isoformat()
    manual = [e for e in manual if e["d"] >= iso]
    auto = [e for e in auto if e["d"] >= iso]
    verified = {(e["sym"], e["t"]) for e in manual if e.get("c")}
    auto_keys = {(e["sym"], e["t"]) for e in auto}
    keep_auto = [e for e in auto if (e["sym"], e["t"]) not in verified]
    keep_manual = [e for e in manual if e.get("c") or (e["sym"], e["t"]) not in auto_keys]
    res = keep_manual + keep_auto
    res.sort(key=lambda e: (e["d"], e["v"], e["t"]))
    return res

if __name__ == "__main__":
    today = dt.date.today()
    manual = []
    if os.path.exists("events_manual.json"):
        manual = json.load(open("events_manual.json", encoding="utf-8")).get("events", [])
    universe = dict(UNIVERSE)
    if os.path.exists("panel.json"):
        try:
            universe.update(catalogue_universe(json.load(open("panel.json", encoding="utf-8"))))
        except Exception as e:
            print("panel.json illisible, catalogue ignoré :", e)
    try:
        auto = auto_events(today, universe)
    except Exception as e:
        print("Yahoo indisponible, échéances manuelles seules :", e); auto = []
    events = merge(auto, manual, today)
    if not events:
        raise SystemExit("Aucune échéance : events.json conservé")
    out = {"updated": dt.datetime.now(dt.timezone.utc).isoformat(), "events": events}
    with open("events.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(len(events), "échéances,", len(universe), "valeurs suivies")
