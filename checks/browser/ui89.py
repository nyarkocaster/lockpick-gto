import asyncio, re, sys, time
from playwright.async_api import async_playwright
# The early look: a solve started by hand opens once it is within 1% of the pot and goes on sharpening to its target.
# Meanwhile the first street can be read, later streets and the tools wait, and the page updates by itself.
# usage: ui89.py [stack in bb] [full|stop]   full: let it finish by itself; stop: Stop here, then a new solve over a sharpening
STACK = sys.argv[1] if len(sys.argv) > 1 else "20"
MODE = sys.argv[2] if len(sys.argv) > 2 else "full"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1600, "height": 950}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear(); localStorage.setItem('lockpick.welcomed', '1')"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        async def setup():
            await pg.get_by_role("button", name="Tournament").click(); await pg.get_by_role("button", name="Heads-up", exact=True).click(); await pg.wait_for_timeout(500)
            await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(500)
            i = pg.locator("label.field", has_text="Usual stack").locator("input"); await i.fill(STACK); await i.dispatch_event("change"); await pg.wait_for_timeout(600)
            await pg.get_by_role("button", name="Raise and one call", exact=True).click(); await pg.wait_for_timeout(400)
            await pg.get_by_role("button", name="Clear", exact=True).click()
            for c in ["K♥", "9♠", "6♦"]: await pg.get_by_role("group", name="Board cards").get_by_role("button", name=c, exact=True).click()
            await pg.wait_for_timeout(1500)
        sharp = pg.locator("[data-sharp]"); rows = pg.locator(".res-grid button.action-row:visible")
        async def solve_to_early(limit=240):
            t0 = time.time(); await pg.get_by_role("button", name="Solve this spot").click()
            while time.time() - t0 < limit:
                await pg.wait_for_timeout(250)
                if await rows.count(): return time.time() - t0
            return None
        # ---------- 1: the result opens early
        await setup(); te = await solve_to_early()
        if te is None: bad.append("no result"); print("FAILED", bad); return
        early = await sharp.count() > 0
        print(f"result on screen after {te:.0f}s; early look: {early}")
        if not early: bad.append("the result did not open as an early look")
        elif MODE == "stop":
            # ---------- 3: Stop here keeps what there is and opens everything
            await pg.wait_for_timeout(3000); await sharp.get_by_role("button", name="Stop here").click(); t0 = time.time()
            while await sharp.count() and time.time() - t0 < 60: await pg.wait_for_timeout(250)
            print(f"Stop here: strip gone after {time.time() - t0:.1f}s; rows {await rows.count()}")
            if await sharp.count(): bad.append("Stop here did not end the sharpening")
            await pg.wait_for_timeout(800)
            dis = await pg.evaluate("() => [...document.querySelectorAll('[data-toolrow] button')].map(b => b.disabled)")
            if any(dis[:2]): bad.append("tools stayed off after Stop here")
            for _ in range(2): await rows.first.click(); await pg.wait_for_timeout(700)
            deck = pg.locator("button.deck-btn:visible:not([disabled])"); await deck.first.click(); await pg.wait_for_timeout(1500)
            print("  after a turn card:", await rows.count(), "action rows")
            if not await rows.count(): bad.append("a turn card did not open after Stop here")
            await pg.screenshot(path="/tmp/shots/early_stopped.png")
            # ---------- 4: a new solve started over a sharpening
            global STACK
            await pg.get_by_role("button", name="New spot").first.click(); await pg.wait_for_timeout(800)
            te = await solve_to_early()
            if te is None or not await sharp.count(): bad.append("second solve did not open early")
            else:
                await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(600)
                i = pg.locator("label.field", has_text="Usual stack").locator("input"); await i.fill("8"); await i.dispatch_event("change"); await pg.wait_for_timeout(1500)
                t0 = time.time(); await pg.get_by_role("button", name="Solve this spot").click(); ok = False
                while time.time() - t0 < 120:
                    await pg.wait_for_timeout(500)
                    if await rows.count() and not await pg.locator("[role=progressbar]:visible").count(): ok = True; break
                body = flat(await pg.locator("body").inner_text())
                print(f"a new solve over a sharpening: result {ok} after {time.time() - t0:.0f}s; tabs: {await pg.locator('[role=tab]:visible').count()}")
                if not ok: bad.append("a new solve over a sharpening did not finish"); print(body[:400])
                await pg.screenshot(path="/tmp/shots/early_over.png")
        else:
            print("  banner:", flat(await sharp.inner_text())[:260])
            await pg.screenshot(path="/tmp/shots/early_look.png")
            t0 = time.time()
            # tools wait
            dis = await pg.evaluate("() => [...document.querySelectorAll('[data-toolrow] button')].map(b => b.disabled)")
            print("  tools disabled:", dis)
            if not dis or not all(dis): bad.append("the tools are not held back during sharpening")
            # the first street reads: take the first action, then back
            first = flat(await rows.first.inner_text())[:40]; await rows.first.click(); await pg.wait_for_timeout(900)
            n2 = await rows.count(); cards = await pg.locator("[data-pick-card]:visible, .card-pick:visible").count()
            print(f"  after '{first}': {n2} action rows, sharpening still {await sharp.count() > 0}")
            # walk on by first actions until a card is asked for or the hand ends
            for _ in range(6):
                if not await rows.count(): break
                await rows.first.click(); await pg.wait_for_timeout(700)
            deck = pg.locator("button.deck-btn:visible:not([disabled])")
            if await deck.count():
                await deck.first.click(); await pg.wait_for_timeout(900)
                if await sharp.count() and not await pg.locator("[data-sharp-note]").count(): bad.append("a turn card during sharpening gave no word why it waits")
                if await sharp.count() and not await deck.count(): bad.append("the card picker did not stay after a turn card was asked for early")
            elif await sharp.count(): bad.append("did not reach the turn card picker during sharpening")
            body = flat(await pg.locator("body").inner_text())
            note = flat(await pg.locator("[data-sharp-note]").first.inner_text()) if await pg.locator("[data-sharp-note]").count() else ""
            print("  walked to:", re.findall(r"(Pick the turn[^.]*\.|turn card[^.]*\.)", body)[:2], "| note:", note)
            await pg.screenshot(path="/tmp/shots/early_walk.png")
            # ---------- 2: it finishes by itself
            while await sharp.count() and time.time() - t0 < 400: await pg.wait_for_timeout(500)
            td = time.time() - t0
            if await sharp.count(): bad.append("the sharpening did not finish")
            head = flat(await pg.locator("header, .res-head, body").first.inner_text())
            acc = re.search(r"±\s*([\d.]+)%", head); print(f"sharpened {td:.0f}s after the early look (early at {te:.0f}s, done at {te + td:.0f}s); accuracy shown: {acc.group(0) if acc else '?'}")
            if not acc or float(acc.group(1)) > 0.5: bad.append("the page does not show the target accuracy after sharpening")
            await pg.wait_for_timeout(800)
            dis = await pg.evaluate("() => [...document.querySelectorAll('[data-toolrow] button')].map(b => b.disabled)"); print("  tools disabled after:", dis)
            if any(dis[:2]): bad.append("Practice or Difference stayed off after sharpening")
            await pg.screenshot(path="/tmp/shots/early_done.png")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
