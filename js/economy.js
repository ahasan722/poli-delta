// economy.js  --  v18: Bangladesh's economy through time.
// The board covers the map for the Economy section: one country followed through fifty years on any two measures.
// A bubble (its area is the population) moves along its own trail as the year on the timeline changes; the trail is
// coloured by decade so the eye can date every bend. The panel side: small charts for growth, remittances, exports
// and tourism, and a table of what moved together from year to year.
import { BASE, DECADE, ECO } from "./palette.js?v=20";

const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const f0 = d3.format(",.0f"), f1 = d3.format(".1f"), f2 = d3.format(".2f");
export const show = (v, fmt) => v == null ? "–" : fmt === "usd" ? "$" + f0(v) : fmt === "musd" ? (v >= 1000 ? "$" + f1(v / 1000) + " bn" : "$" + f0(v) + " M") : fmt === "int" ? f0(v) : fmt === "m1" ? f1(v) + " M" : fmt === "pct2" ? f2(v) + "%" : f1(v) + "%";
const LOG = new Set(["usd", "musd", "int"]);
const decadeOf = y => Math.min(2020, Math.floor(y / 10) * 10);
const at = (rows, y) => { const i = d3.bisector(d => d[0]).right(rows, y) - 1; if (i < 0) return rows[0][1]; if (i >= rows.length - 1) return rows[rows.length - 1][1]; const a = rows[i], b = rows[i + 1]; return a[1] + (b[1] - a[1]) * (y - a[0]) / (b[0] - a[0]); };
export const PICKS = ["gdp_pc", "gdp_growth", "remit_gdp", "remit_usd", "exports_gdp", "merch_exports", "manuf_exports_share", "industry_gdp", "agri_gdp", "services_gdp", "fdi_gdp", "inflation", "female_lfp", "tour_arrivals"];

