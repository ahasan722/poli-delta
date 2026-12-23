// heritage.js  --  v17: what the place names remember, and the products that carry a geographical indication.
// Names: every union whose name carries an ending is a point that keeps its size on screen. Choosing an ending lets
// its points in from north to south and steps the others back; the points far from open water can be kept alone.
// Products: one disc for each product on its district, arriving in the year its application was filed.
// The panel side: the endings as a list, the test (share on open water, with its 95% range), the years as bars.
import * as THREE from "three";
import { toScene } from "./terrain.js?v=21";
import { makeLabel } from "./layers.js?v=21";
import { BASE, NAMEK, GIK } from "./palette.js?v=21";

const fmt = d3.format(","), pct = v => Math.round(v * 100) + "%";
const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const kmh = (m, exag) => Math.max(m, 0) * 0.001 * exag;
export const NAME_GROUP = { water: "Named for water", market: "Named for trade", home: "Named for a settlement", land: "Named for the ground" };
export const GI_KIND = { C: "Cloth and craft", S: "Sweets and dairy", F: "Fruit, rice and crops", O: "Fish, animals and other" };
export const GI_ORDER = ["C", "S", "F", "O"];

const VS = `attribute float aT; attribute float aFar; uniform float size; uniform float pr; uniform float uIn; uniform float uFar; uniform float uTime;
varying float vA; varying float vFar;
void main() { float k = smoothstep(aT * 0.72, aT * 0.72 + 0.28, uIn); float keep = mix(1.0, aFar, uFar); vA = k * mix(0.1, 1.0, keep); vFar = aFar * uFar;
  float beat = 1.0 + 0.22 * vFar * sin(uTime * 3.0 + aT * 12.0);
  gl_PointSize = size * pr * (0.55 + 0.45 * k) * mix(1.0, 1.55, vFar) * beat; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const FS = `uniform vec3 col; uniform float op; varying float vA; varying float vFar;
