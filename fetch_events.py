#!/usr/bin/env python3
"""Échéances à venir (résultats, dividendes) : Yahoo Finance via yfinance + events_manual.json -> events.json.
Exécuté chaque jour par .github/workflows/update-events.yml. Les échéances passées sont supprimées à chaque exécution."""
import json, datetime as dt, os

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

def auto_events(today):
    import yfinance as yf
    out = []
    for sym, (name, isin, m, s, p) in UNIVERSE.items():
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
    try:
        auto = auto_events(today)
    except Exception as e:
        print("Yahoo indisponible, échéances manuelles seules :", e); auto = []
    events = merge(auto, manual, today)
    if not events:
        raise SystemExit("Aucune échéance : events.json conservé")
    out = {"updated": dt.datetime.now(dt.timezone.utc).isoformat(), "events": events}
    with open("events.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(len(events), "échéances")
