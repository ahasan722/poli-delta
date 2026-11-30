// industry.js  --  v19: where things are made. Every site is a point that keeps its size on screen, coloured by what
// it makes. The points come in as a wave from Dhaka outward; choosing a kind steps the others back. The largest
// power plants, the ports and the export zones carry their names. The panel side: kinds as chips, the belts the
// tour stops at, districts as bars and the power plants as a list.
import * as THREE from "three";
import { toScene } from "./terrain.js?v=19";
import { makeLabel } from "./layers.js?v=19";
import { BASE, INDK } from "./palette.js?v=19";

const fmt = d3.format(","), still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const kmh = (m, exag) => Math.max(m, 0) * 0.001 * exag;
export const IND_ORDER = ["G", "T", "L", "J", "P", "S", "C", "F", "K", "O", "E", "Y", "H", "Z", "A", "B"];
export const IND_SETS = { clothing: ["G", "T", "L", "Z", "H"], heavy: ["S", "C", "F", "K", "O", "E", "Y", "H", "J", "P"] };
const SIZE = { B: 4.5, A: 5.5, G: 8.5, T: 8.5, L: 8, E: 10, H: 14, Z: 12 };
const FUEL = { gas: "gas", oil: "oil", coal: "coal", solar: "solar", hydro: "hydro", wind: "wind", nuclear: "nuclear" };

const VS = `attribute float aT; attribute float aS; uniform float size; uniform float pr; uniform float uIn; uniform float uTime; uniform float uBeat;
varying float vA;
void main() { float k = smoothstep(aT * 0.75, aT * 0.75 + 0.25, uIn); vA = k;
  float beat = 1.0 + uBeat * 0.16 * sin(uTime * 2.6 + aT * 40.0);
  gl_PointSize = size * aS * pr * (0.4 + 0.6 * k) * beat; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const FS = `uniform vec3 col; uniform float op; varying float vA;
