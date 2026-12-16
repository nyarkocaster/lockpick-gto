import asyncio, re, time
from playwright.async_api import async_playwright
# Difference at the edges. Two results that start on different streets (a flop solve walked to the turn against a
# solve that starts on that turn; and each way it cannot work, with the reason on screen). One result with a bet size
# the other does not have. A result that is being solved again while Difference wants to read it: the page says so
# and carries on by itself. The lines at the top, Simple and Full, and the row of tools on the result.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1600, "height": 950}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split()); t0 = time.time()
        await pg.get_by_role("button", name="Tournament").click(); await pg.get_by_role("button", name="Heads-up", exact=True).click(); await pg.wait_for_timeout(500)
        async def solve(cards):
            await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(500)
            # short stacks, so that a solve from the flop is small enough for any machine
            i = pg.locator("label.field", has_text="Usual stack").locator("input"); await i.fill("8"); await i.dispatch_event("change"); await pg.wait_for_timeout(600)
            await pg.get_by_role("button", name="Raise and one call", exact=True).click(); await pg.wait_for_timeout(400)
            await pg.get_by_role("button", name="Clear", exact=True).click()
            for c in cards: await pg.get_by_role("group", name="Board cards").get_by_role("button", name=c, exact=True).click()
            await pg.wait_for_timeout(2000)
            anyway = pg.locator("label:visible", has_text="Solve anyway").locator("input")
            if await anyway.count(): print("bigger than the free memory here: ticking Solve anyway"); await anyway.check(); await pg.wait_for_timeout(300)
            await pg.get_by_role("button", name="Solve this spot").click(); await pg.wait_for_timeout(1500)
            await pg.wait_for_function("() => [...document.querySelectorAll('.res-grid button.action-row')].some(e => e.offsetParent !== null) && ![...document.querySelectorAll('button')].some(e => e.offsetParent !== null && /Stop/.test(e.innerText) && e.classList.contains('btn-solve'))", timeout=500000); await pg.wait_for_timeout(1500)
            print("solved", cards, round(time.time() - t0), "s")
        D = pg.locator("[data-diff]:visible")
        async def diff(pick=None):
            await pg.locator("[data-toolrow]:visible button", has_text="Difference").click(); await pg.wait_for_timeout(1200)
            if pick: await D.get_by_label("What to compare this decision with").select_option(label=pick); await pg.wait_for_timeout(800)
            await pg.wait_for_function("() => { const d = [...document.querySelectorAll('[data-diff]')].find(e => e.offsetParent !== null); return d && (d.querySelector('[data-diff-error]') || d.querySelector('[data-diff-waiting]') || d.querySelector('[data-short-what]')); }", timeout=60000)
            if await D.locator("[data-diff-error]").count(): return "error: " + flat(await D.locator("[data-diff-error]").inner_text())
            if await D.locator("[data-diff-waiting]").count(): return "waiting: " + flat(await D.locator("[data-diff-waiting]").inner_text())
            await D.locator("[data-why-changed], [data-why-not]").first.wait_for(timeout=60000)
            return "ok: " + flat(await D.locator("[data-diff-short]").inner_text())
        back = lambda: pg.keyboard.press("Escape")
        tab = lambda k: pg.locator(".tabstrip .rtab").nth(k).click()

        # --- 1. a turn solve, and a flop solve of the same flop
        await solve(["K♥", "9♠", "6♦", "4♣"])   # tab 0: starts on the turn
        await solve(["K♥", "9♠", "6♦"])          # tab 1: starts on the flop
        # the table drawing: the seat's box is in the same place whoever is to act
        show = pg.get_by_role("button", name=re.compile("Show the table")); 
        if await show.count(): await show.first.click(); await pg.wait_for_timeout(500)
        seat = pg.locator(".tv-seat:visible"); x0 = [(await seat.nth(k).bounding_box())["x"] for k in range(2)]
        await pg.locator(".res-grid button.action-row:visible").first.click(); await pg.wait_for_timeout(1500)
        x1 = [(await seat.nth(k).bounding_box())["x"] for k in range(2)]; print("seat boxes before and after a step:", x0, x1)
        if [round(v) for v in x0] != [round(v) for v in x1]: bad.append("a seat's box moves when the turn to act changes")
        await pg.screenshot(path="/tmp/shots/edge_table.png")
        await pg.locator(".tile:visible").nth(1).click(); await pg.wait_for_timeout(1000)
        tools = [flat(x) for x in await pg.locator("[data-toolrow]:visible button").all_inner_texts()]; box = await pg.locator("[data-toolrow]:visible").bounding_box(); print("tools:", tools, box)
        if tools != ["Practice", "Difference", "Adjust"] or box["width"] > 110 or box["height"] > 80: bad.append("the three tools are not one narrow column")
        titles = [flat(x) for x in await pg.locator(".tabstrip .rtab").all_inner_texts()]; print("tabs:", titles)
        r = await diff(); print("flop decision against the turn solve:", r[:330])
        if not (r.startswith("error") and "starts on the turn" in r and "Walk this result on to the turn" in r): bad.append("flop against a turn solve: the reason is not given")
        await back(); await pg.wait_for_timeout(400)
        # walk the flop solve: check, check, deal the 6 of clubs (another turn), then the 4 of clubs
        rows = pg.locator(".res-grid button.action-row:visible")
        await rows.first.click(); await pg.wait_for_timeout(1200); await rows.first.click(); await pg.wait_for_timeout(1500)
        await pg.get_by_role("button", name="6♣", exact=True).first.click(); await pg.wait_for_timeout(2500)
        r = await diff(); print("another turn card:", r[:330])
        if not (r.startswith("error") and "different boards" in r): bad.append("another turn card: the reason is not given")
        await back(); await pg.wait_for_timeout(400)
        await pg.locator(".tile:visible", has_text=re.compile("Turn", re.I)).last.click(); await pg.wait_for_timeout(800)
        tiles = [flat(x) for x in await pg.locator(".tile:visible").all_inner_texts()]; print("tiles:", tiles)
        await pg.get_by_role("button", name="4♣", exact=True).first.click(); await pg.wait_for_timeout(2500)
        r = await diff(); print("same turn card:", r[:420])
        if not r.startswith("ok"): bad.append("a flop solve walked to the turn is not compared with the solve that starts on that turn")
        else:
            w = flat(await D.locator("[data-diff-where]").inner_text()); print(" where:", w)
            if "Flop" not in w or "turn 4♣" not in w or "to act on the turn" not in w: bad.append("the point both solves are at is not told in words")
            notes = flat(await D.inner_text())
            if "the other solve starts on the turn" not in notes: bad.append("it does not say the other solve starts on the turn")
            st = flat(" ".join(await D.locator("[data-why-setup]").all_inner_texts())); print(" setup:", st[:260])
            if "the street the solve starts on" not in st or "Nothing is set up differently" in st: bad.append("two solves that start on different streets are not told apart in the setup line")
            # Simple and Full
            if await D.locator("[data-movers]").is_visible(): bad.append("Simple shows the list of hands that change most")
            await D.locator("[data-diff-full]").click(); await pg.wait_for_timeout(300)
            if not await D.locator("[data-movers]").is_visible(): bad.append("Full does not show the list of hands that change most")
            await pg.screenshot(path="/tmp/shots/edge_full.png"); await D.locator("[data-diff-simple]").click(); await pg.wait_for_timeout(300); await pg.screenshot(path="/tmp/shots/edge_simple.png")
            # beside the result, the three panels come one under the other, in their numbered order
            await D.get_by_role("button", name="Show the result beside").click(); await pg.wait_for_timeout(1500)
            ys = await pg.evaluate("() => [...document.querySelectorAll('[data-diff] .d-ord')].filter(e => e.offsetParent !== null).map(e => [e.innerText.trim(), Math.round(e.getBoundingClientRect().top), Math.round(e.getBoundingClientRect().left)])"); print(" panels beside:", ys)
            order = [n for n, _y, _x in sorted(ys, key=lambda t: (t[1], t[2]))]
            if order != ["1", "2", "3"]: bad.append(f"beside the result the panels read {order}")
            await pg.screenshot(path="/tmp/shots/edge_beside.png")
            await pg.get_by_role("button", name=re.compile("Hide the result|Close the result|Difference only|Full width", re.I)).first.click() if await pg.get_by_role("button", name=re.compile("Hide the result|Close the result|Difference only|Full width", re.I)).count() else None; await pg.wait_for_timeout(600)
        await back(); await pg.wait_for_timeout(400)
        # from the turn solve, the flop solve cannot be found: it says to open it from the other tab
        await tab(0); await pg.wait_for_timeout(800)
        r = await diff(); print("turn solve against the flop solve:", r[:330])
        if not (r.startswith("error") and "Open Difference from the other tab" in r): bad.append("turn solve against a flop solve: the reason is not given")
        await back(); await pg.wait_for_timeout(400)

        # --- 2. a bet size the other does not have: the turn solve again with a 150% bet at the first decision
        det = pg.locator("details:visible > summary", has_text=re.compile("Add a (bet|raise) size")); await det.click(); await pg.wait_for_timeout(500)
        await pg.get_by_label("New bet size in percent of the pot").locator("visible=true").fill("20"); await pg.wait_for_timeout(300)
        await pg.get_by_role("button", name="Solve in a new tab").locator("visible=true").click()
        await pg.wait_for_function("() => document.querySelectorAll('.tabstrip .rtab').length >= 3", timeout=300000); await pg.wait_for_timeout(2500)
        await pg.wait_for_function("() => [...document.querySelectorAll('.res-grid button.action-row')].some(e => e.offsetParent !== null)", timeout=300000); await pg.wait_for_timeout(1500)
        print("tabs:", [flat(x) for x in await pg.locator(".tabstrip .rtab").all_inner_texts()], round(time.time() - t0), "s")
        r = await diff(titles[0] if False else None); print("with the extra size, against the first choice:", r[:420])
        opts = [flat(x) for x in await D.locator("select[aria-label='What to compare this decision with'] option").all_inner_texts()]; print("choices:", opts)
        await D.locator("[data-diff-full]").click(); await pg.wait_for_timeout(300)
        print(" setup:", flat(" ".join(await D.locator("[data-why-setup]").all_inner_texts())))
        for x in await D.locator("[data-why-reason]").all_inner_texts(): print("reason:", flat(x)[:260])
        rs = [flat(x) for x in await D.locator("[data-why-reason]").all_inner_texts()]
        if not any("has a bet of 20% of the pot that the solve there does not offer" in x and "come from" in x for x in rs): bad.append("the size only one solve has is not named with where its hands came from")
        await pg.screenshot(path="/tmp/shots/edge_sizes.png")
        await back(); await pg.wait_for_timeout(400)

        # --- 3. the flop solve is solved again in its own tab while Difference in another tab wants it
        await tab(1); await pg.wait_for_timeout(1000)
        await pg.locator(".tile:visible").nth(1).click(); await pg.wait_for_timeout(1000)
        det = pg.locator("details:visible > summary", has_text=re.compile("Add a (bet|raise) size")); await det.click(); await pg.wait_for_timeout(500)
        await pg.get_by_label("New bet size in percent of the pot").locator("visible=true").fill("20"); await pg.wait_for_timeout(300)
        await pg.get_by_role("button", name="Solve here, replacing this result").locator("visible=true").click(); await pg.wait_for_timeout(2500)
        await tab(2); await pg.wait_for_timeout(1000)
        on = await pg.evaluate("() => [...document.querySelectorAll('.tabstrip .rtab')].map(e => e.className)"); print("tab classes:", on)
        await pg.locator("[data-toolrow]:visible button", has_text="Difference").click(); await pg.wait_for_timeout(1500)
        opts = [flat(x) for x in await D.locator("select[aria-label='What to compare this decision with'] option").all_inner_texts()]; print("choices while it solves:", opts)
        busy = [o for o in opts if "now)" in o]
        if busy:
            await D.get_by_label("What to compare this decision with").select_option(label=busy[0]); await pg.wait_for_timeout(1200)
            wtxt = flat(await D.locator("[data-diff-waiting]").inner_text()) if await D.locator("[data-diff-waiting]").count() else ""; print("while it solves:", wtxt[:300])
            if "being solved again right now" not in wtxt: bad.append("a result being solved again: Difference does not say it is waiting for it")
            await pg.screenshot(path="/tmp/shots/edge_waiting.png")
            await pg.wait_for_function("() => { const d = [...document.querySelectorAll('[data-diff]')].find(e => e.offsetParent !== null); return d && !d.querySelector('[data-diff-waiting]') && (d.querySelector('[data-diff-error]') || d.querySelector('[data-short-what]')); }", timeout=500000)
            after = flat(await D.locator("[data-diff-error], [data-diff-short]").first.inner_text()); print("when it has finished:", after[:300], round(time.time() - t0), "s")
        else: print("the solve was over before Difference opened, or the tab is not offered while it solves"); bad.append("could not catch the result while it was being solved again")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
