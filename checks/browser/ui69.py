import asyncio, re
from playwright.async_api import async_playwright
# The three-player result page has what the two-player page has: By type of hand under the chart, an Every hand tab,
# the other two players' ranges at a decision, and the Difference and Adjust pages (against this result's own locks).
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1700, "height": 1000}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        await pg.get_by_role("button", name="Tournament", exact=True).click(); await pg.get_by_role("button", name="3-handed", exact=True).click(); await pg.wait_for_timeout(400)
        await pg.get_by_role("button", name="Raise, two callers", exact=True).click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Clear", exact=True).click()
        for c in ["K♥", "9♠", "6♦", "4♣", "2♠"]: await pg.get_by_role("button", name=c, exact=True).click()
        await pg.wait_for_timeout(2500); await pg.get_by_role("button", name="Solve this spot").click()
        await pg.wait_for_function("() => [...document.querySelectorAll('button.action-row')].some(e => e.offsetParent !== null)", timeout=900000); await pg.wait_for_timeout(3000)
        # By type of hand sits under the chart, and a click on a type lights the chart
        T = pg.locator("[data-types3]:visible")
        if not await T.count(): bad.append("no By type of hand panel in the left column")
        else:
            rows = T.locator(".row"); print("types:", await rows.count(), "| first:", flat(await rows.first.inner_text())[:60])
            await rows.first.click(); await pg.wait_for_timeout(400)
            if "Showing" not in flat(await pg.locator("body").inner_text()): bad.append("picking a type does nothing")
        # Every hand
        await pg.get_by_role("tab", name="Every hand").click(); await pg.wait_for_timeout(600)
        H = pg.locator("[data-hands3]:visible"); n = await H.locator("tbody tr").count(); print("every hand, rows with a type picked:", n, "|", flat(await H.locator("span.text-muted").first.inner_text()))
        if n < 1: bad.append("Every hand lists nothing")
        await T.get_by_role("button", name="Show every hand").click(); await pg.wait_for_timeout(400)
        n2 = await H.locator("tbody tr").count(); print("rows with every type:", n2)
        if n2 <= n: bad.append("the type filter does not reach the Every hand list")
        await pg.screenshot(path="/tmp/shots/three_hands.png")
        await pg.get_by_role("tab", name="Overview").click()
        # the other two players' ranges
        O = pg.locator("[data-others3]:visible")
        if not await O.count(): bad.append("no 'what the others hold'")
        else:
            print("others:", flat(await O.locator("summary").inner_text()))
            await O.locator("summary").click(); await pg.wait_for_timeout(700)
            picks = O.locator("[data-other-pick]"); n = await picks.count(); print("other players offered:", [flat(await picks.nth(i).inner_text()) for i in range(n)], "| charts on screen:", await O.locator("[data-other]").count())
            if n != 2 or await O.locator("[data-other]").count() != 1: bad.append("the other ranges are not one chart with a switch between two players")
            first = flat(await O.locator("span.text-muted").first.inner_text()); await picks.nth(1).click(); await pg.wait_for_timeout(400)
            if flat(await O.locator("span.text-muted").first.inner_text()) == first: bad.append("the switch does not change whose range is shown")
            await O.scroll_into_view_if_needed(); await pg.screenshot(path="/tmp/shots/three_others.png"); await pg.set_viewport_size({"width": 860, "height": 1000}); await pg.wait_for_timeout(600); await O.scroll_into_view_if_needed(); await pg.screenshot(path="/tmp/shots/three_others_narrow.png"); await pg.set_viewport_size({"width": 1700, "height": 1000}); await pg.wait_for_timeout(400)
        # Difference with nothing to compare, then Adjust with no lock
        await pg.locator("[data-diff-open3]:visible").click(); await pg.wait_for_timeout(700)
        D = pg.locator("[data-diff]:visible"); print("difference, no second solve:", flat(await D.locator("h2").first.inner_text()))
        await pg.keyboard.press("Escape"); await pg.wait_for_timeout(400)
        if await D.count(): bad.append("Esc does not close Difference")
        await pg.locator("[data-adjust-open3]:visible").click(); await pg.wait_for_timeout(800)
        A = pg.locator("[data-adjust]:visible"); print("adjust, no lock:", flat(await A.locator("h2").first.inner_text()))
        await pg.keyboard.press("Escape"); await pg.wait_for_timeout(400)
        # a lock: the first player always bets (the last action offered), then solve again
        await pg.locator("details:visible > summary", has_text="node lock").click(); await pg.wait_for_timeout(900)
        boxes = pg.locator("details:visible input[type=number][aria-label$=' percent']"); k = await boxes.count(); print("lock boxes:", k)
        for q in range(k): await boxes.nth(q).fill("100" if q == k - 1 else "0")
        await pg.get_by_role("button", name="Add this lock").click(); await pg.wait_for_timeout(500)
        await pg.locator("button.btn-solve:visible", has_text="Solve again").click()
        await pg.wait_for_function("() => ![...document.querySelectorAll('button.btn-solve')].some(e => e.offsetParent !== null && /Solving again/.test(e.innerText))", timeout=900000); await pg.wait_for_timeout(2500)
        # Difference at the second player's decision after that bet
        await pg.locator("button.action-row:visible").last.click(); await pg.wait_for_timeout(1500)
        await pg.locator("[data-diff-open3]:visible").click(); await pg.wait_for_timeout(2500)
        txt = flat(await D.inner_text()); print("difference:", txt[:260])
        if "Worth to" not in txt: bad.append("Difference shows no comparison against the locks")
        # "Why they differ" on a three-player result: the lock is the one difference, and the replies of both others are read
        W = D.locator("[data-why]")
        try: await W.locator("[data-why-changed]").first.wait_for(timeout=120000)
        except Exception: bad.append("no 'Why they differ' on the three-player Difference")
        else:
            setup = flat(" ".join(await W.locator("[data-why-setup]").all_inner_texts())); rs = [flat(x) for x in await W.locator("[data-why-reason]").all_inner_texts()]
            print("why, changed:", [flat(x) for x in await W.locator("[data-why-changed]").all_inner_texts()]); print("why, setup:", setup); [print("  ·", r[:230]) for r in rs]
            if not setup.startswith("The only difference in the setup is"): bad.append("three-player why: the lock is not given as the only difference")
            if not rs: bad.append("three-player why: no reasons")
        await pg.screenshot(path="/tmp/shots/three_diff.png")
        await pg.get_by_role("button", name="Back to the result").click(); await pg.wait_for_timeout(400)
        await pg.locator("[data-adjust-open3]:visible").click()
        await A.locator("[data-question], [data-none]").first.wait_for(timeout=240000)
        if await A.locator("[data-none]").count(): print("adjust:", flat(await A.inner_text())[:300]); bad.append("Adjust found no questions")
        else:
            print("read:", flat(await A.locator("[data-read]").inner_text())[:160]); print("question:", flat(await A.locator("[data-question]").inner_text()))
            plates = [flat(await x.inner_text()) for x in await A.locator(".q-plate").all()]; print("plates:", plates)
            await pg.screenshot(path="/tmp/shots/three_adjust.png")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
