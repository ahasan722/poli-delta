# Union names and boundaries

- `unions.geojson`: geoBoundaries gbOpen BGD ADM4 (simplified), 5,160 unions, after BBS and OCHA ROAP (CC BY 3.0 IGO).
  https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/main/releaseData/gbOpen/BGD/ADM4/geoBoundaries-BGD-ADM4_simplified.geojson
- `ne_50m_admin_0_countries.geojson`: Natural Earth 1:50m countries (public domain), for the coast.
  https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson

Both are large and are not kept in the repository; `pipeline/make_heritage.py` downloads them when they are missing.
