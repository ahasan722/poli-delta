# make_heritage.py  --  v17: what the place names remember, and the products with a geographical indication.
#
# Names. The 5,160 unions of geoBoundaries ADM4 (BBS / OCHA). Municipalities and numbered wards are administrative
# labels, so they are left out. For each ending: the unions that carry it, and the share of them that touch open
# water (a river mapped as an area in OpenStreetMap, 2017, or the sea south of 22.9 N), with a Wilson 95% interval
# and a permutation test against the share for all unions. Measured in Bangladesh Transverse Mercator (EPSG:3106).
# Products. The 60 registered by late 2025 with their application dates, typed in below with the source.
import json, os, pathlib, urllib.request, warnings
import numpy as np, geopandas as gpd
from shapely.geometry import box
warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parent.parent; RAW = ROOT / "raw"; U = RAW / "unions_geoboundaries_adm4"; CRS = 3106
SRC = {"unions.geojson": "https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/main/releaseData/gbOpen/BGD/ADM4/geoBoundaries-BGD-ADM4_simplified.geojson",
       "ne_50m_admin_0_countries.geojson": "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson"}
for f, url in SRC.items():
    if not (U / f).exists(): urllib.request.urlretrieve(url, U / f)

u = gpd.read_file(U / "unions.geojson").to_crs(CRS)
u["name"] = u.shapeName.str.replace(r"\s*\(.*\)", "", regex=True).str.strip(); u["n"] = u.name.str.lower()
names = u[~u.n.str.contains(r"paurashava|^ward no|cantonment")].copy().reset_index(drop=True)
riv = gpd.read_file(RAW / "water_osm_geomaps_2017" / "osm2017_river_polygons_bengal.geojson").to_crs(CRS); riv["geometry"] = riv.geometry.buffer(0)
ne = gpd.read_file(U / "ne_50m_admin_0_countries.geojson").cx[80:100, 15:30].to_crs(CRS)
land = ne.geometry.buffer(0).union_all().buffer(1000)                      # Natural Earth's coast is coarse: grow the land by 1 km
sea = gpd.GeoSeries([box(88.0, 20.0, 93.0, 22.9)], crs=4326).to_crs(CRS).iloc[0].difference(land)
water = riv.geometry.union_all().union(sea)
names["km"] = names.geometry.distance(water) / 1000; names["touch"] = names.km == 0
base = float(names.touch.mean()); ll = names.geometry.representative_point().to_crs(4326)

# ending, Bangla, what it means, kind, pattern
ENDINGS = [
    ("char", "চর", "river island, silt bar", "water", r"(^char |char$| char )"),
    ("khali", "খালী", "tidal creek", "water", r"khali$"),
    ("chhari", "ছড়ি", "hill stream", "water", r"chhari$|chhara$"),
    ("ganj", "গঞ্জ", "market town", "market", r"ganj$|gonj$"),
    ("hat", "হাট", "weekly market", "market", r"(?<!g)hat$"),
    ("bazar", "বাজার", "bazaar", "market", r"bazar$"),
    ("pur", "পুর", "town, settlement", "home", r"pur$"),
    ("nagar", "নগর", "town", "home", r"nagar$"),
    ("gram", "গ্রাম", "village", "home", r"gram$"),
    ("gaon", "গাঁও", "village", "home", r"gaon$"),
    ("para", "পাড়া", "neighbourhood", "home", r"para$"),
    ("bari", "বাড়ী", "homestead", "home", r"bari$"),
    ("danga", "ডাঙ্গা", "high, dry ground", "land", r"danga$"),
    ("abad", "আবাদ", "cleared, settled land", "land", r"abad$"),
]
rng = np.random.default_rng(2026); T = names.touch.values


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


ends = []
for key, bn, gloss, kind, pat in ENDINGS:
    m = names.n.str.contains(pat).values; n = int(m.sum()); k = int(T[m].sum()); lo, hi = wilson(k, n)
    sim = np.array([T[rng.choice(len(T), n, replace=False)].mean() for _ in range(10000)])
    p = float((np.abs(sim - base) >= abs(k / n - base) - 1e-12).mean()); idx = np.flatnonzero(m)
    ends.append({"key": key, "bn": bn, "gloss": gloss, "kind": kind, "n": n, "share": round(k / n, 4), "lo": round(lo, 4), "hi": round(hi, 4), "p": round(p, 4),
                 "pts": [[round(float(ll.iloc[i].x), 3), round(float(ll.iloc[i].y), 3), 1 if names.km.iloc[i] >= 10 else 0] for i in idx],
                 "far": [[names.name.iloc[i], round(float(ll.iloc[i].x), 3), round(float(ll.iloc[i].y), 3)] for i in idx if names.km.iloc[i] >= 10]})
    print(f"-{key:7s} {n:4d} unions, {k / n:5.1%} on open water (95% {lo:.0%} to {hi:.0%}), p = {p:.4f}, {len(ends[-1]['far'])} are 10 km or more away")
print(f"all {len(names)} names: {base:.1%}")