void main() { vec2 q = gl_PointCoord - 0.5; float r = length(q) * 2.0; if (r > 1.0) discard; float rim = smoothstep(0.62, 0.74, r);
  vec3 c = mix(col, vec3(1.0), rim); float a = (1.0 - smoothstep(0.92, 1.0, r)) * op * vA; gl_FragColor = vec4(c, a); }`;
const lab = (text, lon, lat, y, o) => { const s = makeLabel(text, o); s.material.map.colorSpace = THREE.SRGBColorSpace; const p = toScene(lon, lat); p.y = y; s.position.copy(p); return s; };

export function buildNames(H, sampleH, exag) {
  const G = new THREE.Group(); G.name = "names";
  H.ends.forEach((e, k) => { const pos = [], at = [], far = [];
    e.pts.forEach(([lon, lat, f]) => { const v = toScene(lon, lat); v.y = kmh(sampleH(lon, lat), exag) + 2.2; pos.push(v.x, v.y, v.z); at.push((26.7 - lat) / 6.2); far.push(f); });
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("aT", new THREE.Float32BufferAttribute(at, 1)); g.setAttribute("aFar", new THREE.Float32BufferAttribute(far, 1));
    const m = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: FS, transparent: true, depthWrite: false, depthTest: false,
      uniforms: { col: { value: new THREE.Color(NAMEK[e.kind]).convertLinearToSRGB() }, op: { value: 0 }, size: { value: 9 }, pr: { value: Math.min(devicePixelRatio, 2) }, uIn: { value: 1 }, uFar: { value: 0 }, uTime: { value: 0 } } });
    const o = new THREE.Points(g, m); o.frustumCulled = false; o.renderOrder = 6 + k * 0.01; o.userData = { kind: "pts", key: e.key, t0: -9 }; G.add(o);
    if (e.far.length <= 26) e.far.forEach(([n, lon, lat]) => { const s = lab(n, lon, lat + 0.07, kmh(sampleH(lon, lat), exag) + 4, { size: 13, weight: 600, color: BASE.ink }); Object.assign(s.userData, { kind: "far", key: e.key }); s.renderOrder = 8; G.add(s); }); });
  return G;
}
// sel: an ending or null (all of them, by kind); far: keep only the unions 10 km or more from open water
export function updateNames(G, o, lf, time, sel, far, tSel, tFar) {
  G.visible = o > 0.01; if (!G.visible) return false;
  const kIn = still() ? 1 : Math.min(1, (time - tSel) / 1.1), kFar = far ? (still() ? 1 : Math.min(1, (time - tFar) / 0.5)) : 0;
  G.children.forEach(c => { const u = c.userData, on = !sel || u.key === sel;
    if (u.kind === "pts") { const m = c.material.uniforms; m.uTime.value = time; m.uIn.value = sel && on ? kIn : 1; m.uFar.value = sel && on ? kFar : 0; m.size.value = sel && on ? 12 : 8; m.op.value = o * (on ? (sel ? 1 : 0.88) : 0.07); c.renderOrder = sel && on ? 7 : 6; }
    else c.material.opacity = sel && on && far ? o * lf * kFar : 0; });
  return true;
}

// ---- products ---------------------------------------------------------------------------------------------------
export function buildGI(H, cen, sampleH, exag) {
  const G = new THREE.Group(); G.name = "gi"; const per = {};
  H.gi.forEach(g => g.d.forEach(d => (per[d] = per[d] || []).push(g)));
  Object.entries(per).forEach(([d, list]) => { const [lon0, lat0] = cen[d]; const n = list.length;
    list.forEach((g, i) => { const a = i / n * Math.PI * 2 - Math.PI / 2, rr = n === 1 ? 0 : 0.085 + 0.012 * n; const lon = lon0 + Math.cos(a) * rr * 1.08, lat = lat0 + Math.sin(a) * rr; const p = toScene(lon, lat); const y = kmh(sampleH(lon, lat), exag) + 2.4;
      const mk = (geo, col, kind, ro) => { const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false, depthTest: false })); m.rotation.x = -Math.PI / 2; m.position.set(p.x, y, p.z); m.userData = { kind, g }; m.renderOrder = ro; G.add(m); return m; };
      mk(new THREE.CircleGeometry(1, 36), "#ffffff", "halo", 6); mk(new THREE.CircleGeometry(0.8, 36), GIK[g.k], "disc", 6.1); mk(new THREE.RingGeometry(0.86, 1, 48), GIK[g.k], "pulse", 6.05);
      const s = lab(g.name, lon, lat + 0.075, y + 3, { size: 13, weight: 600, color: BASE.ink }); Object.assign(s.userData, { kind: "label", g }); s.renderOrder = 8; G.add(s); }); });
  return G;
}
// step: the timeline, a position in the list of years (0 to 7.99); kind: one of C, S, F, O or null
export function updateGI(G, o, lf, time, scale, step, years, kind) {
  G.visible = o > 0.01; if (!G.visible) return false; const cur = Math.min(years.length - 1, Math.floor(step + 1e-6)), R = 8.5;
  G.children.forEach(c => { const u = c.userData, g = u.g, on = !kind || g.k === kind; const si = years.indexOf(g.y), age = step - si, pop = still() ? (age >= 0 ? 1 : 0) : Math.max(0, Math.min(1, age / 0.3)); const e = pop * pop * (3 - 2 * pop), now = si === cur;
    if (u.kind === "label") { c.material.opacity = now && on ? o * lf * e : 0; return; }
    const r = R * scale * (0.55 + 0.45 * e) * (now ? 1.15 : 0.82);
    if (u.kind === "halo") { c.scale.setScalar(r); c.material.opacity = o * e * (on ? 0.95 : 0.25); }
    else if (u.kind === "disc") { c.scale.setScalar(r); c.material.opacity = o * e * (on ? (now ? 1 : 0.72) : 0.12); }
    else { const t = (time * 0.6 + g.y * 0.37 + g.name.length * 0.11) % 1; c.scale.setScalar(r * (1 + 1.1 * t)); c.material.opacity = now && on ? o * e * 0.6 * (1 - t) : 0; } });
  return true;
}

// ---- panel: the endings, and the test ---------------------------------------------------------------------------
export function namesList(H) {
  let h = "", g = "";
  for (const e of H.ends) { if (e.kind !== g) { g = e.kind; h += `<div class="hgrp">${NAME_GROUP[g]}</div>`; }
    h += `<button type="button" class="hrow" data-k="${e.key}" style="--c:${NAMEK[e.kind]}"><span class="he">-${e.key}</span><span class="hb" lang="bn">${e.bn}</span><span class="hg">${e.gloss}</span><span class="hn">${e.n}</span></button>`; }
  return h;
}
export function drawNameTest(el, H, state, onPick) {
  el.innerHTML = ""; const E = H.ends, w = Math.max(300, el.clientWidth || 356), row = 21, x0 = 62, xr = 38, top = 24, x = d3.scaleLinear().domain([0, 0.8]).range([x0, w - xr]);
  const s = d3.select(el).append("svg").attr("width", w).attr("height", top + E.length * row + 8).attr("font-family", "IBM Plex Sans, sans-serif").attr("role", "img").attr("aria-label", "Share of the unions with each ending that touch a wide river or the sea, with its 95% range");
  [0, 0.2, 0.4, 0.6, 0.8].forEach(v => { s.append("line").attr("x1", x(v)).attr("x2", x(v)).attr("y1", top - 6).attr("y2", top + E.length * row).attr("stroke", BASE.line);
    s.append("text").attr("x", x(v)).attr("y", 10).attr("text-anchor", "middle").attr("font-size", 11).attr("font-family", "IBM Plex Mono").attr("fill", BASE.dim).text(v * 100 + (v === 0.8 ? "%" : "")); });
  s.append("line").attr("x1", x(H.base)).attr("x2", x(H.base)).attr("y1", top - 8).attr("y2", top + E.length * row + 2).attr("stroke", BASE.ink).attr("stroke-width", 1.2).attr("stroke-dasharray", "4 3");
  s.append("text").attr("x", x(H.base) + 5).attr("y", top + E.length * row + 6).attr("font-size", 11).attr("font-weight", 600).attr("fill", BASE.ink).text("all unions " + pct(H.base));
  const T = still() ? 0 : 1; const rows = E.map((e, i) => { const c = NAMEK[e.kind], y = top + i * row + row / 2 - 2;
    const g = s.append("g").style("cursor", "pointer").on("click", () => onPick(e.key));
    g.append("rect").attr("x", 0).attr("y", y - row / 2 + 1).attr("width", w).attr("height", row - 2).attr("fill", "transparent");
    g.append("text").attr("x", 0).attr("y", y + 4).attr("font-size", 12.5).attr("font-weight", 500).attr("fill", BASE.ink).text("-" + e.key);
    g.append("line").attr("class", "ci").attr("y1", y).attr("y2", y).attr("stroke", c).attr("stroke-width", 2.4).attr("stroke-linecap", "round").attr("x1", x(H.base)).attr("x2", x(H.base)).transition().delay(T * i * 45).duration(T * 700).attr("x1", x(e.lo)).attr("x2", x(Math.min(0.8, e.hi)));
    g.append("circle").attr("class", "pt").attr("cy", y).attr("r", 5).attr("fill", c).attr("stroke", "#fff").attr("stroke-width", 1.5).attr("cx", x(H.base)).transition().delay(T * i * 45).duration(T * 700).attr("cx", x(e.share));
    g.append("text").attr("class", "v").attr("x", w).attr("y", y + 4).attr("text-anchor", "end").attr("font-size", 11.5).attr("font-family", "IBM Plex Mono").attr("fill", BASE.text).text(pct(e.share));
    g.append("title").text(`-${e.key}: ${e.n} unions, ${pct(e.share)} on open water (95% range ${pct(e.lo)} to ${pct(e.hi)}); permutation p = ${e.p < 0.001 ? "under 0.001" : e.p.toFixed(3)}`);
    return { e, g }; });
  const mark = sel => rows.forEach(({ e, g }) => { const on = !sel || e.key === sel; g.attr("opacity", on ? 1 : 0.3); g.select(".pt").attr("r", sel && on ? 7 : 5); g.select(".v").attr("font-weight", sel && on ? 600 : 400); });
  mark(state.herSel); return { mark };
}
export function nameCard(H, key, far) {
  if (!key) return `<p class="note">${fmt(H.n)} union names; <b>${pct(H.base)}</b> of them touch a wide river or the sea. On the map every dot is a union, coloured by what its ending means.</p>`;
  const e = H.ends.find(x => x.key === key), c = NAMEK[e.kind]; const verdict = e.p < 0.01 ? (e.share > H.base ? "well above" : "well below") : e.p < 0.1 ? (e.share > H.base ? "above, but the sample is small" : "below, but the sample is small") : "no different from";
  return `<div class="rcard" style="--c:${c}"><div class="rc-h"><b>-${e.key}</b><span class="hb" lang="bn" style="font-size:22px;color:${c}">${e.bn}</span><span>${e.gloss}</span></div>
    <div class="stats3"><div><b>${fmt(e.n)}</b><span>unions carry it</span></div><div><b>${pct(e.share)}</b><span>touch a wide river or the sea</span></div><div><b>${e.far.length}</b><span>lie 10 km or more from open water</span></div></div>
    <p class="note">All unions: ${pct(H.base)}. This ending is ${verdict} that (95% range ${pct(e.lo)} to ${pct(e.hi)}).${far ? " The map now keeps only the ones far from open water" + (e.far.length <= 26 ? ", by name." : ".") : ""}</p></div>`;
}

// ---- panel: the products, year by year ---------------------------------------------------------------------------
const YEARS = d3.range(2015, 2025);
export function drawGIYears(el, H, onPick) {
  el.innerHTML = ""; const w = Math.max(300, el.clientWidth || 356), h = 190, m = { l: 26, r: 6, t: 20, b: 26 }, bw = (w - m.l - m.r) / YEARS.length, y = d3.scaleLinear().domain([0, 22]).range([h - m.b, m.t]);
  const s = d3.select(el).append("svg").attr("width", w).attr("height", h).attr("font-family", "IBM Plex Sans, sans-serif").attr("role", "img").attr("aria-label", "Products put forward each year, by kind");
  [0, 10, 20].forEach(v => { s.append("line").attr("x1", m.l).attr("x2", w - m.r).attr("y1", y(v)).attr("y2", y(v)).attr("stroke", BASE.line); s.append("text").attr("x", m.l - 6).attr("y", y(v) + 4).attr("text-anchor", "end").attr("font-size", 11).attr("font-family", "IBM Plex Mono").attr("fill", BASE.dim).text(v); });
  const T = still() ? 0 : 1; const cols = YEARS.map((yr, i) => { const gs = H.gi.filter(g => g.y === yr), cx = m.l + (i + 0.5) * bw; const g = s.append("g").style("cursor", gs.length ? "pointer" : "default").on("click", () => gs.length && onPick(yr)); let acc = 0;
    g.append("rect").attr("x", cx - bw / 2).attr("y", m.t - 14).attr("width", bw).attr("height", h - m.t + 10).attr("fill", "transparent");
    GI_ORDER.forEach(k => { const n = gs.filter(q => q.k === k).length; if (!n) return; g.append("rect").attr("class", "seg").attr("x", cx - bw * 0.34).attr("width", bw * 0.68).attr("fill", GIK[k]).attr("y", y(0)).attr("height", 0)
      .transition().delay(T * i * 60).duration(T * 600).attr("y", y(acc + n)).attr("height", y(acc) - y(acc + n) - 1); acc += n; });
    if (gs.length) g.append("text").attr("class", "n").attr("x", cx).attr("y", y(acc) - 6).attr("text-anchor", "middle").attr("font-size", 11.5).attr("font-family", "IBM Plex Mono").attr("fill", BASE.text).text(gs.length);
    g.append("text").attr("class", "yr").attr("x", cx).attr("y", h - 8).attr("text-anchor", "middle").attr("font-size", 11).attr("font-family", "IBM Plex Mono").attr("fill", gs.length ? BASE.text : BASE.faint).text("'" + String(yr).slice(2));
    return { yr, g }; });
  const move = yr => cols.forEach(c => { const on = c.yr === yr; c.g.selectAll(".seg").attr("opacity", on ? 1 : 0.38); c.g.select(".n").attr("font-weight", on ? 600 : 400).attr("fill", on ? BASE.ink : BASE.text); c.g.select(".yr").attr("font-weight", on ? 600 : 400).attr("fill", on ? BASE.ink : null); });
  return { move };
}
export function giList(H, yr, kind) {
  const cur = H.gi.filter(g => g.y === yr).sort((a, b) => GI_ORDER.indexOf(a.k) - GI_ORDER.indexOf(b.k));
  if (!cur.length) return `<p class="note">No application in ${yr}.</p>`;
  return cur.map(g => `<li style="opacity:${!kind || g.k === kind ? 1 : 0.3}"><i style="background:${GIK[g.k]}"></i><b>${g.name}</b><span>${g.d.length ? g.d.join(" and ") : "whole country"}</span></li>`).join("");
}
