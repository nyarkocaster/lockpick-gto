import asyncio, re, sys
from playwright.async_api import async_playwright
# A habit read off the hands, solved against in a three-player river spot.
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
        P = pg.locator("[data-pool]")
        await P.locator("[data-pool-who]").select_option("Bo"); await pg.wait_for_timeout(300)
        await P.locator('[data-pool-solve="river"]').click(); await pg.wait_for_timeout(300)
        await pg.get_by_role("button", name="Raise, two callers").click(); await pg.wait_for_timeout(1500)
        while await pg.locator("button.deck-on").count(): await pg.locator("button.deck-on").first.click(); await pg.wait_for_timeout(100)
        for card in ["K♠", "7♦", "2♣", "9♥", "3♠"]:
            await pg.get_by_role("button", name=card, exact=True).first.click(); await pg.wait_for_timeout(120)
        H = pg.locator("[data-pool-habit]")
        if await H.count() != 1: bad.append("step 5 does not show the habit in a three-player spot"); print("FAILED", bad, errs); return
        sel = pg.locator("select").filter(has=pg.locator("option", has_text="No: just the balanced strategy"))
        opts = [flat(t) for t in await sel.locator("option").all_inner_texts()]; print("exploit options:", opts)
        chosen = flat(await sel.evaluate("e => e.options[e.selectedIndex].text")); print("chosen:", chosen)
        if len(opts) != 3 or "Folds too easily, river (from your hands)" not in chosen: bad.append("two opponents to choose from, one picked: " + str(opts))
        await pg.get_by_role("button", name="Solve this spot").click()
        done = False
        for _ in range(95):
            await pg.wait_for_timeout(1000)
            t = flat(await pg.locator("body").inner_text())
            if "Step 1 of 2" not in t and "Step 2 of 2" not in t and "New spot" in t and "Normal strategy" in t: done = True; break
        await pg.wait_for_timeout(1500)
        body = flat(await pg.locator("body").inner_text()); i = body.find("Normal strategy"); print("result page:", body[max(0, i - 40): i + 330])
        if "habit" not in body[max(0, i): i + 400].lower(): bad.append("the result does not show a solve against the habit")
        if not done: bad.append("the three-player solve against the habit did not finish in time")
        await pg.screenshot(path="/tmp/shots/pool_result3.png")
        if errs: bad.append("page errors: " + "; ".join(errs[:3]))
        print("PASSED" if not bad else "FAILED", bad); await b.close()
asyncio.run(main())
