// kantha.js  --  v20: the heritage map sewn as a nakshi kantha. Everything on the cloth is a running stitch: the coast,
// the district lines, the rivers, and one motif for each of the sixty products, sewn in the year it was put forward.
// The four motifs are ones a kantha carries: the lotus, the wheel, the kalka and the fish. Stitches are laid out once
// from a fixed seed, so the cloth is the same on every visit; drawing is a plain 2D canvas.
import { BASE, KANTHA } from "./palette.js?v=20";

export const KAN_MOTIF = { C: "lotus", S: "wheel", F: "kalka", O: "fish" };
const TAU = Math.PI * 2, still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

// a polyline as running stitches: [x1, y1, x2, y2] each, a thread's length on top and a gap underneath
function stitch(pts, len, gap, rnd, out = []) {
  let carry = 0, on = true, want = len * (0.8 + rnd() * 0.4), sx = pts[0][0], sy = pts[0][1];
  for (let i = 1; i < pts.length; i++) { let [ax, ay] = pts[i - 1]; const [bx, by] = pts[i]; let d = Math.hypot(bx - ax, by - ay); if (d < 1e-6) continue; const ux = (bx - ax) / d, uy = (by - ay) / d;
    while (carry + d >= want) { const st = want - carry; ax += ux * st; ay += uy * st; d -= st; carry = 0; if (on) out.push([sx, sy, ax, ay]); else { sx = ax; sy = ay; } on = !on; want = (on ? len : gap) * (0.8 + rnd() * 0.4); if (on) { sx = ax; sy = ay; } }
    carry += d; if (on && i < pts.length - 1 && carry > len * 0.35) { out.push([sx, sy, bx, by]); sx = bx; sy = by; carry = 0; want = len * (0.8 + rnd() * 0.4); } }
  if (on && carry > len * 0.3) out.push([sx, sy, pts[pts.length - 1][0], pts[pts.length - 1][1]]);
  return out;
}
// the motifs, as outlines in a unit circle
const ring = (f, n = 72) => Array.from({ length: n + 1 }, (_, i) => f(i / n * TAU));
const MOTIF = {
  lotus: () => [ring(t => { const r = 0.52 + 0.48 * Math.abs(Math.cos(4 * t)); return [r * Math.cos(t), r * Math.sin(t)]; }, 120), ring(t => [0.26 * Math.cos(t), 0.26 * Math.sin(t)], 28)],
  wheel: () => [ring(t => [Math.cos(t), Math.sin(t)], 56), ring(t => [0.3 * Math.cos(t), 0.3 * Math.sin(t)], 24), ...Array.from({ length: 8 }, (_, i) => { const a = i / 8 * TAU; return [[0.36 * Math.cos(a), 0.36 * Math.sin(a)], [0.92 * Math.cos(a), 0.92 * Math.sin(a)]]; })],
  kalka: () => { const bend = ([x, y]) => { const k = Math.max(0, (0.25 - y) / 1.25); return [x + 0.62 * k * k - 0.12, y * 0.95 + 0.08]; };
    const body = []; for (let i = 0; i <= 64; i++) { const t = i / 64 * TAU; body.push(bend([0.74 * Math.sin(t) * Math.pow(Math.sin(t / 2), 1.5), -Math.cos(t)])); }
    return [body, ring(t => bend([0.2 * Math.cos(t), 0.2 * Math.sin(t) + 0.42]), 20), [bend([0, 0.1]), bend([0, -0.45])]]; },
  fish: () => { const top = [], bot = []; for (let i = 0; i <= 24; i++) { const u = i / 24, x = -0.95 + u * 1.45, w = 0.46 * Math.sin(Math.PI * Math.pow(u, 0.8)); top.push([x, -w]); bot.push([x, w]); }
    return [[...top, [1, -0.42], [0.82, 0], [1, 0.42], ...bot.reverse()], [[-0.42, -0.3], [-0.32, 0], [-0.42, 0.3]], ring(t => [0.06 * Math.cos(t) - 0.66, 0.06 * Math.sin(t) - 0.1], 8)]; }
};

