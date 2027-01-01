import asyncio, re, sys
from playwright.async_api import async_playwright
# The spot of the day: with no pack it says so; with a pack it names one of its flops, the same one each time the
# page is opened, and "Practise it" opens that flop with Practice on it. Needs a pack folder (a sweep's output).
PACK = sys.argv[1] if len(sys.argv) > 1 else "/tmp/pk/day_pack"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1366, "height": 900}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear(); localStorage.setItem('lockpick.welcomed', '1')"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        async def hub():
            await pg.get_by_role("button", name="Practice").first.click(); await pg.wait_for_timeout(500)
            await pg.get_by_role("tab", name="Solved spots").click(); await pg.wait_for_timeout(900)
            return pg.locator("[data-spotday]")
        S = await hub()
        if not await S.count(): bad.append("no spot of the day panel"); print("FAILED", bad, errs); return
        had = await S.locator("[data-spotday-name]").count()
        if not had:
            t = flat(await S.locator("[data-spotday-none]").inner_text()); print("no pack:", t)
            if "No pack is installed" not in t: bad.append("wording with no pack: " + t)
            await pg.get_by_role("button", name="Library").first.click(); await pg.wait_for_timeout(800)
            await pg.locator('[data-tab="packs"]').click(); await pg.wait_for_timeout(600)
            box = pg.locator("[data-addfolder]").locator("xpath=preceding-sibling::input[1]"); await box.fill(PACK); await pg.locator("[data-addfolder]").click(); await pg.wait_for_timeout(1500)
            S = await hub()
        name = flat(await S.locator("[data-spotday-name]").inner_text()); print("today:", name)
        if not re.search(r"one of the \d+ solved flops", name): bad.append("the spot does not say how many flops it was picked from: " + name)
        st = flat(await S.locator("[data-spotday-streak]").inner_text()); print("before:", st)
        if "Not opened yet today" not in st: bad.append("should not be marked as opened yet: " + st)
        await S.screenshot(path="/tmp/shots/spotday.png")
        # the same spot when the page is opened again
        await pg.get_by_role("button", name="Library").first.click(); await pg.wait_for_timeout(400); S = await hub()
        if flat(await S.locator("[data-spotday-name]").inner_text()) != name: bad.append("the spot changed on reopening the page")
        await S.locator("[data-spotday-more]").click(); await pg.wait_for_timeout(200)
        other = flat(await S.locator("[data-spotday-name]").inner_text()); print("another one:", other)
        await S.locator("[data-spotday-go]").click()
        ok = False
        for _ in range(40):
            await pg.wait_for_timeout(500)
            if await pg.locator("[data-practice]").count(): ok = True; break
        if not ok: bad.append("Practice did not open on the spot")
        else:
            await pg.wait_for_timeout(2500); t = flat(await pg.locator("[data-practice]").inner_text()); print("practice:", t[:160])
            await pg.screenshot(path="/tmp/shots/spotday_practice.png")
        S = await hub(); st = flat(await S.locator("[data-spotday-streak]").inner_text()); print("after:", st)
        if "Opened today" not in st: bad.append("not marked as opened: " + st)
        if errs: bad.append("page errors: " + "; ".join(errs[:3]))
        print("PASSED" if not bad else "FAILED", bad); await b.close()
asyncio.run(main())
