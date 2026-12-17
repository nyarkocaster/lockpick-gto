import asyncio, json, time
from playwright.async_api import async_playwright
# Progress: the three weak spots, read from the record, and "Practise this", which opens Practice dealing only that
# kind of decision. The record is seeded here in the form the program writes.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1500, "height": 900}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        now = int(time.time()); rows = []
        # [time, street, grade, bb*100, kind, facing, did, best]; streets flop 0 turn 1 river 2; grades best 0 good 1 slip 2 mistake 3 blunder 4; did fold 0 passive 1 aggressive 2
        rows += [[now - 3600 * k, 1, 3, 90, 0, 1, 0, 1] for k in range(1, 7)]        # turn, facing: folds where the solve calls, 6 times, 5.4 bb
        rows += [[now - 3600 * k, 0, 2, 30, 0, 0, 1, 2] for k in range(1, 5)]        # flop, first: checks where the solve bets, 4 times, 1.2 bb
        rows += [[now - 3600 * k, 2, 4, 250, 0, 1, 1, 0] for k in range(1, 4)]       # river, facing: calls where the solve folds, 3 times, 7.5 bb
        rows += [[now - 3600 * k, 2, 3, 100, 0, 0, 2, 1] for k in range(1, 3)]       # only twice: not listed
        rows += [[now - 3600 * k, 1, 0, 0, 0, 1, 1, 1] for k in range(1, 30)]        # right ones
        rows += [[now - 86400 * 40, 0, 4, 900, 0, 1, 0, 1] for k in range(5)]        # too old to count
        rows += [[now - 3600, 0, 3, 500, 0]] * 4                                     # entries from before the detail was kept
        await pg.evaluate("r => { localStorage.clear(); localStorage.setItem('lockpick-progress', JSON.stringify(r)); localStorage.setItem('lockpick.welcomed', '1'); }", rows); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        async def progress():
            await pg.locator("header, nav").get_by_text("Practice", exact=True).first.click(); await pg.wait_for_timeout(600); await pg.locator("[data-progress-tab]").click(); await pg.wait_for_timeout(600)
        await progress()
        items = [flat(x) for x in await pg.locator("[data-weak-item]").all_inner_texts()]
        for i in items: print("  ", i)
        want = ["On the river, facing a bet: calling where the solve folds. 3 times", "On the turn, facing a bet: folding where the solve calls. 6 times in 35 such decisions · 5.4 bb", "On the flop, first to act or checked to: checking where the solve bets. 4 times"]
        if len(items) != 3 or any(w not in items[k].replace("1 ", "", 1).replace("2 ", "", 1).replace("3 ", "", 1) and w not in items[k] for k, w in enumerate(want)): bad.append("the weak spots are not the three costliest habits, in order")
        await pg.screenshot(path="/tmp/shots/weak_spots.png")
        # with nothing open, it says where to go
        await pg.locator("[data-weak-go]").nth(1).click(); await pg.wait_for_timeout(500)
        t = flat(await pg.locator("[data-weak-told]").inner_text()) if await pg.locator("[data-weak-told]").count() else ""
        if "No result is open" not in t or "only: turn, facing a bet" not in t: bad.append("with no result open, Practise this does not say what to do")
        # open the sample, come back, and ask again
        await pg.locator("header, nav").get_by_text("About", exact=True).first.click(); await pg.wait_for_timeout(500); await pg.locator("[data-sample-about]").click()
        await pg.locator("[data-tour-skip]").wait_for(timeout=60000); await pg.locator("[data-tour-skip]").click()
        await progress(); await pg.locator("[data-weak-go]").nth(1).click()
        P = pg.locator("[data-practice]:visible"); await P.wait_for(timeout=30000)
        try: await P.locator("[data-act]").first.wait_for(timeout=120000)
        except Exception: bad.append("Practice did not come to a decision: " + flat(await P.inner_text())[:300])
        deal = await P.get_by_label("Which hands to deal").input_value(); acts = [flat(x) for x in await P.locator("[data-act]").all_inner_texts()]; story = flat(await P.locator("[data-story]").inner_text()) if await P.locator("[data-story]").count() else ""
        board = await P.locator(".felt .tcard:not(.tcard-empty)").count()
        print("deal:", deal, "| plays:", acts, "| story:", story[-160:])
        if deal != "focus": bad.append("Practice does not open dealing the weak spot")
        if not any("Fold" in a for a in acts): bad.append("the decision dealt is not one facing a bet")
        if "Turn:" not in flat(await P.inner_text()) or "River:" in flat(await P.inner_text()): bad.append("the decision dealt is not on the turn")
        if "as the solve plays it" not in flat(await P.inner_text()): bad.append("the plays made for the player on the way are not marked")
        await pg.screenshot(path="/tmp/shots/weak_practice.png")
        # five hands in a row all stop on that kind of decision; each answer is recorded with its detail
        n0 = len(json.loads(await pg.evaluate("localStorage.getItem('lockpick-progress')")))
        await P.get_by_label("When to stop and show the answer").select_option("wrong")
        for k in range(5):
            await P.locator("[data-act]").first.wait_for(timeout=120000)
            txt = flat(await P.inner_text()); acts = [flat(x) for x in await P.locator("[data-act]").all_inner_texts()]
            if not any("Fold" in a for a in acts) or "Turn:" not in txt or "River:" in txt: bad.append(f"hand {k + 1} stopped at another kind of decision"); break
            await P.locator("[data-act]").nth(next(i for i, a in enumerate(acts) if "Fold" in a)).click()
            for _ in range(40):
                await pg.wait_for_timeout(300)
                if await P.locator("[data-continue]").count(): await P.locator("[data-continue]").click()
                elif await P.locator("[data-next]").count(): await P.locator("[data-next]").click(); break
        log = json.loads(await pg.evaluate("localStorage.getItem('lockpick-progress')")); new = log[n0:]
        print("recorded:", new)
        if len(new) != 5 or any(len(r) != 8 or r[1] != 1 or r[5] != 1 or r[6] != 0 for r in new): bad.append("the decisions were not recorded as turn, facing a bet, fold")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
