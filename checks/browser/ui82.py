import asyncio
from playwright.async_api import async_playwright
# First run: the card on the setup page, the sample solve it opens, and the three pointers on the result.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1500, "height": 900}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1800)
        flat = lambda s: " ".join(s.split())
        W = pg.locator("[data-welcome]:visible")
        if not await W.count(): bad.append("no first-run card on the setup page")
        await pg.screenshot(path="/tmp/shots/welcome_card.png")
        await W.locator("[data-welcome-open]").click()
        try: await pg.wait_for_function("() => [...document.querySelectorAll('.res-grid button.action-row')].some(e => e.offsetParent !== null)", timeout=60000)
        except Exception: bad.append("the sample did not open as a result: " + flat(await pg.locator("[data-welcome]").inner_text())[-200:] if await pg.locator("[data-welcome]").count() else "the sample did not open")
        await pg.wait_for_timeout(1200); T = pg.locator("[data-tour]")
        titles = []
        for k in range(3):
            if not await T.count(): bad.append(f"pointer {k + 1} is not shown"); break
            titles.append(flat(await T.locator("[data-tour-title]").inner_text())); await pg.wait_for_timeout(500)
            fr = await pg.locator(".tour-frame").bounding_box() if await pg.locator(".tour-frame").count() else None
            card = await T.bounding_box()
            if not fr: bad.append(f"pointer {k + 1} frames nothing")
            elif card and not (card["x"] >= fr["x"] + fr["width"] or card["x"] + card["width"] <= fr["x"] or card["y"] >= fr["y"] + fr["height"] or card["y"] + card["height"] <= fr["y"]) and fr["width"] * fr["height"] < 200000: bad.append(f"pointer {k + 1}'s card covers what it points at")
            await pg.screenshot(path=f"/tmp/shots/welcome_tour{k + 1}.png"); await T.locator("[data-tour-next]").click(); await pg.wait_for_timeout(500)
        print("pointers:", titles)
        if await T.count(): bad.append("the pointers do not close after the last one")
        # the result is a real one: a play can be followed
        await pg.locator(".res-grid button.action-row:visible").first.click(); await pg.wait_for_timeout(1200)
        # not shown again; still reachable from About; the library holds the sample once
        await pg.reload(); await pg.wait_for_timeout(1800)
        if await pg.locator("[data-welcome]:visible").count(): bad.append("the first-run card comes back after it was used")
        await pg.get_by_text("About", exact=True).first.click(); await pg.wait_for_timeout(600); await pg.locator("[data-sample-about]").click()
        try: await pg.locator("[data-tour]").wait_for(timeout=60000)
        except Exception: bad.append("About does not open the sample")
        await pg.locator("[data-tour-skip]").click(); await pg.wait_for_timeout(300)
        if await pg.locator("[data-tour]").count(): bad.append("Skip does not close the pointers")
        await pg.get_by_text("Library", exact=True).first.click(); await pg.wait_for_timeout(900)
        n = await pg.get_by_text("Sample: K 9 7 flop, heads-up, 15 bb, re-raised pot").count(); print("sample entries in the library:", n)
        if n != 1: bad.append(f"the library holds the sample {n} times")
        # "Not now" puts the card away for good
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1500); await pg.locator("[data-welcome-skip]:visible").click(); await pg.reload(); await pg.wait_for_timeout(1500)
        if await pg.locator("[data-welcome]:visible").count(): bad.append("Not now does not keep the card away")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