export function createBoard(el, E, onAxes) {
  const S = E.series; let xk = "gdp_pc", yk = "remit_gdp", year = 2025, svg, sx, sy, sr, pts = [], W = 0, H = 0;
  el.innerHTML = `<div class="b-head"><label>Up the side <select id="bY"></select></label><label>Along the bottom <select id="bX"></select></label></div><div class="b-chart"></div><p class="b-note">One country, one bubble: its area is the number of people. The line is the path it has taken, coloured by decade.</p>`;
  const opts = (sel, cur, withYear) => { sel.innerHTML = (withYear ? `<option value="year">Year</option>` : "") + PICKS.map(k => `<option value="${k}">${S[k].name}, ${S[k].unit}</option>`).join(""); sel.value = cur; };
  const bX = el.querySelector("#bX"), bY = el.querySelector("#bY"); opts(bX, xk, true); opts(bY, yk, false);
  bX.addEventListener("change", () => { xk = bX.value; draw(); onAxes?.(xk, yk); }); bY.addEventListener("change", () => { yk = bY.value; draw(); onAxes?.(xk, yk); });
  const scale = (k, vals, range) => { if (k === "year") return d3.scaleLinear().domain(d3.extent(vals)).range(range); const lg = LOG.has(S[k].fmt) && d3.min(vals) > 0;
    if (lg) return d3.scaleLog().domain([d3.min(vals) * 0.85, d3.max(vals) * 1.18]).range(range); const lo = Math.min(0, d3.min(vals)), hi = d3.max(vals); return d3.scaleLinear().domain([lo < 0 ? lo * 1.1 : 0, hi * 1.1]).nice().range(range); };
  function draw() {
    const box = el.querySelector(".b-chart"); W = box.clientWidth; H = box.clientHeight; if (W < 80 || H < 80) return; box.innerHTML = "";
    const m = { l: 76, r: 40, t: 26, b: 56 }; const ym = new Map(S[yk].v); const yrs = (xk === "year" ? S[yk].v.map(d => d[0]) : S[xk].v.map(d => d[0]).filter(y => ym.has(y)));
    const xm = xk === "year" ? null : new Map(S[xk].v); pts = yrs.map(y => ({ y, x: xk === "year" ? y : xm.get(y), v: ym.get(y) }));
    svg = d3.select(box).append("svg").attr("width", W).attr("height", H).attr("font-family", "IBM Plex Sans, sans-serif").attr("role", "img").attr("aria-label", `${S[yk].name} against ${xk === "year" ? "the year" : S[xk].name}, Bangladesh`);
    if (!pts.length) { svg.append("text").attr("x", W / 2).attr("y", H / 2).attr("text-anchor", "middle").attr("fill", BASE.dim).text("These two measures have no years in common."); return; }
    sx = scale(xk, pts.map(p => p.x), [m.l, W - m.r]); sy = scale(yk, pts.map(p => p.v), [H - m.b, m.t]); sr = d3.scaleSqrt().domain([0, 180]).range([0, Math.max(26, Math.min(W, H) * 0.075)]);
    svg.append("text").attr("class", "b-year").attr("x", (m.l + W - m.r) / 2).attr("y", (m.t + H - m.b) / 2).attr("text-anchor", "middle").attr("dominant-baseline", "central").attr("font-family", "Newsreader, serif").attr("font-size", Math.min(W * 0.3, H * 0.52)).attr("fill", "#eef0f3").text(year);
    const tx = xk === "year" ? sx.ticks(8) : LOG.has(S[xk].fmt) ? logTicks(sx) : sx.ticks(6), ty = LOG.has(S[yk].fmt) ? logTicks(sy) : sy.ticks(6);
    const lab = (k, v) => k === "year" ? String(v) : S[k].fmt === "usd" ? "$" + d3.format("~s")(v) : S[k].fmt === "musd" ? (v >= 1000 ? "$" + d3.format("~g")(v / 1000) + " bn" : "$" + d3.format("~g")(v) + " M") : S[k].fmt === "int" ? d3.format("~s")(v) : d3.format("~g")(v) + "%";
    tx.forEach(v => { svg.append("line").attr("x1", sx(v)).attr("x2", sx(v)).attr("y1", m.t).attr("y2", H - m.b).attr("stroke", BASE.line); svg.append("text").attr("x", sx(v)).attr("y", H - m.b + 20).attr("text-anchor", "middle").attr("font-size", 13).attr("font-family", "IBM Plex Mono").attr("fill", BASE.dim).text(lab(xk, v)); });
    ty.forEach(v => { svg.append("line").attr("x1", m.l).attr("x2", W - m.r).attr("y1", sy(v)).attr("y2", sy(v)).attr("stroke", v === 0 ? BASE.faint : BASE.line); svg.append("text").attr("x", m.l - 10).attr("y", sy(v) + 4).attr("text-anchor", "end").attr("font-size", 13).attr("font-family", "IBM Plex Mono").attr("fill", BASE.dim).text(lab(yk, v)); });
    svg.append("text").attr("x", W - m.r).attr("y", H - 12).attr("text-anchor", "end").attr("font-size", 14).attr("font-weight", 600).attr("fill", BASE.ink).text(xk === "year" ? "Year" : `${S[xk].name}, ${S[xk].unit}${LOG.has(S[xk].fmt) ? " (each step multiplies)" : ""}`);
    svg.append("text").attr("x", m.l - 58).attr("y", 14).attr("font-size", 14).attr("font-weight", 600).attr("fill", BASE.ink).text(`${S[yk].name}, ${S[yk].unit}`);
    svg.append("g").attr("class", "b-trail"); svg.append("g").attr("class", "b-dots"); svg.append("g").attr("class", "b-now");
    // one faint line for the whole path, so the road ahead can be seen
    svg.select(".b-trail").append("path").attr("d", d3.line().x(p => sx(p.x)).y(p => sy(p.v))(pts)).attr("fill", "none").attr("stroke", "#e3e6ea").attr("stroke-width", 2);
    for (let i = 1; i < pts.length; i++) svg.select(".b-trail").append("line").attr("class", "seg").datum(pts[i]).attr("x1", sx(pts[i - 1].x)).attr("y1", sy(pts[i - 1].v)).attr("x2", sx(pts[i].x)).attr("y2", sy(pts[i].v)).attr("stroke", DECADE[decadeOf(pts[i].y)]).attr("stroke-width", 3.2).attr("stroke-linecap", "round").attr("opacity", 0);
    svg.select(".b-dots").selectAll("circle").data(pts).join("circle").attr("cx", p => sx(p.x)).attr("cy", p => sy(p.v)).attr("r", 3.2).attr("fill", p => DECADE[decadeOf(p.y)]).attr("stroke", "#fff").attr("stroke-width", 1).attr("opacity", 0).append("title").text(p => `${p.y}: ${show(p.v, S[yk].fmt)}${xk === "year" ? "" : ", " + show(p.x, S[xk].fmt)}`);
    pts.filter((p, i) => i === 0 || p.y % 10 === 0).forEach(p => svg.select(".b-dots").append("text").attr("class", "dec").datum(p).attr("x", sx(p.x) + 7).attr("y", sy(p.v) - 8).attr("font-size", 12.5).attr("font-family", "IBM Plex Mono").attr("font-weight", 500).attr("fill", DECADE[decadeOf(p.y)]).attr("opacity", 0).text(p.y));
    const g = svg.select(".b-now"); g.append("circle").attr("class", "bub").attr("fill", ECO.bubble).attr("fill-opacity", 0.82).attr("stroke", "#fff").attr("stroke-width", 2);
    g.append("text").attr("class", "bl1").attr("font-size", 15).attr("font-weight", 600).attr("fill", BASE.ink).attr("paint-order", "stroke").attr("stroke", "#fff").attr("stroke-width", 4);
    g.append("text").attr("class", "bl2").attr("font-size", 13).attr("fill", BASE.text).attr("paint-order", "stroke").attr("stroke", "#fff").attr("stroke-width", 4);
    move(year);
  }
  function move(y) {
    year = y; if (!svg || !pts.length) return; const lo = pts[0].y, hi = pts[pts.length - 1].y, yc = Math.max(lo, Math.min(hi, y)), yr = Math.round(yc);
    svg.select(".b-year").text(Math.round(y)); svg.selectAll(".seg").attr("opacity", p => p.y <= yc + 0.001 ? 1 : 0); svg.select(".b-dots").selectAll("circle").attr("opacity", p => p.y <= yc + 0.001 ? 1 : 0); svg.selectAll(".dec").attr("opacity", p => p.y <= yc + 0.001 ? 1 : 0);
    const X = xk === "year" ? yc : at(S[xk].v, yc), V = at(S[yk].v, yc), P = at(S.pop.v, yc), cx = sx(X), cy = sy(V), r = sr(P); const left = cx > W * 0.72;
    svg.select(".bub").attr("cx", cx).attr("cy", cy).attr("r", r);
    svg.select(".bl1").attr("x", cx + (left ? -r - 8 : r + 8)).attr("y", cy - 3).attr("text-anchor", left ? "end" : "start").text(`${yr}${y < lo - 0.5 ? " (no figure yet)" : ""}: ${show(at(S[yk].v, yr), S[yk].fmt)}`);
    svg.select(".bl2").attr("x", cx + (left ? -r - 8 : r + 8)).attr("y", cy + 15).attr("text-anchor", left ? "end" : "start").text(`${xk === "year" ? "" : show(at(S[xk].v, yr), S[xk].fmt) + " · "}${f1(at(S.pop.v, yr))} M people`);
  }
  const set = (x, y) => { xk = x; yk = y; bX.value = x; bY.value = y; draw(); };
  new ResizeObserver(() => draw()).observe(el.querySelector(".b-chart"));
  return { set, move, axes: () => [xk, yk] };
}

