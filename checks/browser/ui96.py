import asyncio, re, sys
from playwright.async_api import async_playwright
# Readings of betting and raising, set against a rule of thumb, and the habit they make.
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
        if await P.locator("[data-pool-others]").count(): bad.append("Bo and Cal never had the chance to bet when checked to: nothing expected for everyone but you")
        # Hero bet the river all 60 times it was checked to, and never bet the flop or turn when checked to
        await P.locator("[data-pool-who]").select_option("Hero"); await pg.wait_for_timeout(300)
        rows = {await r.get_attribute("data-pool-other"): flat(await r.inner_text()) for r in await P.locator("[data-pool-other]").all()}
        for k, v in rows.items(): print(k, "|", v[:200])
        if "river:bets_checked_to:more" not in rows or "60 of 60" not in rows.get("river:bets_checked_to:more", "") or "rule of thumb" not in rows.get("river:bets_checked_to:more", ""): bad.append("river betting not read as too often: " + str(list(rows)))
        if "flop:bets_checked_to:less" not in rows: bad.append("flop checking not read as rarely bets: " + str(list(rows)))
        btn = P.locator('[data-pool-solve="river:bets_checked_to"]'); tip = await btn.get_attribute("title"); print("button says:", tip)
        if "become bets" not in (tip or "") or "90%" not in (tip or ""): bad.append("habit source: " + str(tip))
        await btn.click(); await pg.wait_for_timeout(300)
        note = flat(await pg.locator("[data-pool-set]").inner_text()); print("set:", note)
        if "Bets too often when checked to, river" not in note: bad.append("set line: " + note)
        await P.scroll_into_view_if_needed(); await P.screenshot(path="/tmp/shots/pool_others.png")
        if await pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 2"): bad.append("the page scrolls sideways at 1366")
        if errs: bad.append("page errors: " + "; ".join(errs[:3]))
        print("PASSED" if not bad else "FAILED", bad); await b.close()
asyncio.run(main())
