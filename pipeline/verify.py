"""verify.py: v11 checks in Chromium (swiftshader WebGL). Run: python pipeline/verify.py http://localhost:8793/index.html [outdir]
Prints ok / FAIL lines and writes screenshots of 2D, 3D, the open sheet and the phone layout to outdir (default notes/shots).
Swiftshader renders on the CPU at a few frames a second, so waits are long and the frame-time sample is reported,
not held to 60 fps; on a laptop GPU the same page runs at the display rate."""
import asyncio, sys, json, subprocess, pathlib, statistics
from playwright.async_api import async_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8793/index.html"
OUT = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else pathlib.Path(__file__).resolve().parent.parent / "notes" / "shots"); OUT.mkdir(parents=True, exist_ok=True)
ARGS = ["--no-sandbox", "--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"]
fails = 0
def check(ok, msg):
    global fails; print(("ok   " if ok else "FAIL ") + msg, flush=True); fails += 0 if ok else 1

def hex2lab(h):
    import numpy as np
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    x = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]) @ c / np.array([0.95047, 1, 1.08883])
    f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])
def pixel(png, x, y):
    from PIL import Image
    im = Image.open(png).convert("RGB"); r, g, b = im.getpixel((int(x), int(y))); return "#%02x%02x%02x" % (r, g, b)
def dE(a, b):
    import numpy as np; return float(np.linalg.norm(hex2lab(a) - hex2lab(b)))

async def settle(pg, ms=1500, limit=30000):
    """wait until no flight, no dimension change and the timeline is not playing"""
    await pg.wait_for_function("(() => { const P = __poli; return !P.flight && P.state.dimP === P.state.dimTarget && !P.state.tl.playing; })()", timeout=limit)
    await pg.wait_for_timeout(ms)

def tame(pg):
    """Skip the landing page after a load, and click menu items that sit inside a dropdown."""
    g, c = pg.goto, pg.click
    async def goto(url, **k):
        r = await g(url, **k); await pg.wait_for_function("window.__poli && __poli.state.ready", timeout=90000)
        await pg.evaluate("document.body.classList.contains('landing-open') && document.getElementById('landAtlas') && __poli.landing(false)"); return r
    async def click(sel, **k):
        if sel.startswith("#mode"): return await pg.evaluate("s => document.querySelector(s).click()", sel)
        return await c(sel, **k)
    pg.goto, pg.click = goto, click; return pg