void main() { vec2 q = gl_PointCoord - 0.5; float r = length(q) * 2.0; if (r > 1.0) discard; float rim = smoothstep(0.6, 0.74, r);
  vec3 c = mix(col, vec3(1.0), rim); float a = (1.0 - smoothstep(0.9, 1.0, r)) * op * vA; gl_FragColor = vec4(c, a); }`;

export function buildIndustry(I, sampleH, exag) {
  const G = new THREE.Group(); G.name = "industry"; const far = (lon, lat) => Math.min(1, Math.hypot((lon - 90.41) * 0.92, lat - 23.8) / 3.6);
  [...IND_ORDER].reverse().forEach((k, i) => { const rows = I.pts[k] || []; if (!rows.length) return; const pos = [], at = [], as = [];
    rows.forEach(r => { const v = toScene(r[0], r[1]); v.y = kmh(sampleH(r[0], r[1]), exag) + 2.2; pos.push(v.x, v.y, v.z); at.push(far(r[0], r[1])); as.push(k === "E" ? 0.75 + Math.sqrt((r[4] || 60) / 1320) * 1.25 : 1); });
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("aT", new THREE.Float32BufferAttribute(at, 1)); g.setAttribute("aS", new THREE.Float32BufferAttribute(as, 1));
    const m = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: FS, transparent: true, depthWrite: false, depthTest: false,
      uniforms: { col: { value: new THREE.Color(INDK[k]).convertLinearToSRGB() }, op: { value: 0 }, size: { value: SIZE[k] || 9 }, pr: { value: Math.min(devicePixelRatio, 2) }, uIn: { value: 1 }, uTime: { value: 0 }, uBeat: { value: 0 } } });
    const o = new THREE.Points(g, m); o.frustumCulled = false; o.renderOrder = 6 + i * 0.01; o.userData = { kind: "pts", k }; G.add(o); });
  const named = [...(I.pts.H || []).map(r => ["H", r, r[2]]), ...(I.pts.Z || []).filter(r => /export processing|epz/i.test(r[2])).map(r => ["Z", r, r[2].replace(/Export Processing Zone/i, "EPZ")]),
    ...(I.pts.E || []).filter(r => (r[4] || 0) >= 500).map(r => ["E", r, `${r[2].replace(/\s*(Thermal |Coal |Combined Cycle |combined cycle )?(Power (Plant|Station)|power (plant|station))$/i, "").replace(/ \d+ ?MW/i, "")} ${fmt(Math.round(r[4]))} MW`])];
  named.forEach(([k, r, text]) => { const s = makeLabel(text, { size: 12.5, weight: 600, color: BASE.ink }); s.material.map.colorSpace = THREE.SRGBColorSpace; const p = toScene(r[0], r[1] + 0.045); p.y = kmh(sampleH(r[0], r[1]), exag) + 3.6; s.position.copy(p);
    Object.assign(s.userData, { kind: "label", k }); s.renderOrder = 8; G.add(s); });
  return G;
}
// sel: an array of kinds or null (all); tIn: when the wave began
export function updateIndustry(G, o, lf, time, sel, tIn) {
  G.visible = o > 0.01; if (!G.visible) return false; const kIn = still() ? 1 : Math.min(1, Math.max(0, (time - tIn) / 2.2));
  G.children.forEach(c => { const u = c.userData, on = !sel || sel.includes(u.k);
    if (u.kind === "pts") { const m = c.material.uniforms; m.uTime.value = time; m.uIn.value = kIn; m.uBeat.value = sel && on && !still() ? 1 : 0; m.size.value = (SIZE[u.k] || 9) * (sel && on ? 1.25 : 1); m.op.value = o * (on ? 0.95 : 0.06); }
    else c.material.opacity = on && (sel || u.k !== "E") ? o * lf * kIn : 0; });
  return true;
}
// the named site nearest the pointer, within 11 px
export function pickIndustry(I, camera, w, h, x, y, sel, sampleH, exag) {
  let best = null, bd = 11 * 11; const v = new THREE.Vector3();
  for (const k of IND_ORDER) { if (k === "B" || k === "A" || (sel && !sel.includes(k))) continue;
    for (const r of I.pts[k] || []) { const p = toScene(r[0], r[1]); v.set(p.x, kmh(sampleH(r[0], r[1]), exag) + 2.2, p.z).project(camera); if (v.z > 1) continue;
      const dx = (v.x * 0.5 + 0.5) * w - x, dy = (-v.y * 0.5 + 0.5) * h - y, d = dx * dx + dy * dy; if (d < bd) { bd = d; best = { k, r }; } } }
  if (!best) return null; const { k, r } = best;
  return { k, name: r[2], what: k === "E" ? `Power plant${FUEL[r[3]] ? ", " + FUEL[r[3]] : ""}${r[4] ? ", " + fmt(Math.round(r[4])) + " MW" : ""}` : I.kinds[k].name };
}

// ---- panel ------------------------------------------------------------------------------------------------------
export const indChips = (I, sel) => `<button type="button" class="chip${!sel ? " on" : ""}" data-k="">All</button>` + IND_ORDER.filter(k => I.kinds[k].n).map(k =>
  `<button type="button" class="chip${sel && sel.length === 1 && sel[0] === k ? " on" : ""}" data-k="${k}"><i class="dot" style="background:${INDK[k]}"></i>${I.kinds[k].name} <small>${fmt(I.kinds[k].n)}</small></button>`).join("");
export function beltList(I, cur) {
  return I.belts.map((b, i) => { const top = Object.entries(b.n).filter(([k]) => k !== "B" && k !== "A").sort((a, c) => c[1] - a[1]).slice(0, 4);
    return `<button type="button" class="belt${cur === i ? " on" : ""}" data-i="${i}"><b>${i + 1}</b><span><strong>${b.name}</strong><small>${top.map(([k, n]) => `<i class="dot" style="background:${INDK[k]}"></i>${n} ${I.kinds[k].name.toLowerCase()}`).join(" · ")}</small></span></button>`; }).join("");
}
// one belt as bars: what OpenStreetMap holds inside its box
export function drawBelt(el, I, i) {
  el.innerHTML = ""; const b = i == null ? null : I.belts[i]; const rows = IND_ORDER.filter(k => k !== "B").map(k => [k, b ? (b.n[k] || 0) : I.kinds[k].n]).filter(d => d[1] > 0).sort((a, c) => c[1] - a[1]);
  const w = el.clientWidth || 340, bh = 19, m = { l: 168, r: 44, t: 2, b: 4 }, h = m.t + m.b + rows.length * bh; const x = d3.scaleLinear().domain([0, d3.max(rows, d => d[1])]).range([m.l, w - m.r]);
  const s = d3.select(el).append("svg").attr("width", w).attr("height", h).attr("font-family", "IBM Plex Sans, sans-serif").attr("role", "img").attr("aria-label", `Sites by kind, ${b ? b.name : "all of Bangladesh"}`);
  rows.forEach(([k, n], j) => { const y = m.t + j * bh; s.append("text").attr("x", m.l - 8).attr("y", y + 13).attr("text-anchor", "end").attr("font-size", 12.5).attr("fill", BASE.text).text(I.kinds[k].name);
    const r = s.append("rect").attr("x", m.l).attr("y", y + 3).attr("height", bh - 6).attr("fill", INDK[k]).attr("width", still() ? x(n) - m.l : 0); if (!still()) r.transition().duration(500).delay(j * 25).attr("width", x(n) - m.l);
    s.append("text").attr("x", x(n) + 5).attr("y", y + 13).attr("font-size", 12).attr("font-family", "IBM Plex Mono").attr("fill", BASE.ink).text(fmt(n)); });
}
// garment and textile sites by district, the ten with most
export function drawIndDistricts(el, I) {
  el.innerHTML = ""; const rows = Object.entries(I.districts).map(([d, c]) => [d, c.G || 0, c.T || 0]).sort((a, b) => b[1] + b[2] - a[1] - a[2]).slice(0, 10);
  const w = el.clientWidth || 340, bh = 21, m = { l: 96, r: 40, t: 2, b: 4 }, h = m.t + m.b + rows.length * bh; const x = d3.scaleLinear().domain([0, d3.max(rows, d => d[1] + d[2])]).range([m.l, w - m.r]);
  const s = d3.select(el).append("svg").attr("width", w).attr("height", h).attr("font-family", "IBM Plex Sans, sans-serif").attr("role", "img").attr("aria-label", "Garment and textile sites by district");
  rows.forEach(([d, g, t], j) => { const y = m.t + j * bh; s.append("text").attr("x", m.l - 8).attr("y", y + 14).attr("text-anchor", "end").attr("font-size", 12.5).attr("fill", BASE.text).text(d);
    s.append("rect").attr("x", m.l).attr("y", y + 3).attr("height", bh - 7).attr("width", x(g) - m.l).attr("fill", INDK.G); s.append("rect").attr("x", x(g)).attr("y", y + 3).attr("height", bh - 7).attr("width", x(g + t) - x(g)).attr("fill", INDK.T);
    s.append("text").attr("x", x(g + t) + 5).attr("y", y + 14).attr("font-size", 12).attr("font-family", "IBM Plex Mono").attr("fill", BASE.ink).text(g + t);
    if (j === 0) { s.append("text").attr("x", m.l + 5).attr("y", y + 13.5).attr("font-size", 11).attr("fill", "#fff").text("garments"); if (x(g + t) - x(g) > 50) s.append("text").attr("x", x(g) + 5).attr("y", y + 13.5).attr("font-size", 11).attr("fill", "#fff").text("textiles"); } });
}
export const plantList = I => [...I.pts.E].filter(r => r[4]).sort((a, b) => b[4] - a[4]).slice(0, 10).map(r =>
  `<div class="prow"><span>${r[2]}</span><small>${FUEL[r[3]] || ""}</small><b>${fmt(Math.round(r[4]))} MW</b></div>`).join("");
