#!/usr/bin/env python3
"""Routine hebdomadaire : met à jour le panel de valeurs du cockpit (panel.json).
Classe des univers candidats par capitalisation boursière (Yahoo Finance via yfinance, convertie en USD)
et conserve les 10 premières valeurs des indices et les 20 premières de chaque secteur."""
import json, math, datetime as dt
import yfinance as yf

SP500 = [("Apple","AAPL"),("Nvidia","NVDA"),("Microsoft","MSFT"),("Amazon","AMZN"),("Alphabet (classe A)","GOOGL"),("Broadcom","AVGO"),("Meta Platforms","META"),("Tesla","TSLA"),("JPMorgan Chase","JPM"),("Berkshire Hathaway (B)","BRK-B"),("Eli Lilly","LLY"),("Visa","V"),("Walmart","WMT"),("ExxonMobil","XOM"),("Mastercard","MA"),("Oracle","ORCL"),("Netflix","NFLX"),("Costco","COST"),("Johnson & Johnson","JNJ"),("Palantir","PLTR"),("AbbVie","ABBV"),("Bank of America","BAC"),("Home Depot","HD"),("Procter & Gamble","PG"),("AMD","AMD"),("GE Aerospace","GE")]
NASDAQ = [("Nvidia","NVDA"),("Apple","AAPL"),("Microsoft","MSFT"),("Amazon","AMZN"),("Alphabet (classe A)","GOOGL"),("Broadcom","AVGO"),("Meta Platforms","META"),("Tesla","TSLA"),("Netflix","NFLX"),("Costco","COST"),("Palantir","PLTR"),("AMD","AMD"),("Cisco Systems","CSCO"),("T-Mobile US","TMUS"),("Micron Technology","MU"),("Applied Materials","AMAT"),("Lam Research","LRCX"),("Intuitive Surgical","ISRG"),("Intel","INTC"),("PepsiCo","PEP"),("Qualcomm","QCOM"),("Amgen","AMGN"),("Adobe","ADBE"),("Booking Holdings","BKNG"),("Texas Instruments","TXN")]
EUROSTOXX = [("ASML Holding","ASML.AS"),("SAP","SAP.DE"),("Siemens","SIE.DE"),("TotalEnergies","TTE.PA"),("Allianz","ALV.DE"),("Banco Santander","SAN.MC"),("Iberdrola","IBE.MC"),("Schneider Electric","SU.PA"),("BBVA","BBVA.MC"),("Air Liquide","AI.PA"),("LVMH","MC.PA"),("L’Oréal","OR.PA"),("Sanofi","SAN.PA"),("Airbus","AIR.PA"),("Deutsche Telekom","DTE.DE"),("BNP Paribas","BNP.PA"),("Safran","SAF.PA"),("AXA","CS.PA"),("Enel","ENEL.MI"),("UniCredit","UCG.MI"),("Intesa Sanpaolo","ISP.MI"),("Inditex","ITX.MC"),("Hermès","RMS.PA"),("EssilorLuxottica","EL.PA"),("Munich Re","MUV2.DE"),("Infineon","IFX.DE")]
CAC40 = [("Schneider Electric","SU.PA"),("TotalEnergies","TTE.PA"),("Airbus","AIR.PA"),("Air Liquide","AI.PA"),("Safran","SAF.PA"),("BNP Paribas","BNP.PA"),("LVMH","MC.PA"),("L’Oréal","OR.PA"),("Sanofi","SAN.PA"),("AXA","CS.PA"),("Hermès","RMS.PA"),("EssilorLuxottica","EL.PA"),("Vinci","DG.PA"),("Société Générale","GLE.PA"),("Engie","ENGI.PA"),("Danone","BN.PA"),("Legrand","LR.PA"),("Saint-Gobain","SGO.PA"),("STMicroelectronics","STMPA.PA"),("Orange","ORA.PA"),("Michelin","ML.PA"),("Publicis","PUB.PA"),("Thales","HO.PA"),("Veolia","VIE.PA"),("Crédit Agricole","ACA.PA"),("Capgemini","CAP.PA"),("Dassault Systèmes","DSY.PA")]
FTSE = [("HSBC","HSBA.L"),("Shell","SHEL.L"),("AstraZeneca","AZN.L"),("Rolls-Royce","RR.L"),("Unilever","ULVR.L"),("British American Tobacco","BATS.L"),("BP","BP.L"),("GSK","GSK.L"),("National Grid","NG.L"),("Rio Tinto","RIO.L"),("BAE Systems","BA.L"),("Lloyds Banking Group","LLOY.L"),("Barclays","BARC.L"),("RELX","REL.L"),("London Stock Exchange Group","LSEG.L"),("NatWest Group","NWG.L"),("Glencore","GLEN.L"),("Compass Group","CPG.L"),("Diageo","DGE.L"),("Anglo American","AAL.L"),("Reckitt","RKT.L"),("Standard Chartered","STAN.L"),("Tesco","TSCO.L"),("Haleon","HLN.L"),("SSE","SSE.L"),("Experian","EXPN.L"),("Vodafone","VOD.L")]
TECH = [("Apple","AAPL","États-Unis"),("Nvidia","NVDA","États-Unis"),("Microsoft","MSFT","États-Unis"),("Broadcom","AVGO","États-Unis"),("TSMC","TSM","Taïwan"),("Samsung Electronics","005930.KS","Corée du Sud"),("SK Hynix","000660.KS","Corée du Sud"),("Oracle","ORCL","États-Unis"),("Micron Technology","MU","États-Unis"),("Advanced Micro Devices","AMD","États-Unis"),("ASML Holding","ASML.AS","Pays-Bas"),("Palantir Technologies","PLTR","États-Unis"),("SAP","SAP.DE","Allemagne"),("Cisco Systems","CSCO","États-Unis"),("IBM","IBM","États-Unis"),("Intel","INTC","États-Unis"),("Applied Materials","AMAT","États-Unis"),("Lam Research","LRCX","États-Unis"),("Salesforce","CRM","États-Unis"),("KLA","KLAC","États-Unis"),("Qualcomm","QCOM","États-Unis"),("Texas Instruments","TXN","États-Unis"),("ServiceNow","NOW","États-Unis"),("Adobe","ADBE","États-Unis"),("Accenture","ACN","Irlande"),("Intuit","INTU","États-Unis")]
HEALTH = [("Eli Lilly","LLY","États-Unis"),("Johnson & Johnson","JNJ","États-Unis"),("AbbVie","ABBV","États-Unis"),("Roche","ROG.SW","Suisse"),("Novartis","NOVN.SW","Suisse"),("AstraZeneca","AZN.L","Royaume-Uni"),("Merck","MRK","États-Unis"),("Novo Nordisk","NOVO-B.CO","Danemark"),("UnitedHealth Group","UNH","États-Unis"),("Abbott Laboratories","ABT","États-Unis"),("Thermo Fisher Scientific","TMO","États-Unis"),("Intuitive Surgical","ISRG","États-Unis"),("Amgen","AMGN","États-Unis"),("Gilead Sciences","GILD","États-Unis"),("Pfizer","PFE","États-Unis"),("Sanofi","SAN.PA","France"),("Vertex Pharmaceuticals","VRTX","États-Unis"),("Boston Scientific","BSX","États-Unis"),("Danaher","DHR","États-Unis"),("GSK","GSK.L","Royaume-Uni"),("Medtronic","MDT","Irlande"),("Stryker","SYK","États-Unis"),("Regeneron","REGN","États-Unis"),("Bristol-Myers Squibb","BMY","États-Unis")]
FIN = [("JPMorgan Chase","JPM","États-Unis"),("Berkshire Hathaway (B)","BRK-B","États-Unis"),("Visa","V","États-Unis"),("Mastercard","MA","États-Unis"),("Bank of America","BAC","États-Unis"),("China Construction Bank","0939.HK","Chine"),("ICBC","1398.HK","Chine"),("HSBC","HSBA.L","Royaume-Uni"),("Morgan Stanley","MS","États-Unis"),("Royal Bank of Canada","RY","Canada"),("Goldman Sachs","GS","États-Unis"),("Mitsubishi UFJ Financial","8306.T","Japon"),("Wells Fargo","WFC","États-Unis"),("Citigroup","C","États-Unis"),("Banco Santander","SAN.MC","Espagne"),("Toronto-Dominion Bank","TD","Canada"),("Commonwealth Bank of Australia","CBA.AX","Australie"),("UBS Group","UBSG.SW","Suisse"),("BBVA","BBVA.MC","Espagne"),("BNP Paribas","BNP.PA","France"),("Agricultural Bank of China","1288.HK","Chine"),("Bank of China","3988.HK","Chine"),("American Express","AXP","États-Unis"),("Charles Schwab","SCHW","États-Unis")]
ENERGY = [("Saudi Aramco","2222.SR","Arabie saoudite"),("ExxonMobil","XOM","États-Unis"),("Chevron","CVX","États-Unis"),("PetroChina","0857.HK","Chine"),("Shell","SHEL.L","Royaume-Uni"),("TotalEnergies","TTE.PA","France"),("CNOOC","0883.HK","Chine"),("ConocoPhillips","COP","États-Unis"),("Petrobras","PBR","Brésil"),("BP","BP.L","Royaume-Uni"),("Enbridge","ENB","Canada"),("Equinor","EQNR.OL","Norvège"),("Canadian Natural Resources","CNQ","Canada"),("Sinopec","0386.HK","Chine"),("Williams Companies","WMB","États-Unis"),("SLB (Schlumberger)","SLB","États-Unis"),("EOG Resources","EOG","États-Unis"),("Eni","ENI.MI","Italie"),("Suncor Energy","SU","Canada"),("Kinder Morgan","KMI","États-Unis"),("Occidental Petroleum","OXY","États-Unis"),("Marathon Petroleum","MPC","États-Unis"),("Phillips 66","PSX","États-Unis")]
INDUS = [("GE Aerospace","GE","États-Unis"),("Caterpillar","CAT","États-Unis"),("RTX","RTX","États-Unis"),("Safran","SAF.PA","France"),("Airbus","AIR.PA","France"),("Siemens","SIE.DE","Allemagne"),("Schneider Electric","SU.PA","France"),("Honeywell","HON","États-Unis"),("Eaton","ETN","Irlande"),("Lockheed Martin","LMT","États-Unis"),("Boeing","BA","États-Unis"),("Rolls-Royce","RR.L","Royaume-Uni"),("Union Pacific","UNP","États-Unis"),("Deere & Company","DE","États-Unis"),("General Dynamics","GD","États-Unis"),("Northrop Grumman","NOC","États-Unis"),("Rheinmetall","RHM.DE","Allemagne"),("BAE Systems","BA.L","Royaume-Uni"),("Howmet Aerospace","HWM","États-Unis"),("United Parcel Service","UPS","États-Unis"),("Parker-Hannifin","PH","États-Unis"),("Trane Technologies","TT","Irlande"),("Hitachi","6501.T","Japon")]