export function createKantha(el, H, K, onHover) {
  const cv = document.createElement("canvas"); cv.setAttribute("role", "img"); cv.setAttribute("aria-label", "Bangladesh sewn as a nakshi kantha: the coast, districts and rivers in running stitch, and a motif for each of 60 products with a geographical indication"); el.appendChild(cv);
  const ctx = cv.getContext("2d"), base = document.createElement("canvas"), bx = base.getContext("2d");
  let W = 0, H2 = 0, dpr = 1, P = null, L = null, items = [], tOpen = -9, last = "", kind = null, hot = -1;
  const years = [...new Set(H.gi.map(g => g.y))].sort((a, b) => a - b);

  function layout() {
    const r = el.getBoundingClientRect(); W = Math.max(280, r.width); H2 = Math.max(280, r.height); dpr = Math.min(devicePixelRatio || 1, 2);
    for (const c of [cv, base]) { c.width = Math.round(W * dpr); c.height = Math.round(H2 * dpr); } cv.style.width = W + "px"; cv.style.height = H2 + "px";
    const phone = W < 560, pad = phone ? 16 : 30, top = pad + 16, bot = H2 - (phone ? 96 : 118), [x0, y0, x1, y1] = [87.9, 20.55, 92.8, 26.7], kx = Math.cos(23.7 * Math.PI / 180);
    const s = Math.min((W - pad * 2 - 40) / ((x1 - x0) * kx), (bot - top) / (y1 - y0)), ox = W / 2 - (x0 + x1) / 2 * kx * s, oy = (top + bot) / 2 + (y0 + y1) / 2 * s;
    P = (lon, lat) => [ox + lon * kx * s, oy - lat * s]; const rnd = rng(1971), proj = c => c.map(p => P(p[0], p[1])), u = Math.max(0.8, Math.min(1.25, s / 110));
    L = { u, pad, phone, coast: [], border: [], river: [], ground: [], frame: [], wave: [] };
    K.outline.forEach(c => stitch(proj(c), 6.2 * u, 3.4 * u, rnd, L.coast)); K.borders.forEach(c => stitch(proj(c), 3.6 * u, 3.8 * u, rnd, L.border));
    K.rivers.forEach(rv => { const p = proj(rv.c), wide = /Ganges|Padma|Jamuna|Meghna|Brahmaputra/.test(rv.name); stitch(p, 5.4 * u, 3 * u, rnd, L.river);
      if (wide) { const off = p.map((q, i) => { const a = p[Math.max(0, i - 1)], b = p[Math.min(p.length - 1, i + 1)], d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [q[0] - (b[1] - a[1]) / d * 3.2 * u, q[1] + (b[0] - a[0]) / d * 3.2 * u]; }); stitch(off, 5.4 * u, 3 * u, rnd, L.river); } });
    // the ground: rows of small stitches across the whole cloth, as the quilting that holds the layers together
    for (let y = pad + 20, i = 0; y < H2 - pad - 16; y += 7 * u, i++) stitch([[pad + 18 + (i % 2) * 4 * u, y], [W - pad - 18, y]], 3.2 * u, 4.6 * u, rnd, L.ground);
    // the border: two red rows and a wave between them
    const f = (m) => [[m, m], [W - m, m], [W - m, H2 - m], [m, H2 - m], [m, m]]; stitch(f(pad), 7 * u, 4 * u, rnd, L.frame); stitch(f(pad + 12), 7 * u, 4 * u, rnd, L.frame);
    const wave = []; const m = pad + 6; const side = (ax, ay, bx2, by2) => { const d = Math.hypot(bx2 - ax, by2 - ay), n = Math.round(d / 9), nx = -(by2 - ay) / d, ny = (bx2 - ax) / d; for (let i = 0; i <= n; i++) { const t = i / n, o = (i % 2 ? 3.2 : -3.2); wave.push([ax + (bx2 - ax) * t + nx * o, ay + (by2 - ay) * t + ny * o]); } };
    side(m, m, W - m, m); side(W - m, m, W - m, H2 - m); side(W - m, H2 - m, m, H2 - m); side(m, H2 - m, m, m); stitch(wave, 5 * u, 3 * u, rnd, L.wave);
    // the motifs: one for each product, at its district; those of the whole country in a row along the bottom
    const R = (phone ? 6.6 : 12) * u; const whole = H.gi.filter(g => !g.d.length);
    items = H.gi.map((g, i) => { const nat = !g.d.length, j = nat ? whole.indexOf(g) : 0; const bay = P(90.25, 21.02), a = nat ? [bay[0] + (j - (whole.length - 1) / 2) * R * 2.9, bay[1]] : P(...K.cen[g.d[0]]);
      return { g, i, nat, ax: a[0], ay: a[1], x: a[0], y: a[1], r: g.name === "Nakshi kantha" ? R * 1.5 : R, to: !nat && g.d[1] ? P(...K.cen[g.d[1]]) : null }; });
    const free = items.filter(q => !q.nat); const seen = {}; free.forEach(q => { const k = q.g.d[0], n = seen[k] = (seen[k] || 0) + 1; if (n > 1) { const a = n * 2.4; q.x += Math.cos(a) * q.r * 1.6; q.y += Math.sin(a) * q.r * 1.6; } });
    for (let it = 0; it < 90; it++) for (let a = 0; a < free.length; a++) { const p = free[a]; for (let b = a + 1; b < free.length; b++) { const q = free[b], dx = q.x - p.x, dy = q.y - p.y, d = Math.hypot(dx, dy) || 0.01, need = (p.r + q.r) * 1.08;
      if (d < need) { const k = (need - d) / d * 0.5; p.x -= dx * k; p.y -= dy * k; q.x += dx * k; q.y += dy * k; } } p.x += (p.ax - p.x) * 0.03; p.y += (p.ay - p.y) * 0.03; }
    items.forEach(q => { const rr = rng(100 + q.i), rot = q.g.k === "F" ? (rr() - 0.5) * 0.5 : q.g.k === "O" ? (rr() - 0.5) * 0.4 : rr() * TAU, c = Math.cos(rot), sn = Math.sin(rot);
      q.st = []; MOTIF[KAN_MOTIF[q.g.k]]().forEach(part => stitch(part.map(([x, y]) => [q.x + (x * c - y * sn) * q.r, q.y + (x * sn + y * c) * q.r]), (L.phone ? 2.3 : 3.1) * u, (L.phone ? 1.5 : 1.9) * u, rr, q.st));
      q.tie = q.to ? stitch([[q.x, q.y], q.to], 3 * u, 4 * u, rr).filter(s2 => Math.hypot(s2[0] - q.x, s2[1] - q.y) > q.r * 1.1) : []; });
    // order within a year: by longitude, so the needle crosses the cloth
    years.forEach((y, yi) => { const ys = items.filter(q => q.g.y === y).sort((a, b) => a.x - b.x); ys.forEach((q, j) => { q.yi = yi; q.t0 = ys.length > 1 ? j / ys.length * 0.62 : 0; q.dt = Math.max(0.3, 1 / ys.length * 0.9); }); });
    last = "";
  }
  const line = (c, segs, col, w, n = segs.length, a = 1) => { if (!n) return; c.globalAlpha = a; c.strokeStyle = col; c.lineWidth = w; c.beginPath(); for (let i = 0; i < n; i++) { const s = segs[i]; c.moveTo(s[0], s[1]); c.lineTo(s[2], s[3]); } c.stroke(); c.globalAlpha = 1; };

  function draw(step, time) {
    if (!L) layout(); const u = L.u, kIn = still() ? 1 : Math.min(1, Math.max(0, (time - tOpen) / 3.2)), yi = Math.floor(step + 1e-6), f = step - yi;
    const key = [kIn.toFixed(3), step.toFixed(3), kind, hot, W, H2].join("|"); if (key === last) return false; last = key;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, W, H2); ctx.lineCap = "round";
    const part = (a, b) => Math.min(1, Math.max(0, (kIn - a) / (b - a)));
    line(ctx, L.ground, KANTHA.ground, 1 * u, Math.round(L.ground.length * part(0, 0.9)));
    line(ctx, L.frame, KANTHA.red, 1.9 * u); line(ctx, L.wave, KANTHA.indigo, 1.5 * u);
    line(ctx, L.border, KANTHA.border, 1.15 * u, Math.round(L.border.length * part(0.35, 1)));
    line(ctx, L.river, KANTHA.indigo, 1.7 * u, Math.round(L.river.length * part(0.2, 0.85)));
    line(ctx, L.coast, KANTHA.black, 1.9 * u, Math.round(L.coast.length * part(0, 0.6)));
    let needle = null;
    for (const q of items) { const p = q.yi < yi ? 1 : q.yi > yi ? 0 : Math.min(1, Math.max(0, (f - q.t0) / q.dt)); if (p <= 0 || kIn < 0.5) continue; const dim = kind && q.g.k !== kind, n = Math.round(q.st.length * p), col = KANTHA[q.g.k];
      ctx.globalAlpha = 1; ctx.fillStyle = "#ffffff"; ctx.beginPath(); ctx.arc(q.x, q.y, q.r * 1.04, 0, TAU); ctx.fill();
      if (p >= 1) line(ctx, q.tie, col, 1.2 * u, q.tie.length, dim ? 0.15 : 0.7);
      line(ctx, q.st, col, (q.i === hot ? 2.5 : 1.75) * u, n, dim ? 0.16 : 1); if (p < 1 && n) needle = [q.st[n - 1][2], q.st[n - 1][3], col]; }
    if (needle && !still()) { ctx.strokeStyle = needle[2]; ctx.lineWidth = 1 * u; ctx.beginPath(); ctx.moveTo(needle[0], needle[1]); ctx.quadraticCurveTo(needle[0] + 16, needle[1] - 26, needle[0] + 34, needle[1] - 30); ctx.stroke();
      ctx.strokeStyle = "#555"; ctx.lineWidth = 1.6 * u; ctx.beginPath(); ctx.moveTo(needle[0], needle[1]); ctx.lineTo(needle[0] + 9, needle[1] - 13); ctx.stroke(); }
    // words: the row for the whole country, and the product the cloth is named for
    ctx.font = `500 ${L.phone ? 10.5 : 12}px "IBM Plex Sans", sans-serif`; ctx.textAlign = "center"; ctx.fillStyle = BASE.text;
    const nat = items.filter(q => q.nat); if (nat.length && kIn >= 0.5) ctx.fillText("not tied to one district", (nat[0].x + nat[nat.length - 1].x) / 2, nat[0].y + nat[0].r + 15);
    const nk = items.find(q => q.g.name === "Nakshi kantha"); if (nk && (nk.yi < yi || (nk.yi === yi && f >= nk.t0 + nk.dt)) && kIn >= 0.5 && !(kind && kind !== "C")) { ctx.font = `600 ${L.phone ? 11 : 12.5}px "IBM Plex Sans", sans-serif`; ctx.textAlign = "right"; ctx.strokeStyle = "#fff"; ctx.lineWidth = 4; ctx.lineJoin = "round";
      const t = `Nakshi kantha, ${nk.g.d[0]}, ${nk.g.y}`, tw = ctx.measureText(t).width, lx = Math.max(L.pad + 20 + tw, nk.x - nk.r * 0.5), ly = nk.y - nk.r - 7; ctx.strokeText(t, lx, ly); ctx.fillStyle = BASE.ink; ctx.fillText(t, lx, ly); }
    return true;
  }
  function shown(q, step) { const yi = Math.floor(step + 1e-6); return q.yi < yi || (q.yi === yi && step - yi >= q.t0); }
  let curStep = 7.99;
  cv.addEventListener("pointermove", e => { const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; let best = -1, bd = 1e9;
    for (const q of items) { if (!shown(q, curStep) || (kind && q.g.k !== kind)) continue; const d = Math.hypot(q.x - x, q.y - y) / q.r; if (d < 1.25 && d < bd) { bd = d; best = q.i; } }
    if (best !== hot) { hot = best; cv.style.cursor = hot >= 0 ? "pointer" : ""; } onHover(hot >= 0 ? items[hot].g : null, e.clientX, e.clientY); });
  cv.addEventListener("pointerleave", () => { hot = -1; onHover(null); });
  new ResizeObserver(() => { if (el.offsetWidth) { L = null; last = ""; } }).observe(el);
  return { open(t) { tOpen = t; last = ""; }, tick(step, time) { curStep = step; return draw(step, time); }, kind(k) { kind = k; last = ""; }, years, items: () => items, point: name => { if (!L) layout(); const q = items.find(v => v.g.name === name), r = cv.getBoundingClientRect(); return q ? [r.left + q.x, r.top + q.y] : null; } };
}
// one motif as a small picture for the panel
export function motifIcon(k, size = 30) {
  const c = document.createElement("canvas"), d = Math.min(devicePixelRatio || 1, 2); c.width = c.height = size * d; c.style.width = c.style.height = size + "px"; const x = c.getContext("2d"); x.scale(d, d); x.lineCap = "round"; x.strokeStyle = KANTHA[k]; x.lineWidth = 1.5;
  const rr = rng(7), segs = []; MOTIF[KAN_MOTIF[k]]().forEach(p => stitch(p.map(([a, b]) => [size / 2 + a * size * 0.43, size / 2 + b * size * 0.43]), 2.8, 1.6, rr, segs)); x.beginPath(); segs.forEach(s => { x.moveTo(s[0], s[1]); x.lineTo(s[2], s[3]); }); x.stroke(); return c;
}
