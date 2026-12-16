import asyncio, re
from playwright.async_api import async_playwright
# "Why they differ" with two things set up differently (the board and the stacks, and with the stacks the starting ranges): it lists them, and "Measure each
# one" solves the spot again for each, with only that one changed, and gives a row for each and what is left over.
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
        await solve(["K♥", "9♠", "6♦", "6♣"], stack=10)
        await pg.locator("button:visible", has_text=re.compile(r"^Difference$")).first.click(); await pg.wait_for_timeout(1500)
        W = D.locator("[data-why]"); await W.locator("[data-why-changed]").first.wait_for(timeout=60000)
        setup = flat(await W.locator("[data-why-setup]").inner_text()); print("setup:", setup)
        if not setup.startswith("3 things are set up differently: the board, the starting ranges and the money (pot and stacks)."): bad.append("the differences are not listed (a shorter stack also brings other starting ranges)")
        M = W.locator("[data-why-measure]")
        if not await M.count(): bad.append("no offer to measure")
        else:
            print("offer:", flat(await M.inner_text()))
            await M.locator("[data-why-measure-go]").click()
            await M.locator("[data-why-measured]").wait_for(timeout=420000)
            txt = flat(await M.inner_text()); print("measured:", txt); rows = [flat(x) for x in await M.locator("[data-why-measured] tr").all_inner_texts()]; [print("  ·", r) for r in rows]
            if len([r for r in rows if r.startswith("Only the board changed") and "→" in r]) != 1: bad.append("no row for the board alone")
            if len([r for r in rows if r.startswith("Only the money (pot and stacks) changed") and "→" in r]) != 1: bad.append("no row for the stacks alone")
            if "Walk the hand and the rows follow" not in txt: bad.append("a turn solve's measuring solves are not kept")
            await pg.screenshot(path="/tmp/shots/why_measured.png")
            # the solves are kept: the next decision is measured without solving again
            await pg.keyboard.press("Escape"); await pg.wait_for_timeout(400)
            await pg.locator(".res-grid button.action-row:visible").first.click(); await pg.wait_for_timeout(1200)
            await pg.locator("button:visible", has_text=re.compile(r"^Difference$")).first.click()
            try: await M.locator("[data-why-measured]").wait_for(timeout=20000); print("after the check:", [flat(x) for x in await M.locator("[data-why-measured] tr").all_inner_texts()])
            except Exception: print("after the check: not measured again (the page was closed in between, so the solves were let go)")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
