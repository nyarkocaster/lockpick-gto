import asyncio, os, sys
from playwright.async_api import async_playwright
# Ready-made packs fetched inside the program. Run as: ui81.py        (fetches the real 15 bb pack from the project's pages)
#                                                      ui81.py down   (the devserver was started with LOCKPICK_PACKS_URL
#                                                                      pointing at nothing: the failure has to be said plainly)
down = len(sys.argv) > 1 and sys.argv[1] == "down"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1500, "height": 900}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        await pg.get_by_role("button", name="Library").first.click(); await pg.wait_for_timeout(800)
        await pg.locator('[data-tab="packs"]').click(); await pg.wait_for_timeout(800)
        O = pg.locator("[data-offers]")
        if await O.locator("[data-offer]").count() != 6: bad.append("six ready-made packs are not on offer")
        if "only time Lockpick uses the internet" not in flat(await O.inner_text()): bad.append("the offer does not say when the program goes online")
        await pg.screenshot(path="/tmp/shots/packs_offer.png")
        first = O.locator('[data-offer="lockpick-library-hu-15bb-no-ante"]')
        await first.locator("[data-offer-get]").click()
        if down:
            await O.locator("[data-offer-error]").wait_for(timeout=60000); e = flat(await O.locator("[data-offer-error]").inner_text()); print("error said:", e[:260])
            if "could not be fetched" not in e or "add its folder" not in e: bad.append("a failed fetch does not say what to do")
            if await O.locator("[data-offer-have]").count() or await pg.locator("[data-packs] li").count(): bad.append("a failed fetch left a pack behind")
            if not await first.locator("[data-offer-get]").is_enabled(): bad.append("after a failed fetch Download cannot be pressed again")
        else:
            saw = ""
            for k in range(600):
                if await first.locator("[data-offer-have]").count() or await pg.locator("[data-offer-added]").count(): break
                if await O.locator("[data-offer-error]").count(): bad.append("fetch failed: " + flat(await O.locator("[data-offer-error]").inner_text())); break
                if await first.locator("[data-offer-progress]").count():
                    t = flat(await first.locator("[data-offer-progress]").inner_text())
                    if "MB" in t and not saw: saw = t; await pg.screenshot(path="/tmp/shots/packs_fetching.png")
                await pg.wait_for_timeout(200)
            print("progress seen:", saw or "(none: it was too quick)")
            added = flat(await pg.locator("[data-offer-added]").inner_text()) if await pg.locator("[data-offer-added]").count() else ""; print("said:", added)
            if "Added: Heads-up, 15 bb, no ante (4 spots, 200 flops)" not in added: bad.append("after a download nothing says what was added")
            await pg.wait_for_timeout(800); n = await pg.locator("[data-packs] li").count(); t = flat(await pg.locator("[data-packs]").inner_text()) if n else ""
            print("packs listed:", n, "|", t[:120])
            if n != 4 or t.count("50 flops ready") != 4: bad.append("the fetched download is not listed as four spots of 50 flops")
            await pg.screenshot(path="/tmp/shots/packs_fetched.png")
            # a flop of it opens
            row = pg.locator("[data-pack] [data-flop], [data-pack] tbody tr, [data-pack] button.flop").first
            if await row.count():
                await row.click()
                try:
                    await pg.wait_for_function("() => [...document.querySelectorAll('.res-grid button.action-row')].some(e => e.offsetParent !== null)", timeout=60000); print("a flop of the pack opened as a result")
                except Exception: bad.append("a flop of the fetched pack did not open")
            else: print("(no flop row found to click by these selectors)")
            # the offer now reads as installed, also after coming back
            await pg.screenshot(path="/tmp/shots/packs_opened.png")
            await pg.locator("header, nav").get_by_text("Library", exact=True).first.click(); await pg.wait_for_timeout(900); await pg.locator('[data-tab="packs"]').click(); await pg.wait_for_timeout(600)
            if not await pg.locator("[data-offer-have]").count(): await pg.locator("[data-offers-toggle]").click(); await pg.wait_for_timeout(300)
            if await pg.locator("[data-offer-have]").count() != 1: bad.append("the offer does not show the pack as on this computer")
            if "1 of 6" not in flat(await pg.locator("[data-offers]").inner_text()) and "Hide" not in flat(await pg.locator("[data-offers-toggle]").inner_text()): bad.append("the count of packs on this computer is wrong")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
