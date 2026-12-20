import asyncio, re, sys, time
from playwright.async_api import async_playwright
# The early look on a three-player solve, and its switch in Settings.
# usage: ui90.py [full|stop|off]   full: let it finish by itself; stop: Stop here; off: switched off, the solve opens finished
MODE = sys.argv[1] if len(sys.argv) > 1 else "full"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1600, "height": 950}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear(); localStorage.setItem('lockpick.welcomed', '1')"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        if MODE == "off":
            await pg.get_by_role("button", name="Settings").first.click(); await pg.wait_for_timeout(500)
            sw = pg.locator("[data-early]"); before = await sw.get_attribute("aria-checked"); await sw.click(); await pg.wait_for_timeout(300)
            print("switch:", before, "->", await sw.get_attribute("aria-checked"), "|", flat(await sw.inner_text())[:120])
            if await sw.get_attribute("aria-checked") != "false": bad.append("the switch did not turn off")
            await pg.screenshot(path="/tmp/shots/early_switch.png")
            await pg.keyboard.press("Escape"); await pg.wait_for_timeout(300)
            await pg.reload(); await pg.wait_for_timeout(1500)
            if await pg.evaluate("localStorage.getItem('lockpick.early')") != "off": bad.append("the switch is not kept")
        await pg.get_by_role("button", name="Tournament", exact=True).click(); await pg.get_by_role("button", name="3-handed", exact=True).click(); await pg.wait_for_timeout(400)
        await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Raise, two callers", exact=True).click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Clear", exact=True).click()
        for c in ["K♥", "9♠", "6♦", "4♣"]: await pg.get_by_role("button", name=c, exact=True).click()
        await pg.wait_for_timeout(2500)
        sharp = pg.locator("[data-sharp]"); rows = pg.locator("button.action-row:visible")
        t0 = time.time(); await pg.get_by_role("button", name="Solve this spot").click()
        while time.time() - t0 < 420:
            await pg.wait_for_timeout(250)
            if await rows.count() and not await pg.locator("[role=progressbar]:visible").count() or await sharp.count(): break
        te = time.time() - t0; early = await sharp.count() > 0
        print(f"result on screen after {te:.0f}s; early look: {early}")
        tools = lambda: pg.evaluate("() => [...document.querySelectorAll('[data-toolrow] button')].map(b => b.disabled)")
        if MODE == "off":
            if early: bad.append("an early look opened with the switch off")
            head = flat(await pg.locator("body").inner_text()); print("  tools disabled:", await tools())
        elif not early: bad.append("the three-player result did not open as an early look")
        else:
            print("  banner:", flat(await sharp.inner_text())[:240]); await pg.screenshot(path="/tmp/shots/early3.png")
            d = await tools(); print("  tools disabled:", d)
            if not d or not all(d): bad.append("the tools are not held back during sharpening")
            # walk the first actions to the card picker
            for _ in range(5):
                if not await rows.count() or not await sharp.count(): break
                await rows.first.click(); await pg.wait_for_timeout(700)
            deck = pg.locator("button.deck-btn:visible:not([disabled])")
            if await sharp.count():
                if await deck.count():
                    await deck.first.click(); await pg.wait_for_timeout(700)
                    note = flat(await pg.locator("[data-sharp-note]").first.inner_text()) if await pg.locator("[data-sharp-note]").count() else ""
                    print("  a river card early:", note)
                    if not note: bad.append("a card during sharpening gave no word why it waits")
                else: print("  (did not reach the card picker:", await rows.count(), "rows)")
                await pg.screenshot(path="/tmp/shots/early3_walk.png")
            t1 = time.time()
            if MODE == "stop" and await sharp.count(): await sharp.get_by_role("button", name="Stop here").click()
            while await sharp.count() and time.time() - t1 < 420: await pg.wait_for_timeout(400)
            td = time.time() - t1
            if await sharp.count(): bad.append("the sharpening did not end")
            await pg.wait_for_timeout(1200)
            body = flat(await pg.locator("body").inner_text()); acc = re.search(r"±\s*([\d.]+)%", body)
            print(f"{'stopped' if MODE == 'stop' else 'sharpened'} {td:.0f}s after the walk (early at {te:.0f}s); accuracy shown: {acc.group(0) if acc else '?'}")
            d = await tools(); print("  tools disabled after:", d)
            if any(d[-2:]): bad.append("the tools stayed off after the sharpening")
            if MODE == "full" and (not acc or float(acc.group(1)) > 0.3): bad.append("the page does not show the target accuracy after sharpening")
            if await deck.count():
                await deck.first.click(); await pg.wait_for_timeout(1500); print("  after a river card:", await rows.count(), "action rows")
                if not await rows.count(): bad.append("a card did not open after the sharpening")
            await pg.screenshot(path="/tmp/shots/early3_done.png")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
