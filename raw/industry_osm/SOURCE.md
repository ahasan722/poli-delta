# Industry sites from OpenStreetMap

`osm_industry_packed.txt`: OpenStreetMap contributors (ODbL), read on 30 November 2026 from the QLever SPARQL endpoint for the OSM planet
(https://qlever.dev/osm-planet). Everything inside the Bangladesh boundary (relation 184640) tagged power=plant, man_made=works, industrial=*,
named landuse=industrial, named building=industrial/factory/manufacture/warehouse, landuse=port or harbour=yes, and everything whose name matches a list of
industry words (garment, apparel, knit, sweater, denim, textile, spinning, jute mill, cement, steel, re-rolling, fertiliser, sugar mill, paper mill,
shipyard, ship breaking, pharma, ceramic, refinery, EPZ, economic zone, tannery, leather, footwear and a few more). Shops, pharmacies and other amenities were left out.

Format: records separated by `~`. `PB:` and `PA:` are brick kilns and food mills as packed coordinates. Every other record is one letter for the kind,
six base-36 characters for the place (three for (longitude - 88) x 1000, three for (latitude - 20.5) x 1000), then the name; power plants add
`|source|output|start date`. `pipeline/make_industry.py` reads it.
