import asyncio, re
from playwright.async_api import async_playwright
# Three-player catch-up: the price and the rule of thumb among the notes at a decision facing a bet, and the result
# shown beside Difference, which then follows the steps taken in it.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1800, "height": 1000}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear(); localStorage.setItem('lockpick.welcomed', '1')"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        await pg.get_by_role("button", name="Tournament", exact=True).click(); await pg.get_by_role("button", name="3-handed", exact=True).click(); await pg.wait_for_timeout(400)
        await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Raise, two callers", exact=True).click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Clear", exact=True).click()
        for c in ["K♥", "9♠", "6♦", "4♣", "2♠"]: await pg.get_by_role("button", name=c, exact=True).click()
        await pg.wait_for_timeout(2500); await pg.get_by_role("button", name="Solve this spot").click(); await pg.wait_for_timeout(2500)
        await pg.wait_for_function("() => [...document.querySelectorAll('button.action-row')].some(e => e.offsetParent !== null) && ![...document.querySelectorAll('[role=progressbar]')].some(e => e.offsetParent !== null)", timeout=400000); await pg.wait_for_timeout(2000)
        rows = pg.locator("button.action-row:visible")
        async def texts(): return [flat(x) for x in await rows.all_inner_texts()]
        # first player bets: the next faces a bet nobody has called
        t = await texts(); k = next((i for i, x in enumerate(t) if re.search(r"Bet", x)), None)
        if k is None: bad.append("no bet to take at the first decision"); k = 0
        await rows.nth(k).click(); await pg.wait_for_timeout(1500)
        page = flat(await pg.locator("body").inner_text())
        m = re.search(r"Price: ([\d.]+) ?bb to call into a pot of ([\d.]+) ?bb\. A call has to win (\d+)% of the time to break even\.", page)
        print("facing, not yet called:", m.group(0) if m else "(no price line)")
        if not m: bad.append("three-player result: no price line at a decision facing a bet")
        elif abs(round(100 * float(m.group(1)) / (float(m.group(1)) + float(m.group(2)))) - int(m.group(3))) > 1: bad.append("three-player result: the price does not follow from its own numbers")
        r = re.search(r"Rule of thumb \(minimum defence\): between them, the players facing this bet continue with (\d+)%.{0,200}?for this player alone", page)
        print("  rule:", r.group(0)[:230] if r else "(none)")
        if not r: bad.append("three-player result: the rule of thumb is not given for the players facing the bet together")
        await pg.screenshot(path="/tmp/shots/three_notes_facing.png")
        # that player calls: the last player faces a bet that has been called once
        t = await texts(); k = next((i for i, x in enumerate(t) if re.search(r"Call", x)), None)
        if k is not None:
            await rows.nth(k).click(); await pg.wait_for_timeout(1500); page = flat(await pg.locator("body").inner_text())
            if "Price:" in page:
                print("after a call:", "price given;", "rule withheld" if "Another player has called already" in page else "RULE STILL GIVEN")
                if "Another player has called already" not in page or "between them, the players facing this bet" in page: bad.append("three-player result: after a call the rule of thumb is still given")
        # --- Difference with the result beside
        await pg.locator("[data-diff-open3]:visible").click(); await pg.wait_for_timeout(1200)
        B = pg.locator("[data-beside]:visible")
        if not await B.count(): bad.append("three-player Difference has no Show the result beside")
        else:
            await B.click(); await pg.wait_for_timeout(1500)
            both = await pg.locator("button.action-row:visible").count() > 0 and await pg.locator("[data-diff-where], [data-diff-short], [data-diff-waiting], [data-diff-error], [data-diff]").first.is_visible()
            if not both: bad.append("the result is not shown beside three-player Difference")
            if await pg.locator("[data-toolrow]:visible").count(): bad.append("the tools are still shown on the result beside")
            w = await pg.evaluate("() => { const r = [...document.querySelectorAll('button.action-row')].find(e => e.offsetParent !== null); return r ? r.getBoundingClientRect().left : -1; }")
            if w < 700: bad.append(f"the result is not in the right half ({w:.0f})")
            await pg.screenshot(path="/tmp/shots/three_diff_beside.png")
            await B.click(); await pg.wait_for_timeout(600)
            if await pg.locator("button.action-row:visible").count(): bad.append("Hide the result does not hide it")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
