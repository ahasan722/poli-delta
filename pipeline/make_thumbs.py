# Pictures for the front page: each topic as the map draws it, taken from the running site (python -m http.server 8793).
import asyncio, io, pathlib
from PIL import Image
from playwright.async_api import async_playwright
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "land"; OUT.mkdir(parents=True, exist_ok=True)
SHOTS = [("rivers", "source", 1), ("cyclones", "cyclones", 1), ("crops", "crops", None), ("cities", "cities", 1), ("industry", "industry", 0), ("names", "names", None)]
HIDE = ".controls,.status,#key,.timeline,#timeline,#board,.tip{display:none!important}"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg = await b.new_page(viewport={"width": 1500, "height": 900}, device_scale_factor=1.5)
        await pg.goto("http://localhost:8793/index.html?nolanding"); await pg.wait_for_function("window.__poli && __poli.state.ready", timeout=90000)
        await pg.add_style_tag(content=HIDE)
        async def grab(name, w, h):
            box = await pg.evaluate("(() => { const r = document.getElementById('stage').getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; })()")
            ratio = w / h; cw = min(box[2], box[3] * ratio); ch = cw / ratio
            png = await pg.screenshot(clip={"x": box[0] + (box[2] - cw) / 2, "y": box[1] + (box[3] - ch) / 2, "width": cw, "height": ch})
            Image.open(io.BytesIO(png)).convert("RGB").resize((w, h), Image.LANCZOS).save(OUT / f"{name}.jpg", quality=82, optimize=True, progressive=True)
            print(name, (OUT / f"{name}.jpg").stat().st_size // 1024, "KB")
        for name, step, t in SHOTS:
            await pg.evaluate("id => __poli.go(id)", step)
            await pg.wait_for_timeout(1200)
            if t is not None: await pg.evaluate("t => { __poli.state.tl.t = t; __poli.state.tl.playing = false; }", t)
            else: await pg.evaluate("__poli.state.tl.playing = false")
            await pg.wait_for_timeout(6000); await grab(name, 720, 450)
            if name == "industry":
                await pg.evaluate("__poli.state.tl.t = 1.02 / 6.999"); await pg.wait_for_timeout(5000); await grab("hero", 1200, 760)
        await b.close()
asyncio.run(main())
