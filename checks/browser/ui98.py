import asyncio, re
from playwright.async_api import async_playwright
# A node lock typed in words: read into a group of hands and percentages, shown before it is added, then added.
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
        for c in ["K♥", "9♠", "6♦", "2♣", "A♠"]: await pg.get_by_role("group", name="Board cards").get_by_role("button", name=c, exact=True).click()
        await pg.wait_for_timeout(1200)
        await pg.get_by_role("button", name="Solve this spot").click()
        rows = pg.locator("button.action-row:visible")
        for _ in range(60):
            await pg.wait_for_timeout(1000)
            if await rows.count(): break
        await pg.wait_for_timeout(1200)
        await pg.get_by_text("(node lock)").first.click(); await pg.wait_for_timeout(500)
        T = pg.locator("[data-typedlock]")
        if not await T.count(): bad.append("no box to type a lock in"); print("FAILED", bad, errs); return
        box = T.locator("input"); read = T.locator("[data-typedlock-read]")
        pcts = lambda: pg.locator("details", has=pg.locator("[data-typedlock]")).locator('input[type="number"]')
        async def values(): return [int(await pcts().nth(i).input_value() or 0) for i in range(await pcts().count())]
        print("before:", await values())
        # something it cannot read says so and changes nothing
        await box.fill("play better"); await read.click(); await pg.wait_for_timeout(300)
        prob = flat(await pg.locator("[data-typedlock-problem]").inner_text()); print("unreadable:", prob)
        if "No play was found" not in prob: bad.append("no message for words it cannot read")
        await box.fill("always fold"); await read.click(); await pg.wait_for_timeout(300)
        prob = flat(await pg.locator("[data-typedlock-problem]").inner_text()); print("no such play:", prob)
        if "no fold" not in prob.lower(): bad.append("a play that is not there should be refused: " + prob)
        # a kind of hand and a play
        await box.fill("always check top pair"); await read.click(); await pg.wait_for_timeout(700)
        says = flat(await pg.locator("[data-typedlock-says]").inner_text()); print("read:", says)
        v = await values(); print("percentages:", v)
        if "Top pair: always check" not in says or not re.search(r"\(\d+ exact hands\)", says): bad.append("what was read: " + says)
        if v != [100, 0]: bad.append("always check should give check 100: " + str(v))
        scope = flat(await pg.locator('[aria-label="Which hands the lock covers"] .seg-on').inner_text()); print("covers:", scope)
        if "hands" not in scope.lower() or "Every hand" in scope: bad.append("the lock should cover the group read, not every hand: " + scope)
        await pg.locator("[data-typedlock]").scroll_into_view_if_needed(); await pg.screenshot(path="/tmp/shots/typedlock.png")
        # a share, over every hand
        await box.fill("bet 30% of the time"); await read.click(); await pg.wait_for_timeout(700)
        says = flat(await pg.locator("[data-typedlock-says]").inner_text()); v2 = await values(); print("read:", says, v2)
        if "Every hand: 30% of the time bet" not in says or v2 != [70, 30]: bad.append("a share over every hand: " + says + str(v2))
        # back to the first, and add it
        await box.fill("always check top pair"); await read.click(); await pg.wait_for_timeout(700)
        await pg.get_by_role("button", name="Add this lock").click()
        for _ in range(60):
            await pg.wait_for_timeout(1000)
            t = flat(await pg.locator("body").inner_text())
            if "1 set" in t or "With your locks" in t or "Lock set" in t: break
        await pg.wait_for_timeout(1500)
        t = flat(await pg.locator("body").inner_text()); i = t.find("check 100%"); print("after adding:", t[max(0, i - 160): i + 60] if i >= 0 else t[:200])
        if "check 100%" not in t.lower(): bad.append("the lock is not listed after adding")
        if errs: bad.append("page errors: " + "; ".join(errs[:3]))
        print("PASSED" if not bad else "FAILED", bad); await b.close()
asyncio.run(main())