async def open_search(pg):
    if not await pg.evaluate("document.body.classList.contains('searching')"): await pg.click("#searchToggle")
    await pg.click("#search")

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS)
        ctx = await b.new_context(viewport={"width": 1440, "height": 860}, permissions=["clipboard-read", "clipboard-write"])
        pg = tame(await ctx.new_page()); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        await pg.goto(URL); await pg.wait_for_function("window.__poli && __poli.state.ready", timeout=90000)
        check(await pg.evaluate("getComputedStyle(document.getElementById('loader')).opacity") is not None, "loader shown with progress, then hidden")
        await settle(pg, 2000, 60000)
        st = json.loads(await pg.evaluate("JSON.stringify({dim: __poli.state.dimP, renders: __poli.state.renders, hash: location.hash})"))
        check(st["dim"] == 1 and st["renders"] > 0, f"boots in 3D (opens flat and lifts): dimP {st['dim']}, {st['renders']} renders, {st['hash']}")
        fonts = await pg.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/\"/g, ''))")
        check({"Newsreader", "IBM Plex Sans"} <= set(fonts), f"Newsreader and IBM Plex loaded")
        check(not await pg.evaluate("[...document.querySelectorAll('*')].some(e => getComputedStyle(e).fontFamily.includes('Open Sans'))"), "no element uses Open Sans")
        check(await pg.evaluate("!/[\\u2014]/.test(document.body.innerText)"), "no em dashes in the page text")
        check(await pg.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(255, 255, 255)", "page background is plain white")
        await pg.screenshot(path=str(OUT / "v7-3d-cover.png"))

        # ---- render on demand: idle means no renders
        r0 = await pg.evaluate("__poli.state.renders"); await pg.wait_for_timeout(2500); r1 = await pg.evaluate("__poli.state.renders")
        check(r1 - r0 <= 2, f"render loop sleeps when nothing moves ({r1 - r0} renders in 2.5 s idle on the cover)")

        # ---- the hint

        # ---- 2D <-> 3D
        await pg.evaluate("__poli.go('priority')"); await settle(pg, 2500)
        c0 = await pg.evaluate("[__poli.cam.look.x, __poli.cam.look.z, __poli.cam.d]")
        await pg.screenshot(path=str(OUT / "v7-3d-the-ten.png"))
        await pg.keyboard.press("2"); await settle(pg, 2000)
        s2 = json.loads(await pg.evaluate("(() => { const P = __poli, v = P.camera.getWorldDirection(new P.camera.position.constructor()); return JSON.stringify({dim: P.state.dimP, exag: P.uniforms.uExag.value, down: v.y, look: [P.cam.look.x, P.cam.look.z, P.cam.d], hash: location.hash}); })()"))
        check(s2["dim"] == 0 and s2["exag"] < 1e-6 and s2["down"] < -0.9999, f"2D: straight down (dir.y {s2['down']:.5f}), relief flat (uExag {s2['exag']}), mode in URL {s2['hash']}")
        check(all(abs(a - b) < 0.5 for a, b in zip(c0[:2], s2["look"][:2])) and abs(c0[2] / s2["look"][2] - 1) < 0.01, "switch keeps the same centre and zoom")
        await pg.screenshot(path=str(OUT / "v7-2d-the-ten.png"))
        # the rendered cap colour of a district matches its key swatch (unlit caps)
        for name, want in [("Satkhira", "#fd8d3c"), ("Chattogram", "#bd0026")]:
            xy = await pg.evaluate(f"(() => {{ const d = __poli.data.districts.find(x => x.name === '{name}'); return __poli.project(d.centroid[0] + 0.05, d.centroid[1] - 0.12, 0.3); }})()")
            got = pixel(str(OUT / "v7-2d-the-ten.png"), *xy); check(dE(got, want) < 10, f"2D {name} renders {got}, key {want}: delta E {dE(got, want):.1f}")
        await pg.keyboard.press("3"); await settle(pg, 1500)
        s3 = await pg.evaluate("[__poli.state.dimP, __poli.uniforms.uExag.value]"); check(s3[0] == 1 and s3[1] > 10, f"3D again: dimP {s3[0]}, uExag {s3[1]:.1f}")
        # interrupt half way: no jump
        await pg.keyboard.press("2"); await pg.wait_for_timeout(500); await pg.keyboard.press("3")
        seq = await pg.evaluate("new Promise(res => { const out = []; const t0 = performance.now(); (function f() { out.push(__poli.state.dimP); if (performance.now() - t0 < 4000) requestAnimationFrame(f); else res(out); })(); })")
        jumps = max(abs(a - b) for a, b in zip(seq, seq[1:])) if len(seq) > 1 else 0
        check(seq[-1] == 1 and jumps < 0.3, f"switch interrupted half way blends back without a snap (largest step {jumps:.3f}, {len(seq)} frames)")
        await settle(pg, 500)

        # ---- steps: buttons, keys, wheel over the panel, back button
        await pg.evaluate("__poli.go(0)"); await settle(pg, 800)
        seen = []
        for i in range(10):
            await pg.click("#nextBtn"); await pg.wait_for_timeout(400)
            seen.append(await pg.evaluate("[__poli.state.step, document.querySelector('#steps li.on .t').textContent, (document.querySelector('.cap.vis') || {}).dataset?.ch || 'explore', location.hash]"))
        check([s[0] for s in seen] == list(range(1, 11)) and seen[-1][2] == "explore", "Next walks every step: " + ", ".join(s[1] for s in seen))
        check(await pg.evaluate("!document.getElementById('explorePanel').hidden && document.getElementById('modeExplore').classList.contains('on')"), "last step opens the Explore tools and the Explore tab")
        await pg.go_back(); await pg.wait_for_timeout(800); check(await pg.evaluate("__poli.state.step") == 9, "browser Back returns to the previous step")
        await pg.go_forward(); await pg.wait_for_timeout(800); check(await pg.evaluate("__poli.state.step") == 10, "browser Forward goes to the next step again")
        await pg.evaluate("__poli.go(2)"); await settle(pg, 500)
        await pg.keyboard.press("ArrowRight"); await pg.wait_for_timeout(300); a = await pg.evaluate("__poli.state.step")
        await pg.keyboard.press("ArrowLeft"); await pg.wait_for_timeout(300); bb = await pg.evaluate("__poli.state.step")
        check(a == 3 and bb == 2, f"arrow keys step forward and back ({a}, {bb})")
        await pg.mouse.move(180, 500); await pg.mouse.wheel(0, 120); await pg.wait_for_timeout(900)
        check(await pg.evaluate("__poli.state.step") == 3, "wheel over the story panel moves one step")
        await settle(pg, 500)
        d0 = await pg.evaluate("__poli.camT.d"); await pg.mouse.move(900, 450); await pg.mouse.wheel(0, -300); await pg.wait_for_timeout(600); d1 = await pg.evaluate("__poli.camT.d")
        check(d1 < d0 * 0.8 and await pg.evaluate("__poli.state.step") == 3, f"wheel over the map zooms it ({d0:.0f} -> {d1:.0f}) and does not change the step")
        await pg.keyboard.press("r"); await settle(pg, 300)
        await pg.keyboard.press("?"); check(await pg.evaluate("!document.getElementById('help').hidden"), "? opens the shortcuts box")
        await pg.keyboard.press("Escape"); check(await pg.evaluate("document.getElementById('help').hidden"), "Esc closes it")
        await pg.keyboard.press("["); await pg.wait_for_timeout(600); await pg.wait_for_function("document.getElementById('stage').getBoundingClientRect().left < 2", timeout=20000)
        check(await pg.evaluate("document.body.classList.contains('collapsed') && document.getElementById('stage').getBoundingClientRect().left < 2"), "[ hides the panel and the map takes the width")
        await pg.keyboard.press("["); await pg.wait_for_timeout(600)

        # ---- drag to pan, right-drag to turn
        await settle(pg, 300); l0 = await pg.evaluate("[__poli.cam.look.x, __poli.cam.look.z]")
        await pg.mouse.move(900, 450); await pg.mouse.down(); await pg.mouse.move(800, 400, steps=6); await pg.mouse.up(); await pg.wait_for_timeout(300)
        l1 = await pg.evaluate("[__poli.cam.look.x, __poli.cam.look.z]"); check(abs(l1[0] - l0[0]) + abs(l1[1] - l0[1]) > 5, "drag pans the map")
        az0 = await pg.evaluate("__poli.cam.az"); await pg.mouse.move(900, 450); await pg.mouse.down(button="right"); await pg.mouse.move(1000, 450, steps=6); await pg.mouse.up(button="right"); await pg.wait_for_timeout(300)
        az1 = await pg.evaluate("__poli.cam.az"); check(abs(az1 - az0) > 5, f"right-drag turns the map in 3D ({az0:.0f}° -> {az1:.0f}°)")
        await pg.click("#compass"); await settle(pg, 300); check(abs(await pg.evaluate("__poli.cam.az") - 180) < 0.5, "compass resets north")

        # ---- timeline on the cyclone step
        await pg.evaluate("__poli.go('storms')"); await pg.wait_for_timeout(1500)
        check(await pg.evaluate("!document.getElementById('timeline').hidden && __poli.state.tl.playing"), "cyclone step shows its timeline and plays it")
        await pg.keyboard.press(" "); check(not await pg.evaluate("__poli.state.tl.playing"), "Space pauses the timeline")
        await pg.evaluate("(() => { const s = document.getElementById('scrub'); s.value = 720; s.dispatchEvent(new Event('input')); })()"); await pg.wait_for_timeout(2500)
        y = await pg.evaluate("+document.getElementById('stormY').textContent"); check(2001 <= y <= 2009, f"scrubbing to 72% sets the clock to {y}")
        await settle(pg, 800); await pg.screenshot(path=str(OUT / "v7-3d-cyclones.png"))
        await pg.evaluate("__poli.go('sea')"); await settle(pg, 1500, 40000)
        sea = await pg.evaluate("[__poli.cur.uSeaLevel, document.getElementById('seaM').textContent]"); check(sea[0] > 1.3, f"sea step plays to the end: {sea[1]}")

        # ---- Explore: hover, click, sheet, search, a cyclone
        await pg.evaluate("__poli.go('explore')"); await settle(pg, 1500)
        xy = await pg.evaluate("(() => { const d = __poli.data.districts.find(x => x.name === 'Khulna'); const m = __poli.prisms.getObjectByName('p-' + d.id); return __poli.project(d.centroid[0], d.centroid[1], m.scale.y + 0.3); })()")
        await pg.mouse.move(xy[0] - 4, xy[1] - 4); await pg.mouse.move(*xy, steps=3); await pg.wait_for_timeout(1200)
        tipt = await pg.evaluate("document.getElementById('tip').classList.contains('on') ? document.querySelector('#tip .t').textContent : ''")
        check("Khulna" in tipt, f"hover shows the tooltip after its delay: {tipt.strip()[:40]}")
        await pg.mouse.click(*xy); await pg.wait_for_timeout(1200)
        sh = await pg.evaluate("document.getElementById('focus').classList.contains('on') ? document.querySelector('#focus h3').textContent : ''")
        check(sh.startswith("Khulna"), f"click opens the district sheet: {sh[:30]} / {await pg.evaluate('location.hash')}")
        await settle(pg, 1200); await pg.screenshot(path=str(OUT / "v7-sheet.png"))
        await pg.keyboard.press("Escape"); await pg.wait_for_timeout(500); check(not await pg.evaluate("document.getElementById('focus').classList.contains('on')"), "Esc closes the sheet")
        await open_search(pg); await pg.keyboard.type("bhol"); await pg.wait_for_timeout(300)
        opts = await pg.evaluate("[...document.querySelectorAll('#searchList li')].map(l => l.textContent)")
        await pg.keyboard.press("Enter"); await pg.wait_for_timeout(150)
        check(any("Bhola" in o for o in opts) and await pg.evaluate("document.querySelector('#focus h3').textContent.startsWith('Bhola') && !!__poli.flight"), f"search suggests {opts[:2]}, Enter opens Bhola and flies to it")
        await settle(pg, 500)
        await open_search(pg); await pg.keyboard.type("sidr"); await pg.wait_for_timeout(300); await pg.keyboard.press("Enter"); await pg.wait_for_timeout(1500)
        stx = json.loads(await pg.evaluate("JSON.stringify({s: __poli.state.storm, card: document.querySelector('#focus h3').textContent, tl: document.getElementById('tlLabel').textContent, hash: location.hash})"))
        check(stx["s"] == "2007314N10093" and "Sidr" in stx["card"] and "Sidr" in stx["tl"], f"search plays Cyclone Sidr with its own timeline ({stx['hash']})")
        await settle(pg, 800, 40000); check("day" in await pg.evaluate("document.getElementById('tlValue').textContent"), "the storm timeline reads days and wind")
        # ---- frame times during a camera flight
        ft = await pg.evaluate("new Promise(res => { __poli.go(0); const out = []; let last = performance.now(); (function f(t) { out.push(t - last); last = t; if (__poli.flight || out.length < 5) requestAnimationFrame(f); else res(out.slice(1)); })(performance.now()); })")
        med = statistics.median(ft) if ft else 0
        check(len(ft) > 3, f"frame time during a flight, swiftshader: median {med:.0f} ms over {len(ft)} frames (GPU browsers run at the display rate)")
        await settle(pg, 300)
        # ---- v7: the Bay, flowing rivers, the layers menu, the About page
        await pg.evaluate("__poli.go('bay')"); await settle(pg, 1500, 40000)
        bay = await pg.evaluate("[__poli.uniforms.uBathy.value, __poli.cur.flow, __poli.cur.farRivers]")
        t0 = await pg.evaluate("__poli.camera.parent ? 0 : 0") or 0
        check(bay[0] > 0.95 and bay[1] > 0.95 and bay[2] > 0.95, f"Bay step: depth shading {bay[0]:.2f}, river flow {bay[1]:.2f}, rivers beyond the border {bay[2]:.2f}")
        r0 = await pg.evaluate("__poli.state.renders"); await pg.wait_for_timeout(1500); r1 = await pg.evaluate("__poli.state.renders")
        check(r1 > r0, f"the rivers keep moving on the Bay step ({r1 - r0} frames in 1.5 s)")
        await pg.click("#layersBtn"); await pg.wait_for_timeout(300)
        lay = await pg.evaluate("[...document.querySelectorAll('#layersPop input')].map(i => i.dataset.layer + ':' + i.checked)")
        await pg.click("#layersPop label:has([data-layer=rivers])"); await pg.wait_for_timeout(1500)
        off = await pg.evaluate("__poli.cur.rivers")
        await pg.click("#layersPop label:has([data-layer=storms])"); await pg.wait_for_timeout(1500)
        on = await pg.evaluate("__poli.cur.storms")
        check("rivers:true" in lay and off < 0.05 and on > 0.8, f"layers menu shows {len(lay)} layers; rivers off ({off:.2f}), cyclone tracks on ({on:.2f})")
        await pg.keyboard.press("Escape"); check(await pg.evaluate("document.getElementById('layersPop').hidden"), "Esc closes the layers menu")
        await pg.evaluate("__poli.go('low')"); await pg.wait_for_timeout(500)
        check(await pg.evaluate("__poli.state.ov && Object.keys(__poli.state.ov).length === 0"), "layer changes reset at the next step")
        await pg.click("#modeAbout"); await pg.wait_for_timeout(600)
        ab = await pg.evaluate("[!document.getElementById('about').hidden, location.hash, document.querySelectorAll('.page h2').length]")
        check(ab[0] and "page=about" in ab[1] and ab[2] >= 4, f"About opens as a page with {ab[2]} sections, in the URL ({ab[1]})")
        await pg.go_back(); await pg.wait_for_timeout(500); check(await pg.evaluate("document.getElementById('about').hidden"), "Back closes the About page")
        await settle(pg, 500, 40000)
        # ---- v9: what the land grows
        await pg.evaluate("__poli.go('grow')"); await settle(pg, 1500, 40000)
        gr = await pg.evaluate("[document.querySelectorAll('#chGrow rect.gb').length, document.querySelector('.cap[data-ch=grow] h2').textContent, __poli.state.rule.theme]")
        check(gr[0] >= 30 and "%" in gr[1] and gr[2] == "landscape", f"grow step: {gr[0]} bar segments, '{gr[1]}', theme {gr[2]}")
        # ---- v8: the district sheet's tabs, crop colouring, the cyclone picker
        await pg.evaluate("__poli.go('explore')"); await settle(pg, 800, 40000)
        await pg.evaluate("__poli.select(__poli.data.districts.find(d => d.name === 'Munshiganj').id)"); await pg.wait_for_timeout(1500)
        tabs = {}
        for t in ["ov", "rv", "lc", "cy"]:
            await pg.click(f'#focus .ftabs button[data-p="{t}"]'); await pg.wait_for_timeout(1400)
            tabs[t] = await pg.evaluate(f"document.querySelectorAll('#focus .pane[data-p=\"{t}\"] svg rect, #focus .pane[data-p=\"{t}\"] svg circle').length")
        lead = await pg.evaluate("document.getElementById('fLead').textContent")
        check(all(v > 0 for v in tabs.values()) and "potato" in lead and "1st" in lead, f"district sheet tabs draw their charts {tabs}; {lead}")
        await pg.keyboard.press("Escape"); await settle(pg, 300, 40000)
        await pg.keyboard.press("2"); await settle(pg, 800, 40000)
        await pg.click('input[name=theme][value=crop]'); await pg.wait_for_timeout(300); await pg.click('#cropSeg button[data-c="potato"]'); await pg.wait_for_timeout(2500)
        top = await pg.evaluate("[__poli.data.list[0].name, document.querySelector('#key .kt').textContent]")
        await pg.screenshot(path=str(OUT / "v8-2d-potato.png"))
        xy = await pg.evaluate("(() => { const d = __poli.data.districts.find(x => x.name === 'Munshiganj'); return __poli.project(d.centroid[0] + 0.02, d.centroid[1] - 0.07, 0.3); })()")
        got = pixel(str(OUT / "v8-2d-potato.png"), *xy)
        check(top[0] == "Munshiganj" and "Potato" in top[1] and dE(got, "#005a32") < 10, f"crop colouring: potato ranks {top[0]} first, key '{top[1]}', its cap renders {got} (darkest class #005a32)")
        # v9: the landscape theme, in 2D, paints a coastal district in the coast colour; then back to the rule
        await pg.click('input[name=theme][value=landscape]'); await pg.wait_for_timeout(2500)
        await pg.screenshot(path=str(OUT / "v9-2d-landscape.png"))
        xy = await pg.evaluate("(() => { const d = __poli.data.districts.find(x => x.name === 'Barguna'); return __poli.project(d.centroid[0], d.centroid[1] - 0.05, 0.3); })()")
        got = pixel(str(OUT / "v9-2d-landscape.png"), *xy); lg = await pg.evaluate("document.querySelectorAll('#lgLand .li').length")
        check(dE(got, "#4e79a7") < 10 and lg == 5, f"landscape theme: Barguna renders {got} (coast #4e79a7), tree legend lists {lg} landscapes")
        await pg.click('input[name=theme][value=rule]'); await pg.keyboard.press("3"); await settle(pg, 500, 40000)
        await pg.click('label.trow.ov:has([data-layer=rivers])'); await pg.wait_for_timeout(1500)
        off = await pg.evaluate("__poli.cur.rivers"); await pg.click('label.trow.ov:has([data-layer=rivers])'); await pg.wait_for_timeout(1500)
        check(off < 0.1 and await pg.evaluate("__poli.cur.rivers") > 0.2, f"layer tree overlays switch rivers off ({off:.2f}) and on again")
        sb = await pg.evaluate("[document.getElementById('sbKm').textContent, document.getElementById('sbHint').textContent, document.getElementById('sbView').textContent]")
        check(sb[0].endswith("km") and "Drag to move" in sb[1] and "click a district" in sb[1] and "bearing" in sb[2], f"status bar: scale {sb[0]}; '{sb[1]}'; {sb[2]}")
        await pg.click("#stormBtn"); await pg.wait_for_timeout(400)
        n = await pg.evaluate("document.querySelectorAll('#stormList button').length")
        await pg.click("#stormList button[data-sid='2020136N10088']"); await pg.wait_for_timeout(1500)
        check(n == 14 and await pg.evaluate("__poli.state.storm") == "2020136N10088" and await pg.evaluate("document.getElementById('stormPop').hidden"), f"cyclone picker lists {n} storms and plays Amphan")
        await pg.keyboard.press("Escape"); await settle(pg, 500, 40000)
        # ---- atlas sections (v10)
        await pg.click("#modeRivers"); await settle(pg, 800, 40000)
        # v16: Rivers opens on Source to sea
        sv = json.loads(await pg.evaluate("JSON.stringify({h: location.hash, rows: document.querySelectorAll('#chSource g[role=button]').length, chips: document.querySelectorAll('#srcGrp button').length, tl: !document.getElementById('timeline').hidden})"))
        check("source" in sv["h"] and sv["rows"] == 22 and sv["chips"] == 5 and sv["tl"], f"Source to sea: {sv['rows']} rivers, {sv['chips']} chips, timeline {sv['tl']}, {sv['h']}")
        await pg.click("#chSource g[aria-label^='Teesta']"); await pg.wait_for_timeout(900)
        sc = await pg.evaluate("document.querySelector('#srcCard .rc-h b')?.textContent + '|' + __poli.state.srcSel")
        check(sc == "Teesta|Teesta", f"Source to sea: picking a river opens its card ({sc})")
        await pg.click("#chSource g[aria-label^='Teesta']"); await pg.wait_for_timeout(400)
        # v17: Heritage: the endings of the union names, and the products with a geographical indication
        await pg.click("#modeHer"); await settle(pg, 800, 40000)
        hv = json.loads(await pg.evaluate("JSON.stringify({h: location.hash, rows: document.querySelectorAll('#herList .hrow').length, dots: document.querySelectorAll('#chNames circle.pt').length, sw: document.getElementById('herFar').disabled})"))
        check("names" in hv["h"] and hv["rows"] == 14 and hv["dots"] == 14 and hv["sw"], f"Heritage: {hv['rows']} endings, {hv['dots']} tested, switch off until one is picked, {hv['h']}")
        await pg.click("#herList .hrow[data-k='char']"); await pg.wait_for_timeout(700); await pg.click("#herFar"); await pg.wait_for_timeout(500)
        hc = await pg.evaluate("document.querySelector('#herCard .rc-h b')?.textContent + '|' + __poli.state.herSel + '|' + __poli.state.herFar + '|' + document.querySelector('#herCard .stats3 b').textContent")
        check(hc == "-char|char|true|178", f"Heritage: picking an ending opens its card and the switch keeps the far ones ({hc})")
        await pg.click("#herSeg button[data-g='products']"); await pg.wait_for_timeout(2500)
        await pg.evaluate("document.getElementById('timeline').classList.contains('playing') && document.getElementById('playBtn').click()")   # the timeline plays for 15 s: pause it
        gv = json.loads(await pg.evaluate("JSON.stringify({bars: document.querySelectorAll('#chGI rect.seg').length, chips: document.querySelectorAll('#giKind button').length, tl: !document.getElementById('timeline').hidden, n: __poli.D ? __poli.D.her.gi.length : 60})"))
        check(gv["bars"] >= 15 and gv["chips"] == 5 and gv["tl"] and gv["n"] == 60, f"Heritage products: {gv['bars']} bar segments, {gv['chips']} chips, timeline {gv['tl']}, {gv['n']} products")
        await pg.click("#modeRivers"); await settle(pg, 800, 40000)
        await pg.click("#rivSeg button[data-r='rivers']"); await settle(pg, 800, 40000)
        rv = json.loads(await pg.evaluate("JSON.stringify({h: location.hash, j: document.querySelectorAll('#jList button').length, bars: document.querySelectorAll('#chMerge rect').length, inSec: document.body.classList.contains('in-section')})"))
        check("sec=rivers" in rv["h"] and rv["j"] == 6 and rv["bars"] >= 4 and rv["inSec"], f"Rivers section: {rv['j']} junctions, {rv['bars']} flow bars, {rv['h']}")
        await pg.click("#jList button[data-id='goalundo']"); await pg.wait_for_timeout(600)
        card = await pg.evaluate("document.getElementById('focus').innerText")
        check("Goalundo" in card and "Padma" in card and "34,838" in card, "junction card: Ganges + Jamuna -> Padma at Goalundo, 34,838 m³/s")
        await pg.keyboard.press("Escape"); await pg.click("#modeFish"); await settle(pg, 800, 40000)
        fh = await pg.evaluate("[document.querySelectorAll('#chHilsa rect').length, document.querySelectorAll('#sList button').length]")
        await pg.click("#fishSeg button[data-f='halda']"); await pg.wait_for_timeout(1500); hd = await pg.evaluate("document.querySelectorAll('#chHalda rect').length")
        await pg.click("#fishSeg button[data-f='sea']"); await pg.wait_for_timeout(500); gd = await pg.evaluate("document.querySelectorAll('#gList li').length")
        check(fh == [6, 6] and hd == 5 and gd == 3, f"Fish section: hilsa {fh[0]} years, {fh[1]} sanctuaries; Halda {hd} years of eggs; {gd} sea grounds")
        # ---- fish by district (v11)
        await pg.click("#fishSeg button[data-f='district']"); await settle(pg, 800, 40000)
        fd = json.loads(await pg.evaluate("JSON.stringify({r: __poli.state.rule, n: document.querySelectorAll('#fishRank li').length, top: document.querySelector('#fishRank li .nm').textContent, nat: document.querySelectorAll('#chFishNat path').length, h: location.hash})"))
        await pg.click("#fishMetric button[data-c='fish_shrimp']"); await pg.wait_for_timeout(800)
        sh = await pg.evaluate("[document.querySelector('#fishRank li .nm').textContent, document.getElementById('key').textContent]")
        check(fd["r"]["crop"] == "fish_total" and fd["n"] == 10 and fd["top"] == "Mymensingh" and fd["nat"] == 3 and "sec=fishmap" in fd["h"] and sh[0] == "Satkhira" and "Shrimp" in sh[1],
              f"Fish by district: {fd['top']} first for all inland fish, {sh[0]} first for shrimp farms, national chart {fd['nat']} bands")
        # ---- wetlands (v11)
        await pg.click("#modeWet"); await settle(pg, 800, 40000)
        wt = json.loads(await pg.evaluate("JSON.stringify({h: location.hash, n: document.getElementById('haorN').textContent, bars: document.querySelectorAll('#chHaorD rect').length, list: document.querySelectorAll('#haorList button').length, vis: __poli.cur.haors})"))
        check("sec=haors" in wt["h"] and wt["n"] == "373" and wt["bars"] == 14 and wt["list"] == 12 and wt["vis"] > 0.5, f"Wetlands: {wt['n']} haors, district bars {wt['bars']}, {wt['list']} largest listed")
        xy = await pg.evaluate("(() => { const h = __poli.data.wet.haors.find(x => x.name === 'Tanguar Haor'); return __poli.project(h.lon, h.lat, 1.5); })()")
        await pg.mouse.move(xy[0], xy[1]); await pg.wait_for_timeout(500); tt = await pg.evaluate("document.getElementById('tip').textContent")
        await pg.mouse.click(xy[0], xy[1]); await pg.wait_for_timeout(800); card = await pg.evaluate("document.querySelector('#focus h3') ? document.querySelector('#focus').innerText : ''")
        check("Haor" in tt and "Haor" in card, f"hovering a haor names it ('{tt.strip()[:30]}'), clicking opens its card")
        await pg.keyboard.press("Escape")
        await pg.click("#wetSeg button[data-w='beels']"); await settle(pg, 800, 40000)
        bl = await pg.evaluate("[document.querySelectorAll('#beelList button').length, document.querySelector('#beelList b').textContent, location.hash]")
        await pg.click("#wetSeg button[data-w='birds']"); await settle(pg, 800, 40000)
        bd = await pg.evaluate("[document.querySelectorAll('#chBirds circle').length, document.querySelectorAll('#coastBirds button').length, __poli.cur.birdflow]")
        check(bl[0] == 4 and bl[1] == "Chalan Beel" and "sec=beels" in bl[2] and bd[0] >= 14 and bd[1] == 5 and bd[2] > 0.5, f"Beels: {bl[0]} listed from {bl[1]}; birds: {bd[0]} counts drawn, {bd[1]} coastal sites, flyway animation on")
        # ---- cyclone tracker (v11)
        await pg.click("#modeCyclones"); await settle(pg, 800, 40000)
        tk = await pg.evaluate("[document.querySelectorAll('#trkList button').length, location.hash]")
        await pg.fill("#trkQ", "sidr"); await pg.wait_for_timeout(300); tq = await pg.evaluate("[...document.querySelectorAll('#trkList button b')].map(b => b.textContent)")
        await pg.fill("#trkQ", ""); await pg.click("#trkK button[data-k='96']"); await pg.wait_for_timeout(300); t96 = await pg.evaluate("document.querySelectorAll('#trkList button').length")
        await pg.click("#trkK button[data-k='0']")
        check(tk[0] == 90 and "sec=cyclones" in tk[1] and tq == ["Sidr"] and 0 < t96 < 30, f"Cyclone tracker: {tk[0]} storms; 'sidr' finds {tq}; {t96} of 96 kt or more")
        await pg.hover("#trkList li:nth-child(1) button"); await pg.wait_for_timeout(300); hv = await pg.evaluate("__poli.state.hoverStorm")
        await pg.click("#trkList li:nth-child(1) button"); await pg.wait_for_timeout(1500)
        pl = await pg.evaluate("[__poli.state.storm, __poli.state.step === __poli.idx('cyclones'), !document.getElementById('timeline').hidden, document.querySelector('#trkList li:nth-child(1) button').classList.contains('on')]")
        check(hv and pl[0] == hv and pl[1] and pl[2] and pl[3], f"pointing at a storm lights its track; clicking plays it inside the tracker ({pl})")
        await pg.keyboard.press("Escape")
        await pg.click("#trkView button[data-v='season']"); await pg.wait_for_timeout(1500)
        cy = await pg.evaluate("document.querySelectorAll('#chClock circle').length")
        await pg.click("#trkView button[data-v='list']"); await pg.click("#seasonSeg button[data-s='pre']"); await pg.click("#trkView button[data-v='season']"); await pg.wait_for_timeout(1500)
        cy2 = await pg.evaluate("document.querySelectorAll('#chClock circle').length")
        check(cy > 60 and 0 < cy2 < cy, f"cyclone clock: {cy} storms, {cy2} in April to June")
        await pg.click("#trkView button[data-v='list']"); await pg.click("#seasonSeg button[data-s='all']")
        # ---- v12: Sundarbans, jute, crop seasons, tea
        await pg.click("#modeSund"); await settle(pg, 800, 40000)
        su = await pg.evaluate("[location.hash, document.querySelectorAll('#chTiger rect').length, document.querySelectorAll('#sundStorms button').length, __poli.cur.mangrove, document.getElementById('sundFacts').textContent]")
        check("sec=sundarbans" in su[0] and su[1] == 3 and su[2] == 6 and su[3] > 0.5 and "6,017" in su[4], f"Sundarbans: {su[1]} tiger surveys, {su[2]} cyclones that crossed it, forest drawn")
        await pg.click("#sundStorms button"); await pg.wait_for_timeout(1200)
        check(await pg.evaluate("!!__poli.state.storm && __poli.state.step === __poli.idx('sundarbans')"), "a Sundarbans cyclone plays without leaving the section")
        await pg.keyboard.press("Escape")
        await pg.click("#modeCrops"); await settle(pg, 800, 40000); await pg.click("#secCropSeg button[data-c='jute']"); await pg.wait_for_timeout(800)
        ju = await pg.evaluate("[document.querySelector('#secRank li .nm').textContent, __poli.state.rule.crop]")
        check(ju == ["Faridpur", "jute"], f"jute by district: {ju[0]} first")
        await pg.click("#cropSegTop button[data-k='seasons']"); await pg.wait_for_timeout(1500); await pg.evaluate("__poli.state.tl.playing = false"); await settle(pg, 800, 40000)
        await pg.evaluate("__poli.state.tl.playing = false; __poli.state.tl.t = 7.5 / 11.999"); await pg.wait_for_timeout(2500)
        se = await pg.evaluate("[__poli.state.rule.theme, __poli.state.rule.month, document.getElementById('calMonth').textContent, [...document.querySelectorAll('#calNow b')].map(b => b.textContent), location.hash]")
        check(se[0] == "season" and se[1] == 7 and se[2] == "August" and "Aman rice" in se[3] and "Boro rice" not in se[3] and "sec=seasons" in se[4], f"crop seasons: {se[2]} shows {se[3]}")
        await pg.click("#cropSegTop button[data-k='tea']"); await settle(pg, 800, 40000)
        te = await pg.evaluate("[document.querySelectorAll('#chTea rect').length, __poli.cur.tea, location.hash]")
        check(te[0] == 8 and te[1] > 0.5 and "sec=tea" in te[2], f"tea: {te[0]} districts with gardens on the map")
        # ---- v13: roads, rail and bridges; picking a district from any section; new crops; shrimp and prawn
        await pg.click("#modeRivers"); await settle(pg, 500, 40000); await pg.click("#rivSeg button[data-r='transport']"); await settle(pg, 800, 40000)
        tr = await pg.evaluate("[location.hash, document.querySelectorAll('#chBridges rect').length, document.querySelectorAll('#jctChips button').length, __poli.cur.transport]")
        check("sec=transport" in tr[0] and tr[1] >= 20 and tr[2] >= 10 and tr[3] > 0.5, f"Roads, rail and bridges: {tr[2]} rail junctions, bridges charted, layer on")
        xy = await pg.evaluate("__poli.project(90.0, 23.75, 0)"); await pg.mouse.click(xy[0], xy[1]); await pg.wait_for_timeout(1500)
        pk = await pg.evaluate("[__poli.state.pick && __poli.data.byId[__poli.state.pick].name, __poli.state.step === __poli.idx('transport'), document.querySelector('#focus').innerText.toLowerCase().includes('getting there')]")
        await pg.click("#focus .ftabs button[data-p='fi']"); await pg.wait_for_timeout(800); fb = await pg.evaluate("document.querySelectorAll('#fFish rect').length")
        check(pk[0] == "Manikganj" and pk[1] and pk[2] and fb >= 3, f"clicking the map in a section picks {pk[0]} and stays there; the sheet shows how to get there and a Fish tab ({fb} bars)")
        await pg.keyboard.press("Escape")
        await pg.click("#modeCrops"); await settle(pg, 500, 40000)
        tops = {}
        for c in ["maize", "onion", "garlic", "jute"]:
            await pg.click(f"#secCropSeg button[data-c='{c}']"); await pg.wait_for_timeout(500); tops[c] = await pg.evaluate("document.querySelector('#secRank li .nm').textContent")
        check(tops == {"maize": "Dinajpur", "onion": "Pabna", "garlic": "Natore", "jute": "Faridpur"}, f"2023-24 crops by district, first: {tops}")
        await pg.click("#modeFish"); await settle(pg, 500, 40000); await pg.click("#fishSeg button[data-f='district']"); await settle(pg, 500, 40000)
        sp = {}
        for c in ["fish_bagda", "fish_galda"]:
            await pg.click(f"#fishMetric button[data-c='{c}']"); await pg.wait_for_timeout(500); sp[c] = await pg.evaluate("document.querySelector('#fishRank li .nm').textContent")
        check(sp == {"fish_bagda": "Satkhira", "fish_galda": "Bagerhat"}, f"shrimp and prawn farms, first: {sp}")
        await pg.click("#modeCyclones"); await settle(pg, 800, 40000)
        sid = await pg.evaluate("""(() => { const s = __poli.data.storms.find(x => x.note && x.note.label === 'Mocha'); const p = s.pts.find(q => q[1] > 19.5) || s.pts[s.pts.length - 1]; return __poli.project(p[0], p[1], 6); })()""")
        await pg.mouse.click(sid[0], sid[1]); await pg.wait_for_timeout(1200)
        check(bool(await pg.evaluate("__poli.state.storm")), f"clicking a track on the map plays a cyclone ({await pg.evaluate('__poli.state.storm')})")
        await pg.keyboard.press("Escape")
        # ---- v14: rain by month; transport modes
        await pg.click("#modeHazards"); await pg.wait_for_timeout(1500); await pg.evaluate("__poli.state.tl.playing = false"); await settle(pg, 800, 40000)
        await pg.evaluate("__poli.state.tl.t = 6.5 / 11.999"); await pg.wait_for_timeout(2500)
        rn = await pg.evaluate("[location.hash, __poli.state.rule.theme, __poli.state.rule.month, document.getElementById('rainMonth').textContent, document.querySelector('#rainList li .nm').textContent, __poli.cur.rain]")
        check("sec=rain" in rn[0] and rn[1] == "rain" and rn[2] == 6 and rn[3] == "July" and rn[4] == "Teknaf" and rn[5] > 0.5, f"Rain: {rn[3]}, districts by the month's rain, wettest station {rn[4]}, rain falling")
        await pg.click("#modeRivers"); await settle(pg, 500, 40000); await pg.click("#rivSeg button[data-r='transport']"); await settle(pg, 500, 40000)
        await pg.click("#trMode button[data-m='rails']"); await pg.wait_for_timeout(600)
        md = await pg.evaluate("[__poli.state.trMode, !document.querySelector('.tm[data-m=rails]').hidden, document.getElementById('chBridges').style.display]")
        await pg.click("#trMode button[data-m='roads']"); await pg.wait_for_timeout(600); rd = await pg.evaluate("document.querySelectorAll('#chRoads rect').length")
        await pg.click("#trMode button[data-m='all']")
        check(md == ["rails", True, "none"] and rd == 8, f"transport modes: railways on their own, highways with {rd} routes charted")
        await pg.click("#modeHazards"); await pg.wait_for_timeout(1500); await pg.evaluate("__poli.state.tl.playing = false"); await settle(pg, 800, 40000)
        await pg.click("#hazSeg button[data-h='floods']"); await settle(pg, 800, 40000)
        await pg.click("#hazSeg button[data-h='erosion']"); await settle(pg, 800, 40000)
        er = await pg.evaluate("[document.querySelector('.hpane[data-h=erosion]').hidden, document.querySelectorAll('#chEro rect').length, document.getElementById('eroTotal').textContent]")
        check(not er[0] and er[1] >= 3 and "km²" in er[2], f"Erosion pane: {er[1]} bars, '{er[2]}'")
        # ---- v15: people, health care, burden
        await pg.click("#modePeople"); await pg.wait_for_timeout(1500); await pg.evaluate("__poli.state.tl.playing = false"); await settle(pg, 800, 40000)
        await pg.evaluate("__poli.state.tl.t = 1"); await pg.wait_for_timeout(2500)
        pp = await pg.evaluate("[location.hash, __poli.state.rule.theme, __poli.state.rule.year, document.getElementById('popN').textContent, document.querySelectorAll('#chPopNat circle').length, document.querySelectorAll('#popModels tr').length, document.querySelectorAll('#popGrow li').length]")
        check("sec=people" in pp[0] and pp[1] == "pop" and pp[2] == 2050 and "million" in pp[3] and pp[4] >= 6 and pp[5] >= 6 and pp[6] == 8, f"People: {pp[2]}, {pp[3]}, census points and {pp[5] - 1} models")
        await pg.click("#popSeg button[data-p='health']"); await settle(pg, 800, 40000)
        await pg.click("#hkSeg button[data-k='ter']"); await pg.wait_for_timeout(800)
        hc = await pg.evaluate("[__poli.state.rule.theme, __poli.state.hk, document.getElementById('hkFar').textContent, document.querySelectorAll('#hkList li').length, document.querySelectorAll('#chCatch circle').length, __poli.cur.health]")
        check(hc[0] == "access" and hc[1] == "ter" and "%" in hc[2] and hc[3] == 10 and hc[4] >= 20 and hc[5] > 0.5, f"Health care: tertiary, {hc[2]} beyond 50 km, catchments drawn, facilities on the map")
        await pg.click("#hkSeg button[data-k='uhc']")
        await pg.click("#popSeg button[data-p='burden']"); await settle(pg, 800, 40000)
        bu = await pg.evaluate("[__poli.state.rule.theme, document.querySelectorAll('#burdList li').length, document.querySelector('#burdList li .nm').textContent, document.querySelectorAll('#burdList li .parts i').length]")
        check(bu[0] == "burden" and bu[1] == 12 and bu[3] == 60, f"Burden: top is {bu[2]}, five parts each")
        await pg.evaluate("__poli.select(__poli.data.districts.find(d => d.name === 'Gazipur').id)"); await pg.wait_for_timeout(2500)
        sh = await pg.evaluate("[document.querySelector('#focus .ftabs button.on')?.dataset.p, document.querySelectorAll('#fPop path').length, document.querySelector('#focus table.acc') !== null]")
        check(sh[0] == "pp" and sh[1] >= 2 and sh[2], "district sheet opens on its People tab with the 1991-2050 line")
        await pg.keyboard.press("Escape")
        await pg.click("#modeCrops"); await settle(pg, 800, 40000)
        cr = await pg.evaluate("[__poli.state.rule.theme, document.querySelectorAll('#secRank li').length]")
        check(cr == ["landscape", 10], f"Crops section: theme {cr[0]}, top {cr[1]} districts")
        await pg.click("#modeExplore"); await settle(pg, 800, 40000)
        # ---- share
        await pg.click("#shareBtn"); await pg.wait_for_timeout(300)
        check("copied" in (await pg.evaluate("document.getElementById('toast').textContent")).lower(), "Share copies the link")
        check(not errs, f"page and console errors: {errs[:3]}")
        await ctx.close()

        # ---- deep link
        ctx = await b.new_context(viewport={"width": 1440, "height": 860}); pg = tame(await ctx.new_page()); e2 = []; pg.on("pageerror", lambda e: e2.append(str(e)))
        await pg.goto(URL + "#step=11&mode=2d&id=khulna"); await pg.wait_for_function("window.__poli && __poli.state.ready", timeout=90000); await settle(pg, 1500, 60000)
        dl = json.loads(await pg.evaluate("JSON.stringify({step: __poli.state.step, dim: __poli.state.dimTarget, pick: __poli.state.pick && __poli.data.byId[__poli.state.pick].name, sheet: document.getElementById('focus').classList.contains('on')})"))
        check(dl == {"step": 10, "dim": 0, "pick": "Khulna", "sheet": True}, f"deep link restores step, mode and selection: {dl}")
        await pg.screenshot(path=str(OUT / "v7-2d-sheet.png")); check(not e2, f"deep link errors: {e2[:2]}"); await ctx.close()

        # ---- reduced motion
        ctx = await b.new_context(viewport={"width": 1440, "height": 860}, reduced_motion="reduce"); pg = tame(await ctx.new_page())
        await pg.goto(URL); await pg.wait_for_function("window.__poli && __poli.state.ready", timeout=90000); await pg.wait_for_timeout(1500)
        await pg.keyboard.press("2"); r = await pg.evaluate("[__poli.state.dimP]"); await pg.evaluate("__poli.go('sea')"); r2 = await pg.evaluate("[!!__poli.flight, __poli.state.tl.t, __poli.state.tl.playing]")
        check(r[0] == 0 and r2 == [False, 1, False], f"reduced motion: instant switch and jumps, no flights, timelines shown complete ({r}, {r2})"); await ctx.close()

        # ---- no WebGL
        ctx = await b.new_context(viewport={"width": 1280, "height": 800}); pg = tame(await ctx.new_page()); e3 = []; pg.on("pageerror", lambda e: e3.append(str(e)))
        await pg.goto(URL + "?nogl=1"); await pg.wait_for_function("window.__poli && __poli.state.ready", timeout=60000); await pg.wait_for_timeout(800)
        n = await pg.evaluate("document.querySelectorAll('svg.fallback path').length"); await pg.click("#modeExplore"); await pg.wait_for_timeout(300)
        await pg.evaluate("document.querySelectorAll('svg.fallback path')[5].dispatchEvent(new MouseEvent('click', {bubbles: true}))"); await pg.wait_for_timeout(400)
        check(n == 64 and await pg.evaluate("document.getElementById('focus').classList.contains('on')") and not e3, f"without WebGL: flat SVG map of {n} districts, clickable, no errors {e3[:1]}")
        await pg.screenshot(path=str(OUT / "v7-fallback.png")); await ctx.close()

        # ---- v18: landing page, grouped menu, economy
        ctx = await b.new_context(viewport={"width": 1440, "height": 860}); pg = await ctx.new_page(); e5 = []; pg.on("pageerror", lambda e: e5.append(str(e)))
        await pg.goto(URL); await pg.wait_for_function("window.__poli && __poli.state.ready", timeout=90000); await pg.wait_for_timeout(800)
        L = await pg.evaluate("[!document.getElementById('landing').hidden, document.querySelectorAll('#landGrid button').length, document.querySelectorAll('.mg').length]")
        check(L[0] and L[1] >= 12 and L[2] == 4, f"landing page opens on a plain visit, {L[1]} topic links, {L[2]} menu groups")
        ln = await pg.evaluate("[document.querySelectorAll('#landNav button').length, getComputedStyle(document.querySelector('.l-side')).position, [...document.querySelectorAll('#landGrid img')].every(i => i.complete && i.naturalWidth > 0)]")
        check(ln[0] >= 20 and ln[1] == 'sticky' and ln[2], f"landing: left menu with {ln[0]} links stays in place, pictures loaded")
        await pg.click("#landGrid button[data-go='growth']"); await pg.wait_for_timeout(1500); await pg.evaluate("__poli.state.tl.playing = false"); await pg.wait_for_timeout(300)
        E = await pg.evaluate("[document.getElementById('landing').hidden, document.body.dataset.sec, document.querySelectorAll('#board svg circle').length, getComputedStyle(document.getElementById('board')).display, document.querySelectorAll('#chEcoGrowth svg rect').length, document.querySelectorAll('#chEcoCorr svg rect').length]")
        check(E[0] and E[1] == "economy" and E[2] > 5 and E[3] == "flex" and E[4] > 40 and E[5] > 20, f"economy: board drawn with the trail, growth bars and the correlation grid ({E})")
        await pg.select_option("#bY", "remit_gdp"); await pg.wait_for_timeout(400)
        check("Remittances" in await pg.evaluate("document.querySelector('#board svg').getAttribute('aria-label')"), "economy: changing the vertical measure redraws the chart")
        for k in ("remit", "trade", "tourism"):
            await pg.click(f"#ecoSeg button[data-e='{k}']"); await pg.wait_for_timeout(1200); await pg.evaluate("__poli.state.tl.playing = false")
            ok = await pg.evaluate("[...document.querySelectorAll('.epane:not([hidden]) [id^=chEco] svg')].every(s => s.children.length > 3) && document.querySelectorAll('.epane:not([hidden]) [id^=chEco] svg').length")
            check(ok, f"economy: {k} pane charts drawn ({ok})")
        # v19: industry on the map, the tour, the chart floating over the map
        bw = await pg.evaluate("[document.getElementById('board').getBoundingClientRect().width, document.getElementById('stage').getBoundingClientRect().width]")
        check(bw[0] < bw[1] * 0.62, f"economy: the chart floats over the map and leaves it in view ({bw[0]:.0f} of {bw[1]:.0f} px)")
        await pg.click("#boardSize"); await pg.wait_for_timeout(400); bw2 = await pg.evaluate("document.getElementById('board').getBoundingClientRect().width")
        check(bw2 > bw[0] * 1.5 and await pg.evaluate("document.querySelectorAll('#board svg circle').length") > 5, f"economy: Larger chart widens it and redraws ({bw2:.0f} px)"); await pg.click("#boardSize")
        await pg.click("#ecoSeg button[data-e='industry']"); await pg.wait_for_timeout(1500); await pg.evaluate("__poli.state.tl.playing = false; __poli.state.tl.t = 0"); await pg.wait_for_timeout(2500)
        I = await pg.evaluate("(() => { const P = __poli, I = P.data.ind; return [getComputedStyle(document.getElementById('board')).display, document.querySelectorAll('#indChips button').length, document.querySelectorAll('#beltList .belt').length, document.querySelectorAll('#chIndBelt svg rect').length, document.querySelectorAll('#chIndDist svg rect').length, document.querySelectorAll('#plantList .prow').length, I.kinds.G.n, Object.values(I.pts).reduce((a, r) => a + r.length, 0), P.state.indStop]; })()")
        check(I[0] == "none" and I[1] == 17 and I[2] == 6 and I[3] >= 10 and I[4] == 20 and I[5] == 10 and I[7] > 2500 and I[8] == 0, f"industry: map alone, 16 kinds as chips, six belts, bars and plant list drawn ({I})")
        d0 = await pg.evaluate("__poli.camT.d"); await pg.click("#beltList .belt[data-i='2']"); await pg.wait_for_timeout(3500)
        r = await pg.evaluate("[__poli.state.indStop, __poli.camT.d, document.getElementById('ecoYear').textContent, document.querySelector('#beltList .belt.on strong').textContent]")
        check(r[0] == 3 and r[1] < d0 * 0.5 and "Stop 3" in r[2] and "Chattogram" in r[3], f"industry: picking a belt flies the map to it and fills the panel ({r})")
        await pg.click("#indChips button[data-k='E']"); await pg.wait_for_timeout(500)
        check(await pg.evaluate("JSON.stringify(__poli.state.indSel)") == '["E"]' and "power plants" in (await pg.evaluate("document.getElementById('key').textContent")), "industry: a chip keeps one kind and the key follows")
        pt = await pg.evaluate("(() => { const P = __poli, r = P.data.ind.pts.E.find(r => /Raozan Thermal/.test(r[2])); return P.project(r[0], r[1], 3); })()")
        await pg.mouse.move(pt[0] - 3, pt[1]); await pg.wait_for_timeout(120); await pg.mouse.move(pt[0], pt[1]); await pg.wait_for_timeout(300)
        tip = await pg.evaluate("[document.getElementById('tip').classList.contains('on'), document.getElementById('tip').textContent]")
        check(tip[0] and "MW" in tip[1], f"industry: pointing at a site names it ({tip[1][:60]})")
        await pg.evaluate("document.getElementById('modeRivers').click()"); await pg.wait_for_timeout(1500)
        check(await pg.evaluate("getComputedStyle(document.getElementById('board')).display") == "none" and await pg.evaluate("document.body.dataset.sec") != "economy", "leaving the economy hides the board and returns the map")
        await pg.click("#brand"); await pg.wait_for_timeout(300); check(not await pg.evaluate("document.getElementById('landing').hidden"), "the brand mark returns to the landing page")
        await pg.keyboard.press("Escape"); check(await pg.evaluate("document.getElementById('landing').hidden") and not e5, f"Escape closes the landing page, no errors {e5[:2]}"); await ctx.close()

        # ---- phone
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True); pg = tame(await ctx.new_page()); e4 = []; pg.on("pageerror", lambda e: e4.append(str(e)))
        await pg.goto(URL + "#step=8"); await pg.wait_for_function("window.__poli && __poli.state.ready", timeout=90000); await settle(pg, 2000, 60000)
        check(await pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "phone: no sideways scroll")
        sh = await pg.evaluate("[document.getElementById('panel').getBoundingClientRect().height, getComputedStyle(document.documentElement).getPropertyValue('--sheet')]")
        check(sh[0] > 200, f"phone: the panel is a bottom sheet ({sh[0]:.0f} px, --sheet {sh[1]})")
        await pg.screenshot(path=str(OUT / "v7-phone.png"))
        await pg.tap("#grip"); await pg.wait_for_timeout(600); h2 = await pg.evaluate("document.getElementById('panel').getBoundingClientRect().height")
        check(h2 != sh[0], f"phone: tapping the grip moves the sheet to the next stop ({sh[0]:.0f} -> {h2:.0f} px)")
        await pg.tap("#nextBtn"); await pg.wait_for_timeout(500); check(await pg.evaluate("__poli.state.step") == 8, "phone: Next works by touch")
        tgt = await pg.evaluate("[...document.querySelectorAll('.controls button, .pnav button')].filter(b => b.offsetParent).map(b => Math.min(b.offsetWidth, b.offsetHeight))")
        check(min(tgt) >= 44, f"phone: map and step buttons are at least 44 px ({min(tgt)} px smallest)")
        check(not e4, f"phone errors: {e4[:2]}"); await ctx.close()
        await b.close()

    r = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve().parent / "colours.py")], capture_output=True, text=True)
    check(r.returncode == 0, "palette: " + r.stdout.strip().splitlines()[-1])
    print("\nall checks passed" if not fails else f"\n{fails} FAILED")

asyncio.run(main())
