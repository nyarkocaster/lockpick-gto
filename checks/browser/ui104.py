import asyncio, re
from playwright.async_api import async_playwright
# Three players: the "Their range" drill asks about the last player to act before you, with exact shares.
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
        await pg.get_by_role("button", name="Practice", exact=True).last.click(); await pg.wait_for_timeout(1500)
        P = pg.locator("[data-practice]:visible")
        if not await P.count(): bad.append("Practice did not open"); print("FAILED", bad, errs); return
        await P.locator('[data-drill="range"]').click(); await pg.wait_for_timeout(1500)
        G = pg.locator("[data-rangeguess]"); got = False
        for seat in range(3):
            await P.locator('select[aria-label="Which player to play"]').select_option(index=seat); await pg.wait_for_timeout(300)
            for _ in range(24):
                if await G.locator("[data-rg-question]").count() or await G.locator("[role=alert]").count(): break
                await pg.wait_for_timeout(500)
            t = flat(await G.inner_text())[:200]; print("seat", seat, "|", t[:170])
            if await G.locator("[data-rg-question]").count(): got = True; break
        if not got: bad.append("no seat gave a range to paint in a three-player river spot")
        else:
            line = flat(await G.locator("[data-rg-line]").inner_text()); ask = flat(await G.locator("[data-rg-question]").inner_text())
            who = re.search(r"What does (.+) still hold", ask).group(1)
            if who not in line: bad.append(f"the player asked about ({who}) made no play in the line: {line}")
            await pg.keyboard.press("Enter"); await pg.wait_for_timeout(500)
            side = flat(await G.locator("[data-rg-side]").inner_text()); print("result:", side[:200])
            tips = [await s.get_attribute("title") for s in await G.locator(".sq:not(.sq-out)").all()]
            left = [int(re.search(r"(\d+)% of it is left", x).group(1)) for x in tips if x and "is left" in x]
            print("squares asked:", len(left), "| lowest", min(left), "highest", max(left))
            if "most" in side and "set against the hand they hold most" in side: bad.append("three players should now have exact shares, not relative ones")
            if not left or max(left) > 100 or not any(x < 67 for x in left): bad.append("the shares do not look like a range that has changed")
            await pg.screenshot(path="/tmp/shots/rg3.png")
        if errs: bad.append("page errors: " + "; ".join(errs[:3]))
        print("PASSED" if not bad else "FAILED", bad); await b.close()
asyncio.run(main())
