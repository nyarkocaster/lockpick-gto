import asyncio, re
from playwright.async_api import async_playwright
# Three players: a node lock typed in words is read into a group of hands and percentages.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1366, "height": 900}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear(); localStorage.setItem('lockpick.welcomed', '1')"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        await pg.get_by_role("button", name="Raise, two callers").click(); await pg.wait_for_timeout(1200)
        while await pg.locator("button.deck-on").count(): await pg.locator("button.deck-on").first.click(); await pg.wait_for_timeout(100)
        for c in ["K♠", "7♦", "2♣", "9♥", "3♠"]: await pg.get_by_role("button", name=c, exact=True).first.click(); await pg.wait_for_timeout(120)
        await pg.wait_for_timeout(1000)
        await pg.get_by_role("button", name="Solve this spot").click()
        rows = pg.locator("button.action-row:visible")
        for _ in range(80):
            await pg.wait_for_timeout(1000)
            if await rows.count(): break
        await pg.wait_for_timeout(2000)
        stop = pg.get_by_role("button", name="Stop here")
        if await stop.count(): await stop.first.click(); await pg.wait_for_timeout(3000)
        await pg.get_by_text("(node lock)").first.click(); await pg.wait_for_timeout(600)
        T = pg.locator("[data-typedlock]")
        if not await T.count(): bad.append("no box to type a lock in"); await pg.screenshot(path="/tmp/shots/typed3_fail.png"); print("FAILED", bad, errs); return
        box = T.locator("input"); read = T.locator("[data-typedlock-read]")
        pcts = lambda: pg.locator("details", has=pg.locator("[data-typedlock]")).locator('input[type="number"]')
        async def values(): return [int(await pcts().nth(i).input_value() or 0) for i in range(await pcts().count())]
        print("before:", await values(), [flat(await rows.nth(i).inner_text())[:20] for i in range(await rows.count())])
        await box.fill("bets big with two pair or better 80%"); await read.click(); await pg.wait_for_timeout(800)
        says = flat(await pg.locator("[data-typedlock-says]").inner_text()); v = await values(); print("read:", says, v)
        if "80% of the time bet the largest size" not in says or "two pair" not in says.lower() or len(v) != 3 or v[2] != 80 or sum(v) != 100: bad.append("two pair or better, big, 80%: " + says + str(v))
        await box.fill("never bets"); await read.click(); await pg.wait_for_timeout(800)
        says = flat(await pg.locator("[data-typedlock-says]").inner_text()); v = await values(); print("read:", says, v)
        if "Every hand: never bet" not in says or v != [100, 0, 0]: bad.append("never bets: " + says + str(v))
        await box.fill("always fold"); await read.click(); await pg.wait_for_timeout(400)
        prob = flat(await pg.locator("[data-typedlock-problem]").inner_text()); print("no such play:", prob)
        if "no fold" not in prob.lower(): bad.append("a play that is not there: " + prob)
        if errs: bad.append("page errors: " + "; ".join(errs[:3]))
        print("PASSED" if not bad else "FAILED", bad); await b.close()
asyncio.run(main())
