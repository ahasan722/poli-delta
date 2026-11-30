# Industry sites from OpenStreetMap -> data/industry.json
# The raw file holds what was read from OpenStreetMap (through the QLever SPARQL endpoint) on 30 November 2026:
# every object in Bangladesh tagged as a power plant, works, industrial land or port, and every object whose name
# carries a word such as Garments, Textile, Cement or Steel. This script cleans the names, drops what is plainly
# not a production site (shops, schools, depots, offices) and counts the sites by district.
# OpenStreetMap is drawn by volunteers: the map shows what has been mapped, not a register of every factory.
import json, re, pathlib, collections
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
ROOT = pathlib.Path(__file__).resolve().parent.parent
raw = (ROOT / "raw/industry_osm/osm_industry_packed.txt").read_text(encoding="utf-8")
b36 = lambda s: (int(s[:3], 36) / 1000 + 88, int(s[3:6], 36) / 1000 + 20.5)

KINDS = {"G": "Garments", "T": "Textiles and spinning", "L": "Leather and footwear", "J": "Jute mills", "P": "Medicines",
         "S": "Steel and metal", "C": "Cement", "F": "Fertiliser and chemicals", "K": "Paper, glass and ceramics", "O": "Oil and gas",
         "E": "Power plants", "Y": "Shipyards and ship breaking", "H": "Ports", "Z": "Export and industrial zones", "A": "Rice, sugar and food mills", "B": "Brick kilns"}
NEED = {"G": r"garment|apparel|knit|sweater|denim|fashion|composite|cloth|wear|dress|attire|jeans|shirt|socks|intimate|stitch|laundr|washing|jacket",
        "T": r"textile|spinning|dyeing|weaving|fabric|yarn|cotton|tex\b|lace", "L": r"tanner|leather|shoe|footwear|hide", "J": r"jute", "P": r"pharmaceutical|bioscience|biopharma",
        "S": r"steel|rolling|foundry|casting|ispat|metal|srm\b", "C": r"\bcement", "F": r"fertili|chemical|urea|kafco", "K": r"paper|glass|ceramic", "O": r"refiner|petroleum|lpg|oil (plant|depot|installation)|gas field|tank terminal",
        "Y": r"ship|dockyard|marine", "H": r"\bport\b", "Z": r".", "E": r"."}
DROP = r"institute|universit|training|vocational|mosque|dormitory|godown|warehouse|ware house|buying house|association|corporation|bhaban|sub.?station|pharmacy|telecom|traders|review|bridge|alumini?um|department|calibration|helipad|centre|center|autogas|corner|villa\b|research|depot$|r/a$|officer|store$|\brout\b|compound|complain|somitee|development board|bpdb$|oil pump|cylinders|exploration|south pad|oil company|house$|studio|building|kv\b|avenue|\blab\b"
KEEP_DEPOT = r"oil depot"

pts = collections.defaultdict(list)
for rec in raw.split("~"):
    if rec.startswith("PB:") or rec.startswith("PA:"):
        k, s = rec[1], rec[3:]
        for i in range(0, len(s), 6): pts[k].append([*b36(s[i:i + 6]), ""])
        continue
    k, (lon, lat), rest = rec[0], b36(rec[1:7]), rec[7:]
    if k == "E":
        name, src, mw, _ = (rest.split("|") + ["", "", ""])[:4]
        if re.search(DROP, name, re.I) or (not name and not src) or re.search(r"gas field", name, re.I): continue
        m = re.match(r"([\d.]+)\s*MW", mw, re.I); src = src.split(";")[0].replace("diesel", "oil")
        pts[k].append([lon, lat, name.strip() or "Power plant", src or "", float(m.group(1)) if m else None]); continue
    name = re.sub(r"\s*[ঀ-৿][ঀ-৿ ().,\-।]*$", "", rest).strip() or rest.strip()          # keep the English half of a two-script name
    if not name and k != "Y": continue
    if re.search(DROP, name, re.I) and not re.search(KEEP_DEPOT, name, re.I): continue
    if not re.search(NEED[k], name, re.I): continue
    if k == "P" and not re.search(r"ltd|limited|factory|bioscience|company|pharmaceuticals", name, re.I): continue
    if k == "O" and re.search(r"multi oil|station", name, re.I): continue
    pts[k].append([lon, lat, name])

dj = json.load(open(ROOT / "data/districts.geojson"))
geoms = [shape(f["geometry"]).buffer(0) for f in dj["features"]]; names = [f["properties"].get("name") or f["properties"].get("ADM2_EN") or f["properties"].get("shapeName") for f in dj["features"]]
tree = STRtree(geoms)
def district(lon, lat):
    p = Point(lon, lat)
    for i in tree.query(p):
        if geoms[i].contains(p): return names[i]
    return None
by = collections.defaultdict(collections.Counter); out = {}
for k, rows in pts.items():
    keep = []
    for r in rows:
        d = district(r[0], r[1])
        if not d: continue
        by[d][k] += 1; keep.append([round(r[0], 4), round(r[1], 4), *r[2:]])
    out[k] = keep
# the belts the tour stops at: a box, and what OpenStreetMap holds inside it
BELTS = [["Dhaka, Gazipur and Savar", [90.15, 23.65, 90.62, 24.32]], ["Narayanganj and the Meghna bank", [90.45, 23.52, 90.85, 23.95]], ["Chattogram and Sitakunda", [91.62, 22.2, 92.0, 22.75]],
         ["Khulna, Jashore and Mongla", [89.15, 22.4, 89.75, 23.25]], ["Sylhet gas fields and Chhatak", [91.1, 24.2, 92.1, 25.1]], ["Bogura, Sirajganj and Pabna", [88.95, 23.95, 89.85, 24.95]]]
belts = []
for name, b in BELTS:
    c = {k: sum(1 for r in rows if b[0] <= r[0] <= b[2] and b[1] <= r[1] <= b[3]) for k, rows in out.items()}
    belts.append({"name": name, "box": b, "n": {k: v for k, v in c.items() if v}})
res = {"kinds": {k: {"name": v, "n": len(out.get(k, []))} for k, v in KINDS.items()}, "pts": out, "belts": belts,
       "districts": {d: dict(c) for d, c in sorted(by.items())},
       "src": "OpenStreetMap contributors (ODbL), read on 30 November 2026. Sites are those tagged as works, industrial land, power plants or ports, or named as a mill or factory. The map shows what volunteers have drawn so far, not a register: Mapped in Bangladesh counts 3,320 export garment factories, far more than appear here.",
       "date": "2026-11-30"}
json.dump(res, open(ROOT / "data/industry.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
for k, v in res["kinds"].items(): print(f"{k} {v['name']:32s} {v['n']}")
print("power with MW:", sum(1 for r in out["E"] if r[4]), "total MW", round(sum(r[4] or 0 for r in out["E"])))
for b in belts: print(b["name"], b["n"])
top = sorted(by.items(), key=lambda kv: -(kv[1]["G"] + kv[1]["T"]))[:8]; print([(d, c["G"] + c["T"]) for d, c in top])
print((ROOT / "data/industry.json").stat().st_size // 1024, "KB")
