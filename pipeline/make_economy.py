# make_economy.py  --  v18: Bangladesh's economy as national series, 1972 to 2025 (World Bank, WDI).
# Also: which series moved together from year to year. Levels that only grow (GDP, remittances, exports) are turned
# into yearly % change first, so that two things rising over fifty years do not count as moving together.
import json, pathlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parent.parent
META = {  # key: (code, short name, unit, how to show a value, change used for the correlation: "pct" or "diff")
    "gdp_pc": ("NY.GDP.PCAP.CD", "GDP per person", "US$", "usd", "pct"), "gdp_growth": ("NY.GDP.MKTP.KD.ZG", "GDP growth", "% a year", "pct1", "level"),
    "gdp": ("NY.GDP.MKTP.CD", "GDP", "US$ million", "musd", "pct"), "remit_usd": ("BX.TRF.PWKR.CD.DT", "Remittances received", "US$ million", "musd", "pct"),
    "remit_gdp": ("BX.TRF.PWKR.DT.GD.ZS", "Remittances", "% of GDP", "pct1", "diff"), "exports_gdp": ("NE.EXP.GNFS.ZS", "Exports of goods and services", "% of GDP", "pct1", "diff"),
    "merch_exports": ("TX.VAL.MRCH.CD.WT", "Goods exported", "US$ million", "musd", "pct"), "manuf_exports_share": ("TX.VAL.MANF.ZS.UN", "Manufactures in goods exports", "%", "pct1", "diff"),
    "textiles_manuf": ("NV.MNF.TXTL.ZS.UN", "Textiles and clothing in manufacturing", "% of value added", "pct1", "diff"), "agri_gdp": ("NV.AGR.TOTL.ZS", "Farming, forestry and fishing", "% of GDP", "pct1", "diff"),
    "industry_gdp": ("NV.IND.TOTL.ZS", "Industry", "% of GDP", "pct1", "diff"), "services_gdp": ("NV.SRV.TOTL.ZS", "Services", "% of GDP", "pct1", "diff"),
    "tour_arrivals": ("ST.INT.ARVL", "Tourist arrivals from abroad", "people", "int", "pct"), "tour_receipts": ("ST.INT.RCPT.CD", "Receipts from tourism", "US$ million", "musd", "pct"),
    "fdi_gdp": ("BX.KLT.DINV.WD.GD.ZS", "Foreign direct investment", "% of GDP", "pct2", "diff"), "inflation": ("FP.CPI.TOTL.ZG", "Inflation", "% a year", "pct1", "level"),
    "pop": ("SP.POP.TOTL", "People", "million", "m1", "pct"), "female_lfp": ("SL.TLF.CACT.FE.ZS", "Women in the labour force", "% of women 15+", "pct1", "diff"),
    "poverty_nat": ("SI.POV.NAHC", "Below the national poverty line", "% of people", "pct1", "diff")}
S = {}
for line in open(ROOT / "raw" / "economy_wdi" / "wdi_bgd.txt", encoding="utf-8"):
    k, y0, vals = line.strip().split("|"); S[k] = {int(y0) + i: float(v) for i, v in enumerate(vals.split(",")) if v != ""}
series = {k: {"code": META[k][0], "name": META[k][1], "unit": META[k][2], "fmt": META[k][3], "v": [[y, v] for y, v in sorted(S[k].items())]} for k in META}

# what moved together: Spearman correlation of the yearly change, 1991 to 2025, for series with at least 25 years in that window
USE = ["gdp_growth", "remit_usd", "merch_exports", "inflation", "fdi_gdp", "industry_gdp", "agri_gdp", "female_lfp"]
ch = {}
for k in USE:
    s = pd.Series(S[k]).sort_index(); how = META[k][4]
    ch[k] = (s.pct_change() * 100 if how == "pct" else s.diff() if how == "diff" else s).loc[1991:2025]
C = pd.DataFrame(ch).dropna(how="all"); R = C.corr(method="spearman", min_periods=25).round(2)
corr = {"keys": USE, "labels": ["GDP growth", "Remittances, change", "Goods exports, change", "Inflation", "Foreign investment, change", "Industry share, change", "Farming share, change", "Women in work, change"],
        "r": [[None if pd.isna(R.loc[a, b]) else float(R.loc[a, b]) for b in USE] for a in USE], "years": [1991, 2025]}
pairs = sorted([(abs(R.loc[a, b]), a, b, R.loc[a, b]) for i, a in enumerate(USE) for b in USE[i + 1:] if not pd.isna(R.loc[a, b])], reverse=True)[:5]
for _, a, b, r in pairs: print(f"{a:14s} ~ {b:14s} {r:+.2f}")
json.dump({"series": series, "corr": corr, "updated": "11 November 2026",
           "src": "World Bank, World Development Indicators (updated 11 November 2026). Remittances are personal remittances received; goods exports are merchandise exports. The Bank has no tourism arrivals for Bangladesh after 2019 and no receipts after 2020."},
          open(ROOT / "data" / "economy.json", "w", encoding="utf-8"), separators=(",", ":"))
print("economy.json", (ROOT / "data" / "economy.json").stat().st_size // 1024, "KB;", len(series), "series")