// ---- panel charts --------------------------------------------------------------------------------------------------
function frame(el, h, label) { el.innerHTML = ""; const w = Math.max(300, el.clientWidth || 356); return { w, h, s: d3.select(el).append("svg").attr("width", w).attr("height", h).attr("font-family", "IBM Plex Sans, sans-serif").attr("role", "img").attr("aria-label", label) }; }
const axisY = (s, y, ticks, x0, x1, fmt) => ticks.forEach(v => { s.append("line").attr("x1", x0).attr("x2", x1).attr("y1", y(v)).attr("y2", y(v)).attr("stroke", v === 0 ? BASE.faint : BASE.line); s.append("text").attr("x", x0 - 6).attr("y", y(v) + 4).attr("text-anchor", "end").attr("font-size", 11).attr("font-family", "IBM Plex Mono").attr("fill", BASE.dim).text(fmt(v)); });
const axisX = (s, x, yrs, y) => yrs.forEach(v => s.append("text").attr("x", x(v)).attr("y", y).attr("text-anchor", "middle").attr("font-size", 11).attr("font-family", "IBM Plex Mono").attr("fill", BASE.dim).text(v));
export function ecoBars(el, rows, o = {}) {
  const { w, h, s } = frame(el, o.h || 170, o.label || "bars by year"), m = { l: 44, r: 8, t: 14, b: 22 }, x = d3.scaleLinear().domain([rows[0][0] - 0.6, rows[rows.length - 1][0] + 0.6]).range([m.l, w - m.r]);
  const lo = Math.min(0, d3.min(rows, d => d[1])), y = d3.scaleLinear().domain([lo, d3.max(rows, d => d[1]) * 1.08]).nice().range([h - m.b, m.t]), bw = Math.max(1.5, (w - m.l - m.r) / (rows[rows.length - 1][0] - rows[0][0] + 1) - 1.2), T = still() ? 0 : 1;
  axisY(s, y, y.ticks(4), m.l, w - m.r, o.tick || (v => v)); axisX(s, x, o.years || [rows[0][0], 1990, 2010, rows[rows.length - 1][0]].filter((v, i, a) => v >= rows[0][0] && a.indexOf(v) === i), h - 6);
  const bars = s.selectAll("rect").data(rows).join("rect").attr("x", d => x(d[0]) - bw / 2).attr("width", bw).attr("fill", d => d[1] < 0 ? (o.neg || ECO.down) : (o.col || ECO.up)).attr("y", y(0)).attr("height", 0);
  bars.transition().delay((d, i) => T * i * 9).duration(T * 500).attr("y", d => Math.min(y(0), y(d[1]))).attr("height", d => Math.abs(y(d[1]) - y(0))); bars.append("title").text(d => `${d[0]}: ${(o.tip || (v => v))(d[1])}`);
  const mark = s.append("line").attr("y1", m.t).attr("y2", h - m.b).attr("stroke", BASE.ink).attr("stroke-width", 1).attr("stroke-dasharray", "2 2").attr("opacity", 0);
  return { move: yr => { mark.attr("opacity", yr >= rows[0][0] && yr <= rows[rows.length - 1][0] ? 1 : 0).attr("x1", x(yr)).attr("x2", x(yr)); bars.attr("opacity", d => d[0] <= yr + 0.5 ? 1 : 0.28); } };
}
export function ecoLines(el, list, o = {}) {      // list: [{ name, rows, col }]
  const { w, h, s } = frame(el, o.h || 180, o.label || "lines by year"), m = { l: 44, r: o.r || 96, t: 12, b: 22 }, all = list.flatMap(l => l.rows), x = d3.scaleLinear().domain(d3.extent(all, d => d[0])).range([m.l, w - m.r]);
  const y = d3.scaleLinear().domain([0, d3.max(all, d => d[1]) * 1.08]).nice().range([h - m.b, m.t]), T = still() ? 0 : 1; axisY(s, y, y.ticks(4), m.l, w - m.r, o.tick || (v => v)); axisX(s, x, o.years || [x.domain()[0], 1990, 2010, x.domain()[1]].filter((v, i, a) => v >= x.domain()[0] && a.indexOf(v) === i), h - 6);
  const ends = list.map(l => ({ l, yy: y(l.rows[l.rows.length - 1][1]) })).sort((a, b) => a.yy - b.yy); for (let i = 1; i < ends.length; i++) if (ends[i].yy - ends[i - 1].yy < 14) ends[i].yy = ends[i - 1].yy + 14;
  list.forEach(l => { const p = s.append("path").attr("d", d3.line().x(d => x(d[0])).y(d => y(d[1]))(l.rows)).attr("fill", "none").attr("stroke", l.col).attr("stroke-width", 2.4).attr("stroke-linejoin", "round");
    if (T) { const L = p.node().getTotalLength(); p.attr("stroke-dasharray", `${L} ${L}`).attr("stroke-dashoffset", L).transition().duration(1200).ease(d3.easeCubicInOut).attr("stroke-dashoffset", 0); } });
  ends.forEach(({ l, yy }) => s.append("text").attr("x", x(l.rows[l.rows.length - 1][0]) + 6).attr("y", yy + 4).attr("font-size", 12).attr("font-weight", 600).attr("fill", l.col).text(l.name));
  const mark = s.append("line").attr("y1", m.t).attr("y2", h - m.b).attr("stroke", BASE.ink).attr("stroke-width", 1).attr("stroke-dasharray", "2 2").attr("opacity", 0);
  return { move: yr => mark.attr("opacity", yr >= x.domain()[0] && yr <= x.domain()[1] ? 1 : 0).attr("x1", x(yr)).attr("x2", x(yr)) };
}
export function ecoStack(el, E) {
  const S = E.series, keys = ["agri_gdp", "industry_gdp", "services_gdp"], cols = [ECO.farm, ECO.industry, ECO.services], names = ["Farming", "Industry", "Services"]; const { w, h, s } = frame(el, 180, "Shares of GDP from farming, industry and services"), m = { l: 44, r: 70, t: 10, b: 22 };
  const yrs = S.agri_gdp.v.map(d => d[0]), rows = yrs.map((yv, i) => { const o = { y: yv }; keys.forEach(k => o[k] = S[k].v[i][1]); return o; }), x = d3.scaleLinear().domain(d3.extent(yrs)).range([m.l, w - m.r]), y = d3.scaleLinear().domain([0, 100]).range([h - m.b, m.t]);
  const st = d3.stack().keys(keys).offset(d3.stackOffsetExpand)(rows); st.forEach((layer, i) => { s.append("path").attr("d", d3.area().x(d => x(d.data.y)).y0(d => y(d[0] * 100)).y1(d => y(d[1] * 100))(layer)).attr("fill", cols[i]).attr("opacity", 0.9);
    const last = layer[layer.length - 1]; s.append("text").attr("x", w - m.r + 6).attr("y", y((last[0] + last[1]) * 50) + 4).attr("font-size", 12).attr("font-weight", 600).attr("fill", cols[i]).text(`${names[i]} ${Math.round((last[1] - last[0]) * 100)}%`); });
  axisY(s, y, [0, 50, 100], m.l, m.l, v => v + "%"); axisX(s, x, [1972, 1990, 2010, 2025], h - 6);
  const mark = s.append("line").attr("y1", m.t).attr("y2", h - m.b).attr("stroke", "#fff").attr("stroke-width", 1.5).attr("opacity", 0); return { move: yr => mark.attr("opacity", 1).attr("x1", x(yr)).attr("x2", x(yr)) };
}
// what moved together from year to year: a half matrix, blue for together, red for opposite
export function ecoCorr(el, E) {
  const C = E.corr, n = C.keys.length; el.innerHTML = ""; const w = Math.max(300, el.clientWidth || 356), x0 = 150, cell = Math.floor((w - x0 - 4) / n), h = n * cell + 8; const col = d3.scaleLinear().domain([-0.6, 0, 0.6]).range([ECO.neg, "#f7f7f7", ECO.pos]).clamp(true);
  const s = d3.select(el).append("svg").attr("width", w).attr("height", h).attr("font-family", "IBM Plex Sans, sans-serif").attr("role", "img").attr("aria-label", "How strongly each pair of measures moved together from year to year"); const T = still() ? 0 : 1;
  C.labels.forEach((l, i) => { s.append("text").attr("x", x0 - 8).attr("y", i * cell + cell / 2 + 4).attr("text-anchor", "end").attr("font-size", 11.5).attr("fill", BASE.text).text(l);
    for (let j = 0; j <= i; j++) { const r = C.r[i][j]; if (i === j) { s.append("text").attr("x", x0 + j * cell + cell / 2).attr("y", i * cell + cell / 2 + 4).attr("text-anchor", "middle").attr("font-size", 10).attr("font-family", "IBM Plex Mono").attr("fill", BASE.faint).text(i + 1); continue; }
      const g = s.append("g"); g.append("rect").attr("x", x0 + j * cell + 1).attr("y", i * cell + 1).attr("width", cell - 2).attr("height", cell - 2).attr("rx", 2).attr("fill", r == null ? "#fff" : col(r)).attr("stroke", r == null ? BASE.line : "none").attr("opacity", 0).transition().delay(T * (i + j) * 40).duration(T * 300).attr("opacity", 1);
      if (r != null && Math.abs(r) >= 0.3) g.append("text").attr("x", x0 + j * cell + cell / 2).attr("y", i * cell + cell / 2 + 4).attr("text-anchor", "middle").attr("font-size", 10.5).attr("font-family", "IBM Plex Mono").attr("fill", Math.abs(r) > 0.45 ? "#fff" : BASE.ink).text((r > 0 ? "+" : "−") + Math.abs(r).toFixed(1).replace(/^0/, ""));
      g.append("title").text(`${l} with ${C.labels[j]}: ${r == null ? "too few years" : (r > 0 ? "+" : "") + r.toFixed(2)}`); } });
}

function logTicks(sc) { const [a, b] = sc.domain(), out = []; for (let e = Math.floor(Math.log10(a)); e <= Math.ceil(Math.log10(b)); e++) for (const k of [1, 2, 5]) { const v = k * 10 ** e; if (v >= a && v <= b) out.push(v); } return out.length >= 2 ? out : sc.ticks(4); }
