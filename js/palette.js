// palette.js  --  v6: every colour on the map comes from here, so 2D, 3D, the key, the charts and the sheet agree.
// Base map: neutral greys, so the data layer is the only saturated thing on screen.
// Data: ColorBrewer sequential ramps (Brewer & Harrower, colorbrewer2.org); one categorical accent from Okabe & Ito.
// pipeline/colours.py reads the hex values below, simulates colour-blind vision and checks the gaps.
export const BASE = {
  page: "#ffffff",
  map: "#f1f3f5",      // canvas behind the relief
  land: "#e9ecef",
  water: "#dbe4ea",
  outline: "#9aa5b1",
  ink: "#111827",
  text: "#374151",
  dim: "#6b7280",
  faint: "#8b93a0",     // non-text only (rules, inactive dots): WCAG 1.4.11 asks 3:1
  line: "#e5e7eb",
  out: "#d5d9de"       // districts outside the rule
};

// hurricane-force passes since 1960 (the rule's colour): ColorBrewer YlOrRd, 4 classes
export const SEV = { 3: "#fecc5c", 4: "#fd8d3c", 5: "#f03b20", 6: "#bd0026" };
export const sevHex = n => n >= 6 ? SEV[6] : n >= 5 ? SEV[5] : n >= 4 ? SEV[4] : n >= 3 ? SEV[3] : BASE.out;

// cyclone wind along a track, and the wind streaks: ColorBrewer YlOrRd, 3 darker classes so they hold on a light map
export const WIND = { gale: "#fd8d3c", hurricane: "#e31a1c", major: "#800026", calm: "#8a96a3" };
export const windHex = kt => kt >= 96 ? WIND.major : kt >= 64 ? WIND.hurricane : kt >= 34 ? WIND.gale : WIND.calm;

// water and height: ColorBrewer Blues for the sea taking the land, YlGnBu for ground under the cutoff
export const FLOOD = { shallow: "#6baed6", deep: "#08519c" };
export const LOW = { high: "#c7e9b4", low: "#225ea8" };            // 5 m -> 0 m
export const DEPTH = { shelf: "#deebf7", mid: "#9ecae1", deep: "#2171b5" };   // ColorBrewer Blues, the Bay by depth
export const RIVER = { quiet: "#9ebcd4", strong: "#2171b5" };

// crop production (Explore, the district sheet): ColorBrewer YlGn, five of its nine steps, spaced for colour-blind readers
export const CROP = ["#d9f0a3", "#78c679", "#41ab5d", "#238443", "#005a32"];   // YlGn 9-class steps 3, 5, 6, 7, 8
export const CROP_NAME = { aman: "Aman rice", boro: "Boro rice", aus: "Aus rice", wheat: "Wheat", potato: "Potato", jute: "Jute", maize: "Maize", onion: "Onion", garlic: "Garlic", fish_total: "Inland fish", fish_culture: "Farmed fish", fish_capture: "Fish caught inland", fish_shrimp: "Shrimp and prawn farms", fish_bagda: "Bagda (tiger shrimp) farms", fish_galda: "Galda (giant prawn) farms" };

// landscapes (the 30 agro-ecological zones in five groups): Tableau 10, chosen for meaning (water blue for the coast,
// grain yellow for the floodplains, violet for the haor basins, earth brown for the terraces, forest green for the hills)
export const REGION = { coast: "#4e79a7", floodplains: "#edc948", basins: "#b07aa1", terraces: "#9c755f", hills: "#59a14f" };
export const REGION_ORDER = ["coast", "floodplains", "basins", "terraces", "hills"];

// the atlas sections
export const FISH = { sanct: "#CC79A7", halda: "#E69F00", ground: "#0072B2", run: "#1f2937" };   // Okabe-Ito reddish purple, orange, blue
export const GAUGE = ["#c6dbef", "#6baed6", "#2171b5", "#08306b"];                                 // ColorBrewer Blues: record peak above danger level
export const ERODE = { Jamuna: "#a63603", Padma: "#e6550d", Ganges: "#fd8d3c", coast: "#a63603" };  // ColorBrewer Oranges by land lost
export const JUNCTION = "#111827";
export const SEASON = { pre: "#E69F00", post: "#0072B2", other: "#8b93a0" };                         // Okabe-Ito: before and after the monsoon

// v11: wetlands, waterbirds, fish by district
export const WET = { fill: "#9ecae1", haor: "#02818a", edge: "#016450", text: "#014636", beel: "#D55E00" };   // ColorBrewer Blues / PuBuGn; Okabe-Ito vermillion for beels
export const BIRD = { site: "#E69F00", edge: "#a66f00", text: "#6b4700", flow: "#374151" };                    // Okabe-Ito orange
export const FISHR = ["#d0d1e6", "#74a9cf", "#3690c0", "#0570b0", "#034e7b"];                                  // ColorBrewer PuBu 9-class steps 3, 5, 6, 7, 8

