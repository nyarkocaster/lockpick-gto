import asyncio, re
from playwright.async_api import async_playwright
# Solve again from a later street: a turn spot is solved, play is followed to the river, and "Solve again from the
# river" opens a new spot there with the hands that arrive. The new spot's first decision should be played much as
# the first solve played that point.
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
        if await pg.locator("[data-fromhere]").count(): bad.append("offered at the start of the spot, where it would only repeat the solve")
        # both players check the turn
        for _ in range(2):
            first = flat(await rows.first.inner_text())
            if "Check" not in first: bad.append("the first play listed is not a check: " + first)
            await rows.first.click(); await pg.wait_for_timeout(900)
        deck = pg.locator("button.deck-btn:visible:not([disabled])"); print("river cards offered:", await deck.count())
        await deck.first.click(); await pg.wait_for_timeout(1500)
        F = pg.locator("[data-fromhere]")
        if await F.count() != 1: bad.append("not offered at the first decision of the river"); await pg.screenshot(path="/tmp/shots/fromhere_fail.png"); print("FAILED", bad, errs); return
        head = flat(await F.locator("summary").inner_text()); print("offer:", head)
        if "from the river" not in head: bad.append("offer wording: " + head)
        body = flat(await pg.locator("body").inner_text())
        m = re.search(r"(\d+(?:\.\d+)?)%", flat(await rows.first.inner_text())); before = float(m.group(1)) if m else -1; print("first solve checks here:", before)
        await F.locator("summary").click(); await pg.wait_for_timeout(300)
        note = flat(await F.inner_text()); print("panel:", note[-120:])
        await F.scroll_into_view_if_needed(); await pg.screenshot(path="/tmp/shots/fromhere_offer.png")
        await F.locator("[data-fromhere-go]").click()
        done = False
        for _ in range(90):
            await pg.wait_for_timeout(1000)
            t = flat(await pg.locator("body").inner_text())
            if "From the river" in t and "Solving from the river" not in t and "Start River" in t: done = True; break
        await pg.wait_for_timeout(1500)
        t = flat(await pg.locator("body").inner_text())
        if not done: bad.append("the new spot did not open: " + t[:300])
        m = re.search(r"(\d+(?:\.\d+)?)%", flat(await rows.first.inner_text())); after = float(m.group(1)) if m else -1; print("new spot checks at its start:", after)
        if before < 0 or after < 0 or abs(before - after) > 12: bad.append(f"the new spot plays its start differently: {before}% against {after}%")
        i = t.find("Solved again"); print("story:", t[max(0, i - 120): i + 40])
        if "Solved again from the river" not in t: bad.append("the new spot's story does not say where it starts")
        await pg.screenshot(path="/tmp/shots/fromhere_result.png")
        if errs: bad.append("page errors: " + "; ".join(errs[:3]))
        print("PASSED" if not bad else "FAILED", bad); await b.close()
asyncio.run(main())
