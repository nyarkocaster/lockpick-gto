import asyncio, re
from playwright.async_api import async_playwright
# Practice, "Their range": a hand is played out to one of your decisions and the other player's range there is
# painted on the chart, starting from the range they began with, then set against the solve.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1366, "height": 900}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear(); localStorage.setItem('lockpick.welcomed', '1')"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        await pg.get_by_role("button", name="Raise and one call", exact=True).click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Clear", exact=True).click()
        for c in ["K♥", "9♠", "6♦", "2♣"]: await pg.get_by_role("group", name="Board cards").get_by_role("button", name=c, exact=True).click()
        await pg.wait_for_timeout(1200)
        await pg.get_by_role("button", name="Solve this spot").click()
        rows = pg.locator("button.action-row:visible")
        for _ in range(100):
            await pg.wait_for_timeout(1000)
            if await rows.count(): break
        await pg.wait_for_timeout(1500)
        stop = pg.get_by_role("button", name="Stop here")
        if await stop.count(): await stop.first.click(); await pg.wait_for_timeout(3000)
        await pg.get_by_role("button", name="Practice", exact=True).last.click(); await pg.wait_for_timeout(1500)
        P = pg.locator("[data-practice]:visible")
        if not await P.count(): bad.append("Practice did not open"); print("FAILED", bad, errs); return
        await P.locator('[data-drill="range"]').click(); await pg.wait_for_timeout(2500)
        G = pg.locator("[data-rangeguess]")
        if not await G.count(): bad.append("no drill for the other player's range"); print("FAILED", bad, errs); return
        for _ in range(20):
            if await G.locator("[data-rg-question]").count(): break
            await pg.wait_for_timeout(500)
        if not await G.locator("[data-rg-question]").count(): bad.append("no question: " + flat(await G.inner_text())[:300]); await pg.screenshot(path="/tmp/shots/rg_fail.png"); print("FAILED", bad, errs); return
        ask = flat(await G.locator("[data-rg-question]").inner_text()); line = flat(await G.locator("[data-rg-line]").inner_text()); print("line:", line); print("question:", ask)
        if "still hold here" not in ask: bad.append("the question: " + ask)
        if not re.search(r"(checks|bets|calls|raises)", line): bad.append("no plays in the line: " + line)
        held = await G.locator(".sq.lv-2").count(); out = await G.locator(".sq-out").count(); print("starts with", held, "squares held,", out, "greyed")
        if held < 12 or held + out > 169: bad.append("the chart should start as the starting range")
        if "0 squares changed" not in flat(await G.locator("[data-rg-count]").inner_text()): bad.append("should start unchanged")
        # repaint a few: two squares to "does not", one to "sometimes"
        sq = G.locator(".sq.lv-2")
        await G.locator('[data-rg-brush="0"]').click(); a = await sq.nth(0).get_attribute("data-rg-sq"); await sq.nth(0).click(); b2 = await G.locator(".sq.lv-2").nth(1).get_attribute("data-rg-sq"); await G.locator(".sq.lv-2").nth(1).click()
        await pg.keyboard.press("2"); c = await G.locator(".sq.lv-2").nth(2).get_attribute("data-rg-sq"); await G.locator(".sq.lv-2").nth(2).click(); await pg.wait_for_timeout(200)
        cnt = flat(await G.locator("[data-rg-count]").inner_text()); print("after painting", a, b2, c, ":", cnt)
        if "3 squares changed" not in cnt: bad.append("three squares repainted: " + cnt)
        if not await G.locator(f'[data-rg-sq="{c}"].lv-1').count() or not await G.locator(f'[data-rg-sq="{a}"].lv-0').count(): bad.append("the brushes did not paint their levels")
        await pg.screenshot(path="/tmp/shots/rg_painting.png")
        await pg.keyboard.press("Enter"); await pg.wait_for_timeout(500)
        side = flat(await G.locator("[data-rg-side]").inner_text()); print("result:", side[:300])
        pct = int(re.search(r"(\d+)%", flat(await G.locator("[data-rg-score]").inner_text())).group(1))
        marks = [await G.locator(f".sq-{m}").count() for m in ("right", "near", "wrong")]; print("right, one step out, wrong way round:", marks, "| score", pct)
        asked_n = 169 - out
        if sum(marks) != asked_n: bad.append(f"every square asked should be marked: {marks} against {asked_n}")
        if not 0 <= pct <= 100 or "Range gone since the start" not in side: bad.append("the result panel: " + side[:200])
        tips = [await s.get_attribute("title") for s in await G.locator(".sq:not(.sq-out)").all()]
        left = [int(re.search(r"(\d+)% of it is left", t).group(1)) for t in tips if t and "is left" in t]
        print("what is left of the hands asked: lowest", min(left), "highest", max(left), "| under two thirds:", sum(1 for x in left if x < 67))
        if len(left) != asked_n or not any(x < 67 for x in left): bad.append("the range has not changed at the point asked about")
        await G.locator("[data-rg-truth]").check(); await pg.wait_for_timeout(300)
        await pg.screenshot(path="/tmp/shots/rg_checked.png")
        await pg.keyboard.press("Enter"); await pg.wait_for_timeout(2500)
        if not await G.locator("[data-rg-check]").count(): bad.append("Enter did not bring the next hand")
        if flat(await G.locator("[data-rg-asked]").inner_text()) != "1": bad.append("the session count")
        if await pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 2"): bad.append("the page scrolls sideways at 1366")
        if errs: bad.append("page errors: " + "; ".join(errs[:3]))
        print("PASSED" if not bad else "FAILED", bad); await b.close()
asyncio.run(main())