# ---- geographical-indication products: name, district(s), year the application was filed, kind ------------------------
# Source: BUILD, "Effective Utilization of Geographical Indication" (Nov 2025), Annex 1, after the DPDT register: the 60
# products registered by then, with their application dates. Kinds are mine: C cloth and craft, S sweets and dairy,
# F fruit, rice and crops, O fish, animals and other. "" as district means the whole country.
GI = [("Jamdani saree", "Dhaka", 2015, "C"), ("Hilsa", "", 2016, "O"), ("Khirsapat mango", "Chapainawabganj", 2017, "F"), ("Bijoypur white clay", "Netrokona", 2017, "O"),
      ("Kataribhog rice", "Dinajpur", 2017, "F"), ("Kalijira rice", "", 2017, "F"), ("Shataranji", "Rangpur", 2019, "C"), ("Rajshahi silk", "Rajshahi", 2017, "C"),
      ("Dhakai muslin", "Dhaka", 2018, "C"), ("Fazli mango", "Rajshahi|Chapainawabganj", 2017, "F"), ("Bagda shrimp", "", 2019, "O"), ("Sheetal pati", "", 2021, "C"),
      ("Bogura curd", "Bogura", 2018, "S"), ("Tulshimala rice", "Sherpur", 2018, "F"), ("Langra mango", "Chapainawabganj", 2017, "F"), ("Ashwina mango", "Chapainawabganj", 2017, "F"),
      ("Kachagolla", "Natore", 2023, "S"), ("Black Bengal goat", "", 2017, "O"), ("Porabari chamcham", "Tangail", 2023, "S"), ("Rasmalai", "Cumilla", 2023, "S"),
      ("Tiler khaja", "Kushtia", 2023, "S"), ("Haribhanga mango", "Rangpur", 2017, "F"), ("Agar", "Moulvibazar", 2017, "O"), ("Agar attar", "Moulvibazar", 2019, "O"),
      ("Muktagacha monda", "Mymensingh", 2023, "S"), ("Date molasses", "Jashore", 2023, "S"), ("Amritsagar banana", "Narsingdi", 2023, "F"), ("Sweet betel leaf", "Rajshahi", 2023, "F"),
      ("Rosogolla", "Gopalganj", 2023, "S"), ("Nakshi kantha", "Jamalpur", 2019, "C"), ("Tangail saree", "Tangail", 2024, "C"), ("Lotkon", "Narsingdi", 2023, "F"),
      ("Madhupur pineapple", "Tangail", 2023, "F"), ("Buffalo milk curd", "Bhola", 2023, "S"), ("Hajrapuri litchi", "Magura", 2023, "F"), ("Gamcha", "Sirajganj", 2024, "C"),
      ("Manipuri saree", "Sylhet", 2023, "C"), ("Mirpur katan saree", "Dhaka", 2024, "C"), ("Phuti cotton", "Dhaka", 2021, "F"), ("Khadi", "Cumilla", 2024, "C"),
      ("Chanamukhi", "Brahmanbaria", 2024, "S"), ("Bronze jewellery", "Gopalganj", 2024, "C"), ("Sundarbans honey", "Bagerhat", 2017, "O"), ("Chanar payesh", "Sherpur", 2024, "S"),
      ("Lungi", "Sirajganj", 2024, "C"), ("Jackfruit", "Gazipur", 2024, "F"), ("Rata Boro rice", "Kishoreganj", 2024, "F"), ("Astagram cheese", "Kishoreganj", 2024, "S"),
      ("Amra", "Barishal", 2024, "F"), ("Kumarkhali bed sheet", "Kushtia", 2024, "C"), ("Bedana litchi", "Dinajpur", 2024, "F"), ("Patkhir", "Munshiganj", 2024, "S"),
      ("Nak Fazli mango", "Naogaon", 2017, "F"), ("Jamurki sandesh", "Tangail", 2024, "S"), ("Phuti cotton seed and plant", "Dhaka", 2021, "F"), ("Mehersagar banana", "Meherpur", 2024, "F"),
      ("Balish mishti", "Netrokona", 2024, "S"), ("Fulbaria red sugar", "Mymensingh", 2024, "S"), ("Himsagar mango", "Meherpur", 2024, "F"), ("Faridpur jute", "Faridpur", 2024, "F")]
dn = [d["name"] for d in json.load(open(ROOT / "data" / "districts.json", encoding="utf-8"))["districts"]]
for n, d, y, k in GI:
    for x in d.split("|"): assert x == "" or x in dn, (n, x)
gi = [{"name": n, "d": [x for x in d.split("|") if x], "y": y, "k": k} for n, d, y, k in GI]
json.dump({"n": len(names), "n_all": len(u), "base": round(base, 4), "ends": ends, "gi": gi,
           "src": {"names": "Union names: BBS and OCHA, via geoBoundaries (ADM4); municipalities and numbered wards left out. A wide river: one mapped as an area in OpenStreetMap, 2017; the sea from the Natural Earth coast. Range: Wilson 95% interval. An ending is matched by spelling, so a few names carry it by chance.",
                   "gi": "The 60 products registered by late 2025 and their application dates: BUILD, Effective Utilization of Geographical Indication (2025), Annex 1, after the DPDT register. The year is when the application was filed, not when the mark was granted. Four more were registered by June 2026 and are not shown. The four kinds are a grouping made for this page."}},
          open(ROOT / "data" / "heritage.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("heritage.json", (ROOT / "data" / "heritage.json").stat().st_size // 1024, "KB;", len(gi), "products")
