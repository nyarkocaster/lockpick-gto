import asyncio, re, time
from playwright.async_api import async_playwright
# "Measure each one" on three-player results: two river spots that differ in the board and in the stacks.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1700, "height": 1050}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split()); t0 = time.time()
        await pg.get_by_role("button", name="Tournament", exact=True).click(); await pg.get_by_role("button", name="3-handed", exact=True).click(); await pg.wait_for_timeout(400)
        async def solve(cards, stack=None):
            await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(500)
            if stack:
                i = pg.locator("label.field", has_text="Usual stack").locator("input"); await i.fill(str(stack)); await i.dispatch_event("change"); await pg.wait_for_timeout(600)
            await pg.get_by_role("button", name="Raise, two callers", exact=True).click(); await pg.wait_for_timeout(500)
            await pg.get_by_role("button", name="Clear", exact=True).click()
            for c in cards: await pg.get_by_role("button", name=c, exact=True).click()
            await pg.wait_for_timeout(2500); n = await pg.locator("button.action-row:visible").count(); await pg.get_by_role("button", name="Solve this spot").click(); await pg.wait_for_timeout(2500)
            await pg.wait_for_function("() => [...document.querySelectorAll('button.action-row')].some(e => e.offsetParent !== null) && ![...document.querySelectorAll('button')].some(e => e.offsetParent !== null && /^Stop/.test(e.innerText.trim()))", timeout=400000); await pg.wait_for_timeout(2500)
            print("solved", cards, stack, round(time.time() - t0), "s")
        await solve(["K♥", "9♠", "6♦", "4♣", "2♠"])
        await solve(["K♥", "9♠", "6♦", "4♣", "4♠"], stack=12)
        await pg.locator("[data-diff-open3]:visible").click(); await pg.wait_for_timeout(1500)
        D = pg.locator("[data-diff]:visible"); W = D.locator("[data-why]"); await W.locator("[data-why-changed]").first.wait_for(timeout=120000)
        print("changed:", [flat(x) for x in await W.locator("[data-why-changed]").all_inner_texts()]); print("setup:", flat(await W.locator("[data-why-setup]").inner_text()))
        [print("  ·", flat(r)[:230]) for r in await W.locator("[data-why-reason]").all_inner_texts()]
        M = W.locator("[data-why-measure]")
        if not await M.count(): bad.append("no offer to measure on a three-player result")
        else:
            print("offer:", flat(await M.inner_text())); await M.locator("[data-why-measure-go]").click()
            await M.locator("[data-why-measured]").wait_for(timeout=500000)
            rows = [flat(x) for x in await M.locator("[data-why-measured] tr").all_inner_texts()]; print("measured:", flat(await M.locator("p").first.inner_text())); [print("  ·", r) for r in rows]
            if not any(r.startswith("Only the board changed") and "→" in r for r in rows): bad.append("no row for the board alone")
            await pg.screenshot(path="/tmp/shots/why_measured3.png")
        print("page errors:", errs, "| took", round(time.time() - t0), "s"); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