// v12: the Sundarbans, tea, and the crops of the year (ColorBrewer PRGn / PiYG greens; Dark2 for the six crops)
export const MANGROVE = { fill: "#1b7837", edge: "#00441b", text: "#00441b" };
export const TEA = { fill: "#4d9221", edge: "#276419", text: "#276419" };
export const SEASONCOL = { aman: "#1b9e77", boro: "#d95f02", aus: "#7570b3", jute: "#e7298a", wheat: "#e6ab02", potato: "#a6761d" };

// v13: roads (ColorBrewer YlOrBr), rail in ink-grey, bridges in ink
export const ROAD = { major: "#cc4c02", minor: "#fe9929", bridge: "#111827" };
export const RAIL = { line: "#374151", train: "#fbbf24" };

// v14: rainfall, ColorBrewer Blues by month (mm)
export const RAIN = ["#c6dbef", "#9ecae1", "#6baed6", "#3182bd", "#08519c"];

// v15: people. Density BuPu, distance to care YlOrBr, burden PuRd (ColorBrewer 9-class steps 3, 5, 6, 7, 8);
// facilities: ink dots for health complexes, Okabe-Ito blue squares for district hospitals, reddish purple rings for tertiary care
export const POPC = ["#bfd3e6", "#8c96c6", "#8c6bb1", "#88419d", "#6e016b"];
export const ACC = ["#fee391", "#fec44f", "#fe9929", "#cc4c02", "#8c2d04"];
export const BURD = ["#d4b9da", "#df65b0", "#e7298a", "#ce1256", "#91003f"];
export const CARE = { uhc: "#111827", dh: "#0072B2", ter: "#CC79A7", proj: "#88419d", wb: "#6b7280" };

// one categorical accent: the place where silt was let back in (Okabe-Ito bluish green)
export const ACCENT = "#009E73";
// selection is drawn in ink, not a hue, so it never reads as data
export const SELECT = BASE.ink;

export const hex = s => parseInt(s.slice(1), 16);
export const rgb01 = s => { const n = hex(s); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; };

// v16: rivers by the system they reach the sea through (Okabe-Ito blue, vermillion and bluish green; Paul Tol purple),
// the countries a river crosses (Bangladesh in its flag's green, the others in warm tones that step away from it),
// and the city corporations (Okabe-Ito orange with a dark edge, to stand off the grey relief)
export const RSYS = { Brahmaputra: "#0072B2", Ganges: "#D55E00", Meghna: "#AA4499", coast: "#009E73" };
export const NATION = { Bangladesh: "#006a4e", India: "#f4a259", China: "#bc4b51", Bhutan: "#e9c46a", Nepal: "#8d99ae", Myanmar: "#8d99ae" };
export const CITYC = { fill: "#E69F00", edge: "#8a4b00", text: "#3b2300" };

// v17: what a place name's ending means (Okabe-Ito blue, vermillion, bluish green; a dark gold for the ground),
// and the four kinds of product with a geographical indication (Paul Tol purple with the same three Okabe-Ito hues)
export const NAMEK = { water: "#0072B2", market: "#D55E00", home: "#009E73", land: "#B8860B" };
export const GIK = { C: "#AA4499", S: "#D55E00", F: "#009E73", O: "#0072B2" };

// v18: the economy board. The trail is coloured by decade (a grey for the 1970s, then ColorBrewer and Okabe-Ito hues that
// stay apart for colour-blind readers); bars rise in bluish green and fall in vermillion; the correlation table runs
// from red (opposite) through white to blue (together), ColorBrewer RdBu ends.
export const DECADE = { 1970: "#8b93a0", 1980: "#56B4E9", 1990: "#0072B2", 2000: "#009E73", 2010: "#E69F00", 2020: "#D55E00" };
export const ECO = { bubble: "#006a4e", up: "#009E73", down: "#D55E00", farm: "#E69F00", industry: "#0072B2", services: "#AA4499", pos: "#2166ac", neg: "#b2182b", remit: "#D55E00", exports: "#0072B2", tour: "#009E73" };
// industry sites, by what is made (Tableau 10, with darker steps where a tint would fade on the relief)
export const INDK = { G: "#e15759", T: "#f28e2b", L: "#b07aa1", J: "#9c755f", P: "#d37295", S: "#4e79a7", C: "#79706e", F: "#59a14f", K: "#499894", O: "#1b1b1b", E: "#b6992d", Y: "#1f4e79", H: "#0b3954", Z: "#86bcb6", A: "#a0a0a0", B: "#c4a484" };
// the nakshi kantha view: thread colours a kantha is sewn in (red, indigo, black, with turmeric yellow and green), on white cloth
export const KANTHA = { red: "#b3202a", indigo: "#1f3a8a", black: "#1b1b1b", border: "#9aa3ad", ground: "#e3e6ea", C: "#b3202a", S: "#b97a00", F: "#1f6f43", O: "#1f3a8a" };
