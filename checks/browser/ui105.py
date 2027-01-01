import asyncio
from playwright.async_api import async_playwright
# Rules: the spot map, the rule on a spot, and the narrower rules built on it.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1366, "height": 900}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear(); localStorage.setItem('lockpick.welcomed', '1')"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        await pg.get_by_role("button", name="Rules", exact=True).click(); await pg.wait_for_timeout(600)
        M = pg.locator("[data-rulemap]")
        if not await M.count(): print("FAILED no map", errs); return
        if "126 spots" not in await M.locator("[data-spotcount]").inner_text(): bad.append("spot count")
        # the flop is open, the turn and river wait for a choice
        if await M.locator('[data-col="flop"] [data-spot]').count() != 6: bad.append("flop does not list six decisions")
        if not await M.locator('[data-closed="turn"]').count() or not await M.locator('[data-closed="river"]').count(): bad.append("turn and river should wait for a choice")
        has = await M.locator('[data-col="flop"] [data-spot][data-has="1"]').count(); print("flop spots with a rule:", has)
        if has != 2: bad.append(f"two flop spots should have a rule, got {has}")
        if await M.locator("[data-sofar]").count() != 4: bad.append("four rules so far")
        # a spot with no rule says so
        await M.locator('[data-spot="flop:facing_raise"]').click(); await pg.wait_for_timeout(200)
        if not await M.locator("[data-picked-none]").count(): bad.append("an empty spot should say no rule is written")
        # walk to the river spot
        await M.locator('[data-end="flop:ip_bet_called"]').click(); await pg.wait_for_timeout(200)
        if await M.locator('[data-col="turn"] [data-spot]').count() != 6: bad.append("the turn did not open")
        if await M.locator("[data-picked]").count() and "Flop:" not in await M.locator("[data-picked]").inner_text(): bad.append("the flop spot picked should still stand")
        await M.locator('[data-end="turn:checked_through"]').click(); await pg.wait_for_timeout(200)
        await M.locator('[data-spot="river:ip_checked_to"]').click(); await pg.wait_for_timeout(200)
        t = flat(await M.locator("[data-picked]").inner_text()); print("picked:", t[:230])
        if "Flop: check, bet, call · Turn: checked through · River: in position, checked to" not in t or "which hands bet" not in t: bad.append("picked card: " + t[:200])
        if "4 questions" not in t: bad.append("the first rule leaves four questions open")
        await pg.screenshot(path="/tmp/shots/rules_map.png")
        await M.locator("[data-open-rule]").click(); await pg.wait_for_timeout(500)
        V = pg.locator("[data-ruleview]")
        if await V.get_attribute("data-rule") != "river-bluff-ip-after-check-through": bad.append("the rule did not open")
        if await V.locator('[data-chain] [data-state="own"]').count() != 8 or await V.locator('[data-chain] [data-state="same"]').count(): bad.append("a base rule shows its own eight bubbles")
        asks = [await x.get_attribute("data-ask") for x in await V.locator("[data-ask]").all()]; print("asks:", asks)
        if asks != ["What size?", "Which hands with nothing become the bluffs?", "Which boards change it?"]: bad.append("questions: " + str(asks))
        if await V.locator("[data-open-ask]").count() != 1: bad.append("one question with no rule yet")
        await pg.screenshot(path="/tmp/shots/rules_rule.png")
        # one level deeper
        await V.locator('[data-child="river-size-ip-after-check-through"]').click(); await pg.wait_for_timeout(400)
        own = await V.locator('[data-chain] [data-state="own"]').count(); same = await V.locator('[data-chain] [data-state="same"]').count(); print("size rule: own", own, "same", same)
        if (own, same) != (3, 5): bad.append(f"the size rule should add three bubbles and carry five, got {own} and {same}")
        ct = flat(await V.locator("[data-chain]").inner_text())
        if "added here" not in ct.lower() or "The rule above: Bet strong hands" not in ct or "same as the rule above" not in ct: bad.append("the chart should mark what is added and what is the same")
        if "25%" not in ct or "34%" not in ct: bad.append("the price figures are missing: " + ct[:300])
        await pg.screenshot(path="/tmp/shots/rules_deeper.png")
        # two levels down, and back up by the trail
        await V.locator('[data-child="river-size-short-stack-ip-after-check-through"]').click(); await pg.wait_for_timeout(400)
        if "under twice the pot" not in await V.locator("[data-rule-title]").inner_text(): bad.append("the rule two levels down did not open")
        if await V.locator("[data-crumb]").count() != 2: bad.append("the trail should name both rules above")
        if not await V.locator("[data-no-questions]").count(): bad.append("a rule with nothing under it should say so")
        await V.locator("[data-rule-up]").click(); await pg.wait_for_timeout(300)
        if await V.get_attribute("data-rule") != "river-size-ip-after-check-through": bad.append("back to the rule above")
        await V.locator('[data-crumb="river-bluff-ip-after-check-through"]').click(); await pg.wait_for_timeout(300)
        await V.locator('[data-child="river-which-bluffs-ip-after-check-through"]').click(); await pg.wait_for_timeout(300)
        if not await V.locator("[data-tried]").count() or "straight draw" not in await V.locator("[data-tried]").inner_text(): bad.append("what was tried and earned no rule should be listed")
        # back to the map: it is as it was left
        await V.locator("[data-crumb-map]").click(); await pg.wait_for_timeout(300)
        if not await M.count() or "which hands bet" not in await M.locator("[data-picked]").inner_text(): bad.append("the map should come back as it was left")
        # the other kinds of pot have no rules yet
        await M.locator('[data-pot="pot:limped"]').click(); await pg.wait_for_timeout(200)
        if not await M.locator("[data-sofar-none]").count() or await M.locator('[data-spot][data-has="1"]').count(): bad.append("a limped pot has no rules yet")
        await M.locator('[data-pot="pot:raised"]').click(); await pg.wait_for_timeout(200)
        # a rule opened from the list of rules so far: the flop one, with two rules under one question
        await M.locator('[data-sofar="flop-bet-ip-checked-to"]').click(); await pg.wait_for_timeout(200); await M.locator("[data-open-rule]").click(); await pg.wait_for_timeout(300)
        if await V.locator('[data-ask="Which flops change it?"] [data-child]').count() != 2: bad.append("two flop rules under one question")
        await pg.screenshot(path="/tmp/shots/rules_flop.png")
        await b.close(); print("PASSED" if not bad and not errs else "FAILED", bad, errs)
asyncio.run(main())
