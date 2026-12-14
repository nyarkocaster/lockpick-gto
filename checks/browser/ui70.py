import asyncio, re
from playwright.async_api import async_playwright
# Blockers on a three-player result: after a bet, the chance that both other players fold, how each card in the
# bettor's hand moves it, and the same figures read off the result itself by following the line.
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
        await pg.get_by_role("tab", name="Range details").click(); await pg.wait_for_timeout(600)
        B = pg.locator("[data-blockers3]:visible")
        if not await B.count(): bad.append("no Blockers panel"); print(bad); return
        opts = [flat(await x.inner_text()) for x in await B.locator("select option").all()]; print("bets offered:", opts)
        await B.get_by_role("button", name="Show blockers").click()
        await B.locator("[data-b3-base]").wait_for(timeout=60000)
        base = flat(await B.locator("[data-b3-base]").inner_text()); print("base:", base)
        nums = [float(x) for x in re.findall(r"([\d.]+)%", base)]
        if len(nums) < 4: bad.append("the base line lacks its figures")
        else:
            allf, one, then, two = nums[:4]
            if abs(allf - one * then / 100) > 0.15: bad.append(f"everyone folds {allf} is not {one} x {then}")
        cards = [flat(await x.inner_text()) for x in await B.locator("[data-b3-card]").all()]; print("cards:", cards[:5], "|", cards[5:])
        if len(cards) != 10: bad.append(f"{len(cards)} cards listed, not 10")
        ups = [float(re.search(r"([\d.]+)%", c).group(1)) for c in cards[:5]]; downs = [float(re.search(r"([\d.]+)%", c).group(1)) for c in cards[5:]]
        if nums and not (min(ups) >= nums[0] - 0.05 and max(downs) <= nums[0] + 0.05): bad.append("the good cards do not beat the average, or the bad ones do not trail it")
        print("own hands:", flat(await B.locator("p", has_text="own range").inner_text())[:160])
        await B.scroll_into_view_if_needed(); await pg.screenshot(path="/tmp/shots/three_blockers.png")
        # the same two figures from the result: follow the bet, read the fold; follow the fold, read the next fold
        chosen = await B.locator("select").evaluate("e => e.options[e.selectedIndex].text")
        await pg.get_by_role("tab", name="Overview").click()
        await pg.locator("button.action-row:visible", has_text=chosen).first.click(); await pg.wait_for_timeout(1500)
        row = pg.locator("button.action-row:visible", has_text="Fold").first; t1 = flat(await row.inner_text()); f1 = float(re.search(r"([\d.]+)%", t1).group(1))
        await row.click(); await pg.wait_for_timeout(1500)
        t2 = flat(await pg.locator("button.action-row:visible", has_text="Fold").first.inner_text()); f2 = float(re.search(r"([\d.]+)%", t2).group(1))
        print("from the result: first folds", f1, "| then the second folds", f2)
        if nums and (abs(f1 - nums[1]) > 1.0 or abs(f2 - nums[2]) > 1.0): bad.append(f"the panel says {nums[1]} and {nums[2]}, the result says {f1} and {f2}")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
