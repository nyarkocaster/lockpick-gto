import asyncio, re, sys
from playwright.async_api import async_playwright
# Three players: a turn spot is solved, all three check, a river card is picked, and "Solve again from the river"
# opens a new spot there. Then a line where one player folds on the turn: the new river spot is between the other two.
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
        for c in ["K♠", "7♦", "2♣", "9♥"]: await pg.get_by_role("button", name=c, exact=True).first.click(); await pg.wait_for_timeout(120)
        await pg.wait_for_timeout(1000)
        await pg.get_by_role("button", name="Solve this spot").click()
        rows = pg.locator("button.action-row:visible")
        for i in range(420):
            await pg.wait_for_timeout(1000)
            t = flat(await pg.locator("body").inner_text())
            if await rows.count() and "New spot" in t and "Step" not in t[:400]: break
            if i % 30 == 29: print("  still solving", i + 1, "s", flush=True)
        await pg.wait_for_timeout(2500)
        # the result opens as an early look; the later streets open once it has stopped sharpening
        stop = pg.get_by_role("button", name="Stop here")
        if await stop.count(): await stop.first.click(); await pg.wait_for_timeout(4000)
        if await pg.locator("[data-fromhere]").count(): bad.append("offered at the start of the spot")
        for n in range(3):
            first = flat(await rows.first.inner_text())
            if "Check" not in first: bad.append("the first play listed is not a check: " + first)
            await rows.first.click(); await pg.wait_for_timeout(1200)
        deck = pg.locator("button.deck-btn:visible:not([disabled])"); print("river cards offered:", await deck.count(), flush=True)
        if not await deck.count(): bad.append("no river card to pick: " + flat(await pg.locator("body").inner_text())[:300]); print("FAILED", bad, errs); return
        await deck.first.click(); await pg.wait_for_timeout(2500)
        F = pg.locator("[data-fromhere]")
        if await F.count() != 1: bad.append("not offered at the first decision of the river"); await pg.screenshot(path="/tmp/shots/fromhere3_fail.png"); print("FAILED", bad, errs); return
        print("offer:", flat(await F.locator("summary").inner_text()), flush=True)
        m = re.search(r"(\d+(?:\.\d+)?)%", flat(await rows.first.inner_text())); before = float(m.group(1)) if m else -1; print("first solve checks here:", before, flush=True)
        # one step further in the street it is not offered
        await rows.first.click(); await pg.wait_for_timeout(1500)
        if await pg.locator("[data-fromhere]").count(): bad.append("offered in the middle of a street")
        await pg.keyboard.press("Backspace"); await pg.wait_for_timeout(1500)
        F = pg.locator("[data-fromhere]")
        if await F.count() != 1:
            await pg.get_by_text("Back", exact=False).first.click(); await pg.wait_for_timeout(1500); F = pg.locator("[data-fromhere]")
        await F.locator("summary").click(); await pg.wait_for_timeout(300)
        await F.scroll_into_view_if_needed(); await pg.screenshot(path="/tmp/shots/fromhere3_offer.png")
        await F.locator("[data-fromhere-go]").click()
        done = False
        for i in range(200):
            await pg.wait_for_timeout(1000)
            t = flat(await pg.locator("body").inner_text())
            if "From the river" in t and "Start River" in t and await rows.count() and "Solving from" not in t: done = True; break
        await pg.wait_for_timeout(2000)
        t = flat(await pg.locator("body").inner_text())
        if not done: bad.append("the new spot did not open: " + t[:300])
        m = re.search(r"(\d+(?:\.\d+)?)%", flat(await rows.first.inner_text())); after = float(m.group(1)) if m else -1; print("new spot checks at its start:", after, flush=True)
        if before < 0 or after < 0 or abs(before - after) > 15: bad.append(f"the new spot plays its start differently: {before}% against {after}%")
        await pg.screenshot(path="/tmp/shots/fromhere3_result.png")
        if errs: bad.append("page errors: " + "; ".join(errs[:3]))
        print("PASSED" if not bad else "FAILED", bad, flush=True); await b.close()
asyncio.run(main())
