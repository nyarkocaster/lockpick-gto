import asyncio
from playwright.async_api import async_playwright
# Write a hand: the ante and straddle boxes. What they write is read back by loading the hand.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1600, "height": 1000}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear(); localStorage.setItem('lockpick.welcomed', '1')"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        await pg.get_by_role("button", name="Paste a hand history").click(); await pg.wait_for_timeout(400)
        panel = pg.locator("section.panel", has_text="Load a hand you played"); box = pg.get_by_label("Hand history text")
        await panel.locator("[data-writer-open]").click(); await pg.wait_for_timeout(400); W = panel.locator("[data-writer]")
        async def act(street, seat, what, amount=None):
            await W.locator(f'[data-w-seat="{street}"]').select_option(seat)
            if amount is not None: await W.locator(f'[data-w-amount="{street}"]').fill(str(amount))
            await W.locator(f'[data-w-do="{street}-{what}"]').click()
        await W.locator("[data-w-cards]").click()
        for c in ["Ah", "Qh"]: await W.locator(f'[data-w-card="{c}"]').click()
        await W.locator("[data-w-ante]").fill("0.5"); await W.locator("[data-w-straddle]").fill("4"); await pg.wait_for_timeout(200)
        t = flat(await W.locator("[data-w-text]").inner_text()); print(t)
        if ", ante 0.5, straddle 4," not in t: bad.append("the ante and the straddle are not written on the first line")
        await W.locator("[data-w-antekind]").select_option("bb"); await W.locator("[data-w-straddleseat]").select_option("BTN"); await pg.wait_for_timeout(200)
        t = flat(await W.locator("[data-w-text]").inner_text()); print(t)
        if ", bb ante 0.5, BTN straddle 4," not in t: bad.append("a big blind ante and a button straddle are not written")
        # heads-up has no straddle box, and none is written
        await W.locator("[data-w-size]").select_option("2"); await pg.wait_for_timeout(200)
        if await W.locator("[data-w-straddle]").count() or "straddle" in flat(await W.locator("[data-w-text]").inner_text()): bad.append("a straddle is offered or written heads-up")
        await W.locator("[data-w-size]").select_option("6"); await W.locator("[data-w-straddleseat]").select_option(""); await W.locator("[data-w-antekind]").select_option("each"); await pg.wait_for_timeout(200)
        # a whole hand with a straddle, added and loaded
        await W.locator("[data-w-hero]").select_option("BTN")
        await act("pre", "BTN", "bet", 14); await act("pre", "BB", "call")
        await W.locator('[data-w-board="flop"]').click()
        for c in ["Kh", "7h", "2c"]: await W.locator(f'[data-w-card="{c}"]').click()
        await act("flop", "BB", "check"); await act("flop", "BTN", "bet", 12); await act("flop", "BB", "fold")
        prob = flat(await W.locator("[data-w-problem]").inner_text()) if await W.locator("[data-w-problem]").count() else ""
        print("text:", flat(await W.locator("[data-w-text]").inner_text()), "| problem:", prob or "none")
        if prob: bad.append("the straddled hand is not accepted: " + prob)
        else:
            await W.locator("[data-w-add]").click(); await pg.wait_for_timeout(300); await pg.get_by_role("button", name="Load", exact=True).click(); await pg.wait_for_timeout(1500)
            page = flat(await panel.inner_text())
            if "could not be read" in page or await panel.locator("[data-hh-error]").count(): bad.append("the written hand with a straddle and an ante did not load")
            print("loaded:", page[:200])
        await pg.screenshot(path="/tmp/shots/writer_straddle.png")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
