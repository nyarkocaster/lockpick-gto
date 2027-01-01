import asyncio, re, sys
from playwright.async_api import async_playwright
# From a count to a solve: a clear reading of one player becomes a habit, is carried into the setup of a hand from
# the session, and the solve runs against it. And the check on the player's own figures against the heads-up charts.
HAND = """PokerStars Hand #{i}: Hold'em No Limit ($1/$2 USD) - 2026/01/01 12:00:00 ET
Table 'T' 2-max Seat #1 is the button
Seat 1: Hero ($200 in chips)
Seat 2: {v} ($200 in chips)
Hero: posts small blind $1
{v}: posts big blind $2
*** HOLE CARDS ***
Dealt to Hero [Ah Kd]
Hero: raises $2 to $4
{v}: calls $2
*** FLOP *** [Ks 7d 2c]
{v}: checks
Hero: checks
*** TURN *** [Ks 7d 2c] [9h]
{v}: checks
Hero: checks
*** RIVER *** [Ks 7d 2c 9h] [3s]
{v}: checks
Hero: bets $4
{v}: {end}
*** SUMMARY ***
Board [Ks 7d 2c 9h 3s]"""
# Bo folds 26 of 30 river bets, Cal folds none of 30: together 26 of 60, which is not clear either way against a third
TEXT = "\n\n\n".join(HAND.format(i=i + 1, v="Bo" if i < 30 else "Cal", end="folds" if i < 26 else "calls $4") for i in range(60))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1366, "height": 900}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear(); localStorage.setItem('lockpick.welcomed', '1')"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        await pg.get_by_role("button", name="Paste a hand history").click(); await pg.wait_for_timeout(400)
        await pg.locator("textarea").first.fill(TEXT); await pg.wait_for_timeout(200)
        await pg.get_by_role("button", name="Load", exact=True).click(); await pg.wait_for_timeout(2500)
        await pg.get_by_text("How each player played in this session").click(); await pg.wait_for_timeout(800)
        # ---- the check on your own figures: heads-up, so the reference is the shipped charts
        C = pg.locator("[data-statcheck]")
        if not await C.count(): bad.append("no check on own figures"); print("FAILED", bad, errs); return
        await pg.wait_for_timeout(1500)
        src = flat(await C.locator("[data-statcheck-source]").inner_text()); print("source:", src[:260])
        if "60 heads-up hands dealt to Hero" not in src or "solved heads-up charts" not in src: bad.append("check source line: " + src[:200])
        rows = {await r.get_attribute("data-statcheck-row"): (await r.get_attribute("data-verdict"), flat(await r.inner_text())) for r in await C.locator("[data-statcheck-row]").all()}
        for k, (v, t) in rows.items(): print("  ", k, v, "|", t[:150])
        # Hero raises every small blind: played 100%, raised 100%; both above charts that limp and fold part of the time
        if rows.get("vpip", ("",))[0] != "above" or "100% 60/60" not in rows["vpip"][1]: bad.append("played the hand should be above: " + str(rows.get("vpip")))
        if rows.get("pfr", ("",))[0] != "above": bad.append("raised should be above: " + str(rows.get("pfr")))
        if rows.get("cbet", ("",))[0] != "noref" or rows.get("threeBet", ("",))[0] != "none": bad.append("flop bet has no heads-up reference, and no raise was faced: " + str((rows.get("cbet"), rows.get("threeBet"))))
        depths = [flat(t) for t in await C.locator("[data-statcheck-depth] option").all_inner_texts()]; print("depths:", depths)
        if not depths or "10 to 40 bb" not in depths[0] or "20 bb" not in depths: bad.append("depth list: " + str(depths))
        before = rows["pfr"][1]
        await C.locator("[data-statcheck-depth]").select_option("20"); await pg.wait_for_timeout(300)
        after = flat(await C.locator('[data-statcheck-row="pfr"]').inner_text()); print("pfr at 20 bb:", after[:120])
        if after == before or "33% to 34%" not in after: bad.append("one depth should give a point reference: " + after[:120])
        await C.scroll_into_view_if_needed(); await C.screenshot(path="/tmp/shots/statcheck_hu.png")

        # ---- from a reading to a solve
        P = pg.locator("[data-pool]")
        if await P.locator("[data-pool-solve]").count(): bad.append("the two players together are not clear: no button expected")
        await P.locator("[data-pool-who]").select_option("Bo"); await pg.wait_for_timeout(300)
        btn = P.locator('[data-pool-solve="river"]')
        if await btn.count() != 1: bad.append("no 'Solve against this' on Bo's river reading"); print("FAILED", bad, errs); return
        tip = await btn.get_attribute("title"); print("button says:", tip)
        if "Bo folded 87%" not in tip or "26 of 30" not in tip or "33%" not in tip: bad.append("where the habit came from: " + str(tip))
        await btn.click(); await pg.wait_for_timeout(300)
        note = flat(await pg.locator("[data-pool-set]").inner_text()); print("set:", note)
        if "Folds too easily, river" not in note or "with this habit" not in note: bad.append("set line: " + note)
        await P.scroll_into_view_if_needed(); await pg.locator("[data-pool]").screenshot(path="/tmp/shots/pool_solve_button.png")
        # study the first hand of the session: the habit goes to the opponent in it
        await pg.get_by_role("button", name="Study", exact=True).first.click(); await pg.wait_for_timeout(2500)
        note = flat(await pg.locator("[data-pool-set]").inner_text()); print("set, with a hand:", note)
        if "against Bo" not in note and "against BB" not in note and "then against" not in note: bad.append("set line with a hand loaded: " + note)
        H = pg.locator("[data-pool-habit]")
        if await H.count() != 1: bad.append("step 5 does not show the habit"); print("FAILED", bad, errs); return
        ht = flat(await H.inner_text()); print("step 5:", ht[:330])
        if "From your hands: Folds too easily, river" not in ht or "26 of 30" not in ht or "become folds" not in ht: bad.append("step 5 text: " + ht[:200])
        sel = pg.locator("select").filter(has=pg.locator("option", has_text="No: just the balanced strategy"))
        chosen = flat(await sel.evaluate("e => e.options[e.selectedIndex].text")); print("exploit:", chosen)
        if "Folds too easily, river (from your hands)" not in chosen: bad.append("the opponent was not picked for the habit: " + chosen)
        await H.scroll_into_view_if_needed(); await pg.wait_for_timeout(200); await pg.screenshot(path="/tmp/shots/pool_step5.png")
        wide = await pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 2")
        if wide: bad.append("the page scrolls sideways at 1366")
        # make it a river spot (the turn and river the hand had) so the two solves take seconds, and solve
        deck = pg.locator("button.deck-on"); n0 = await deck.count()
        for card in ["9♥", "3♠"]:
            if n0 < 5: await pg.get_by_role("button", name=card, exact=True).first.click(); await pg.wait_for_timeout(150)
        print("board cards picked:", await pg.locator("button.deck-on").count())
        await pg.get_by_role("button", name="Solve this spot").click()
        for _ in range(80):
            await pg.wait_for_timeout(1000)
            if not await pg.get_by_text("Step 1 of 2").count() and not await pg.get_by_text("Step 2 of 2").count() and await pg.get_by_text("habit applied", exact=False).count() and not await pg.get_by_role("button", name="Solve this spot").count(): break
        await pg.wait_for_timeout(1500)
        body = flat(await pg.locator("body").inner_text())
        i = body.lower().find("folds too easily, river"); print("result page:", body[max(0, i - 160): i + 200] if i >= 0 else body[:300])
        if "folds too easily, river" not in body.lower(): bad.append("the result does not name the measured habit")
        await pg.screenshot(path="/tmp/shots/pool_result.png")
        if errs: bad.append("page errors: " + "; ".join(errs[:3]))
        print("PASSED" if not bad else "FAILED", bad); await b.close(); return
        # "Use the player type instead" takes it off again
        await H.get_by_role("button", name="Use the player type instead").click(); await pg.wait_for_timeout(300)
        if await pg.locator("[data-pool-habit]").count() or await pg.locator("[data-pool-set]").count(): bad.append("the habit was not removed")
        if errs: bad.append("page errors: " + "; ".join(errs[:3]))
        print("PASSED" if not bad else "FAILED", bad); await b.close()
asyncio.run(main())