GROUPS = [
 ("us","États-Unis · S&P 500","États-Unis",SP500),
 ("nasdaq","États-Unis · Nasdaq 100","États-Unis",NASDAQ),
 ("eu","Zone euro · Euro STOXX 50","Zone euro",EUROSTOXX),
 ("fr","France · CAC 40","France",CAC40),
 ("uk","Royaume-Uni · FTSE 100","Royaume-Uni",FTSE),
]
SECTORS = [("tech","Secteur · Technologie (monde)","Technologie",TECH),("health","Secteur · Santé (monde)","Santé",HEALTH),("fin","Secteur · Finance (monde)","Finance",FIN),("energy","Secteur · Énergie (monde)","Énergie",ENERGY),("indus","Secteur · Industrie et défense (monde)","Industrie",INDUS)]

DIRECT = {"EUR","GBP","AUD","NZD"}
_fx = {}
def fx_to_usd(ccy):
    if ccy in ("USD", None): return 1.0
    if ccy == "GBp": return fx_to_usd("GBP") / 100.0
    if ccy in _fx: return _fx[ccy]
    try:
        if ccy in DIRECT:
            r = float(yf.Ticker(f"{ccy}USD=X").fast_info["last_price"])
        else:
            r = 1.0 / float(yf.Ticker(f"USD{ccy}=X").fast_info["last_price"])
    except Exception as e:
        print("FX", ccy, e); r = None
    _fx[ccy] = r
    return r

