# The lines the Nakshi kantha view stitches -> data/kantha.json
# Country outline, the borders between districts (each drawn once), the named large rivers and one anchor point per district,
# all simplified to what a running stitch a few pixels long can follow. Coordinates are longitude and latitude.
import json, pathlib, collections
from shapely.geometry import shape, LineString, MultiLineString
from shapely.ops import unary_union, linemerge
ROOT = pathlib.Path(__file__).resolve().parent.parent
dj = json.load(open(ROOT / "data/districts.geojson"))
geo = [(f["properties"]["name"], shape(f["geometry"]).buffer(0)) for f in dj["features"]]
country = unary_union([g.buffer(0.004) for _, g in geo]).buffer(-0.004)
main = max(country.geoms, key=lambda g: g.area) if country.geom_type == "MultiPolygon" else country
isles = [g for g in (country.geoms if country.geom_type == "MultiPolygon" else []) if g is not main and g.area > 0.004]
R = lambda cs: [[round(x, 3), round(y, 3)] for x, y in cs]
outline = [R(main.exterior.simplify(0.012).coords)] + [R(g.exterior.simplify(0.012).coords) for g in isles]
inner = unary_union([g.boundary for _, g in geo]).difference(country.boundary.buffer(0.02))
inner = linemerge(inner) if inner.geom_type == "MultiLineString" else inner
borders = [R(l.simplify(0.012).coords) for l in (inner.geoms if hasattr(inner, "geoms") else [inner]) if l.length > 0.06]
rv = json.load(open(ROOT / "data/rivers.json"))["major"]
KEEP = ["Ganges", "Padma", "Jamuna", "Brahmaputra", "Meghna", "Surma", "Kushiyara", "Teesta", "Karnaphuli", "Old Brahmaputra", "Dharla", "Gorai", "Atrai"]
by = collections.defaultdict(list)
for r in rv:
    if r["name"] in KEEP and len(r["c"]) > 1: by[r["name"]].append(LineString(r["c"]))
frame = main.buffer(0.35)
rivers = []
for n, ls in by.items():
    m = linemerge(MultiLineString(ls)).intersection(frame)
    for l in (m.geoms if hasattr(m, "geoms") else [m]):
        if l.geom_type == "LineString" and l.length > 0.15: rivers.append({"name": n, "c": R(l.simplify(0.01).coords)})
cen = {n: [round(g.representative_point().x, 3), round(g.representative_point().y, 3)] for n, g in geo}
H = json.load(open(ROOT / "data/heritage.json")); miss = sorted({d for g in H["gi"] for d in g["d"]} - set(cen)); assert not miss, miss
out = {"outline": outline, "borders": borders, "rivers": rivers, "cen": cen, "box": [round(v, 2) for v in main.bounds]}
json.dump(out, open(ROOT / "data/kantha.json", "w"), separators=(",", ":"))
print(len(outline), "outline rings", sum(map(len, outline)), "pts;", len(borders), "border lines", sum(map(len, borders)), "pts;", len(rivers), "river lines", sorted({r["name"] for r in rivers}), (ROOT / "data/kantha.json").stat().st_size // 1024, "KB", out["box"])
