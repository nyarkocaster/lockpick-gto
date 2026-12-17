import asyncio
from playwright.async_api import async_playwright
# Practice against an opponent type: from Practice on a balanced result, "Against: a calling station" solves the spot
# again with that player's habits in a new tab and opens Practice there against the locked solve.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1600, "height": 950}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear(); localStorage.setItem('lockpick.welcomed', '1')"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        await pg.get_by_role("button", name="Tournament").click(); await pg.get_by_role("button", name="Heads-up", exact=True).click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Clear", exact=True).click()
        for c in ["K♥", "9♠", "6♦", "4♣", "2♠"]: await pg.get_by_role("group", name="Board cards").get_by_role("button", name=c, exact=True).click()
        await pg.wait_for_timeout(2000); await pg.get_by_role("button", name="Solve this spot").click()
        await pg.wait_for_function("() => [...document.querySelectorAll('.res-grid button.action-row')].some(e => e.offsetParent !== null) && ![...document.querySelectorAll('[role=progressbar]')].some(e => e.offsetParent !== null)", timeout=300000); await pg.wait_for_timeout(1500)
        await pg.locator("[data-toolrow] button:visible:text-is('Practice')").click(); await pg.wait_for_timeout(1500)
        P = pg.locator("[data-practice]:visible"); A = P.locator("[data-against]")
        if not await A.count(): bad.append("Practice on a balanced result does not offer opponent types")
        opts = [flat(x) for x in await A.locator("option").all_inner_texts()]; print("against:", opts)
        if opts != ["balanced play", "a typical recreational player", "a calling station", "a nit", "a maniac"]: bad.append("the opponent types are not the four with balanced play first")
        await pg.screenshot(path="/tmp/shots/against_choice.png")
        tabs0 = await pg.locator("[role=tab][data-tab-id], .tabstrip [role=tab]").count()
        await A.select_option("station")
        saw = ""
        for k in range(300):
            if await pg.locator("[data-against-busy]").count(): saw = saw or flat(await pg.locator("[data-against-busy]").first.inner_text())
            P2 = pg.locator("[data-practice]:visible")
            if await P2.count() and await P2.get_by_label("How the other player plays").count(): break
            if await pg.locator("[data-against-error]").count(): bad.append("solve failed: " + flat(await pg.locator("[data-against-error]").inner_text())); break
            await pg.wait_for_timeout(400)
        print("busy said:", saw)
        P2 = pg.locator("[data-practice]:visible"); await pg.wait_for_timeout(1500)
        if not await P2.get_by_label("How the other player plays").count(): bad.append("Practice did not open against the opponent type")
        else:
            foe = [flat(x) for x in await P2.get_by_label("How the other player plays").locator("option").all_inner_texts()]; print("in the new tab, against:", foe, "| chosen:", await P2.get_by_label("How the other player plays").input_value())
            if await P2.get_by_label("How the other player plays").input_value() != "locked": bad.append("the new Practice does not play against the locked solve")
            await P2.locator("[data-act]").first.wait_for(timeout=60000); await P2.get_by_label("When to stop and show the answer").select_option("always")
            await P2.locator("[data-act]").first.click(); await P2.locator("[data-answer]").wait_for(timeout=30000); ans = flat(await P2.locator("[data-answer]").inner_text())
            if "Against balanced play" not in ans and "Balanced play never comes" not in ans and "balanced grade" not in ans: bad.append("the answer does not compare with balanced play")
            await pg.screenshot(path="/tmp/shots/against_practice.png")
        titles = flat(await pg.locator("body").inner_text())
        if "Against a calling station" not in titles: bad.append("the new tab is not named after the opponent type")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