def cap_usd(sym):
    try:
        fi = yf.Ticker(sym).fast_info
        cap = float(fi["market_cap"]); ccy = fi["currency"]
        r = fx_to_usd(ccy)
        if not cap or math.isnan(cap) or r is None: return None
        return cap * r
    except Exception as e:
        print("ECHEC", sym, e); return None

SECT_FR = {"Technology":"Technologie","Healthcare":"Santé","Financial Services":"Finance","Energy":"Énergie","Industrials":"Industrie","Consumer Cyclical":"Consommation discrétionnaire","Consumer Defensive":"Consommation de base","Communication Services":"Communication","Utilities":"Services aux collectivités","Basic Materials":"Matériaux","Real Estate":"Immobilier"}
def sector_fr(sym):
    try:
        s = yf.Ticker(sym).info.get("sector")
        return SECT_FR.get(s, s or "")
    except Exception as e:
        print("secteur", sym, e); return ""

def fmt_cap(v):
    return (f"{v/1e12:.2f} T$" if v >= 1e12 else f"{v/1e9:.0f} Md$").replace(".", ",")

caps = {}
def get_cap(sym):
    if sym not in caps: caps[sym] = cap_usd(sym)
    return caps[sym]

NOTE_IDX = "Dix premières capitalisations de l’univers suivi, classées chaque semaine par capitalisation boursière totale (Yahoo Finance, convertie en dollars). Ce classement peut différer de la pondération officielle de l’indice, calculée sur le flottant."
NOTE_SEC = "Vingt plus grandes capitalisations mondiales du secteur, tous pays confondus, classées chaque semaine (Yahoo Finance, converties en dollars). Classification sectorielle simplifiée."
out = {"updated": dt.datetime.now(dt.timezone.utc).isoformat(), "groups": []}
for gid, label, region, pool in GROUPS:
    rows = [(n, s, get_cap(s)) for n, s in pool]
    rows = sorted([r for r in rows if r[2]], key=lambda r: -r[2])[:10]
    if len(rows) < 10: print("Groupe incomplet, ignoré :", gid); continue
    out["groups"].append({"id": gid, "label": label, "region": region, "colLabel": "Capitalisation", "note": NOTE_IDX,
                          "items": [[n, s, sector_fr(s), fmt_cap(c)] for n, s, c in rows]})
for gid, label, sector, pool in SECTORS:
    rows = [(n, s, c, get_cap(s)) for n, s, c in pool]
    rows = sorted([r for r in rows if r[3]], key=lambda r: -r[3])[:20]
    if len(rows) < 20: print("Groupe incomplet, ignoré :", gid); continue
    out["groups"].append({"id": gid, "label": label, "region": "International", "col": "pays", "note": NOTE_SEC,
                          "items": [[n, s, sector, c] for n, s, c, _ in rows]})
if not out["groups"]:
    raise SystemExit("Aucun groupe calculé : panel.json conservé")
with open("panel.json", "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
print("panel.json écrit :", len(out["groups"]), "groupes")
