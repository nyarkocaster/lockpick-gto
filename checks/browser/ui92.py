import asyncio, re, sys
from playwright.async_api import async_playwright
# What the pool does facing a bet, counted from a pasted session: the table, the readings, and one player by name.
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
        if not await P.count(): bad.append("no pool section"); print("FAILED", bad, errs); return
        river = flat(await P.locator('[data-pool-row="river"]').inner_text()); print("river:", river)
        if "60" not in river or "43% 26/60" not in river or "33%" not in river or "50% pot" not in river: bad.append("river row figures: " + river)
        rd = P.locator("[data-pool-readings] li").nth(2); v = await rd.get_attribute("data-pool-reading"); print("everyone but you:", v, "|", flat(await rd.inner_text())[:160])
        if v != "close": bad.append("the two players together should read as not clear: " + str(v))
        opts = [flat(t) for t in await P.locator("[data-pool-who] option").all_inner_texts()]; print("whose play:", opts)
        if not any(o.startswith("Bo") for o in opts) or not any("(you)" in o for o in opts): bad.append("players missing from the list")
        await P.locator("[data-pool-who]").select_option("Bo"); await pg.wait_for_timeout(300)
        v = await rd.get_attribute("data-pool-reading"); t = flat(await rd.inner_text()); print("Bo:", v, "|", t[:230])
        if v != "folds_more" or "Folds too easily" not in t or "87%" not in t: bad.append("Bo should read as folding too much")
        await P.locator("[data-pool-who]").select_option("Cal"); await pg.wait_for_timeout(300)
        v = await rd.get_attribute("data-pool-reading"); t = flat(await rd.inner_text()); print("Cal:", v, "|", t[:230])
        if v != "folds_less" or "Pays you off on the river" not in t: bad.append("Cal should read as calling too much")
        await P.locator("[data-pool-who]").select_option("Hero"); await pg.wait_for_timeout(300)
        r = flat(await P.locator('[data-pool-row="river"]').inner_text()); print("Hero river:", r)
        if "100% 60/60" not in r: bad.append("Hero bets every river when checked to: " + r)
        await P.locator("[data-pool-who]").select_option("Bo"); await pg.wait_for_timeout(300)
        await P.scroll_into_view_if_needed(); await pg.wait_for_timeout(300)
        await P.screenshot(path="/tmp/shots/pool_bo.png")
        wide = await pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 2")
        if wide: bad.append("the page scrolls sideways at 1366")
        if errs: bad.append("page errors: " + "; ".join(errs[:3]))
        print("PASSED" if not bad else "FAILED", bad); await b.close()
asyncio.run(main())
