import asyncio, re
# "Why they differ" on the Difference page: with another turn card it names the boards and the kinds of hand the
# change comes from; with a lock it says the two are one spot with and without the locks and gives the locked
# player's new play as the reason, marked as going the way the change went. No reply is read at a play that one solve
# never makes.
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1700, "height": 1050}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(1500)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1200)
        flat = lambda s: " ".join(s.split())
        async def solve(cards, stack=None):
            await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(500)
            if stack:
                i = pg.locator("label.field", has_text="Usual stack").locator("input"); await i.fill(str(stack)); await i.dispatch_event("change"); await pg.wait_for_timeout(600)
                await pg.get_by_role("button", name="Raise and one call", exact=True).click(); await pg.wait_for_timeout(400)
            await pg.get_by_role("button", name="Clear", exact=True).click()
            for c in cards: await pg.get_by_role("button", name=c, exact=True).click()
            await pg.wait_for_timeout(2000); await pg.get_by_role("button", name="Solve this spot").click()
            await pg.wait_for_timeout(1500)
            await pg.wait_for_function("() => [...document.querySelectorAll('.res-grid button.action-row')].some(e => e.offsetParent !== null) && ![...document.querySelectorAll('button')].some(e => e.offsetParent !== null && /Stop/.test(e.innerText) && e.classList.contains('btn-solve'))", timeout=400000); await pg.wait_for_timeout(1500)
        D = pg.locator("[data-diff]:visible")
        async def why(tag, pick=None):
            await pg.locator("button:visible", has_text=re.compile(r"^Difference$")).first.click(); await pg.wait_for_timeout(1500)
            if pick: await D.get_by_label("What to compare this decision with").select_option(pick); await pg.wait_for_timeout(800)
            W = D.locator("[data-why]")
            for _ in range(40):
                if await W.locator("[data-why-changed]").count(): break
                await pg.wait_for_timeout(500)
            if not await W.locator("[data-why-changed]").count(): bad.append(f"{tag}: no explanation"); await pg.keyboard.press("Escape"); return None
            out = {"setup": flat(" ".join(await W.locator("[data-why-setup]").all_inner_texts())), "changed": [flat(x) for x in await W.locator("[data-why-changed]").all_inner_texts()], "reasons": [flat(x) for x in await W.locator("[data-why-reason]").all_inner_texts()], "hands": [flat(x) for x in await W.locator("[data-why-hands] li").all_inner_texts()]}
            print(f"\n=== {tag}"); print(" changed:", out["changed"]); print(" setup:", out["setup"]); [print("  ·", r[:210]) for r in out["reasons"]]; print(" hands:", out["hands"])
            await pg.screenshot(path=f"/tmp/shots/why_{tag.split()[0]}.png")
            await pg.keyboard.press("Escape"); await pg.wait_for_timeout(400); return out
        await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Tournament").click(); await pg.get_by_role("button", name="Heads-up", exact=True).click(); await pg.wait_for_timeout(500)
        byhand = pg.get_by_role("button", name="Set the actions and ranges by hand instead")
        if await byhand.count(): await byhand.click()
        await solve(["K♥", "9♠", "6♦", "4♣"])
        await solve(["K♥", "9♠", "6♦", "6♣"])
        w = await why("boards: the turn pairs the board, against a blank")
        if w:
            if not any("The boards differ" in r and "K♥ 9♠ 6♦ 6♣ here" in r and "K♥ 9♠ 6♦ 4♣ there" in r and "paired only here" in r for r in w["reasons"]): bad.append("boards: the two boards are not named")
            if not w["hands"]: bad.append("boards: no kinds of hand listed")
            if not w["setup"].startswith("The only difference in the setup is the board, so all of the change comes from it"): bad.append("boards: it does not say the board is the only thing set up differently")
            if any("You (" in x for x in w["changed"] + w["reasons"]): bad.append("a sentence still says 'You (seat) has'")
        # a lock on this result: the Button always bets when checked to
        await pg.locator(".res-grid button.action-row:visible").first.click(); await pg.wait_for_timeout(1200)
        await pg.locator("details:visible > summary", has_text="node lock").click(); await pg.wait_for_timeout(900)
        boxes = pg.locator("details:visible input[type=number][aria-label$=' percent']"); k = await boxes.count()
        for q in range(k): await boxes.nth(q).fill("100" if q == 1 else "0")
        await pg.get_by_role("button", name="Add this lock").click(); await pg.wait_for_timeout(500)
        await pg.locator("button.btn-solve:visible", has_text="Solve again").click()
        await pg.wait_for_function("() => ![...document.querySelectorAll('button.btn-solve')].some(e => e.offsetParent !== null && /Solving again/.test(e.innerText))", timeout=400000); await pg.wait_for_timeout(1500)
        await pg.locator(".tile:visible").nth(1).click(); await pg.wait_for_timeout(1000)
        w = await why("lock: the button always bets when checked to", pick="own")
        if w:
            r = w["reasons"]
            if not w["setup"].startswith("The only difference in the setup is"): bad.append("lock: it does not say the lock is the only difference")
            chk = [x for x in r if "After a check, Button bets" in x and "100% here" in x]
            if not chk: bad.append("lock: the bet after a check is not given as a reason")
            elif "same way in both" not in w["changed"][0] and "The change in play goes this way" not in chk[0]: bad.append("lock: the reason is not marked as going the way of the change")
            if any("Facing" in x and "0% here" in x for x in r): bad.append("lock: a reply is read at a bet the locked solve never makes")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
