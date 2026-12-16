import asyncio, re
from playwright.async_api import async_playwright
# Typed hands: a session typed in the short notation is listed, a hand with a mistake says which line, one hand
# loads into the setup, "Write a hand" builds the same text by clicking, and the leak finder reviews the session.
SESSION = """session: 1/2, 6 players, 200 effective

hero BTN AhQh
CO 6, BTN call
flop Kh 7h 2c: CO 8, BTN call
turn 4s: CO 20, BTN call
river 9h: CO check, BTN 45, CO call

hero BB 7c7d
BTN 5, BB call
flop 7s 5d 2c: BB check, BTN 6, BB raise 20, BTN call
turn Kd: BB 2/3 pot, BTN fold

hero CO JsTs
CO 6, BTN call
flop Qs 9d 2h: CO 10, BTN 5
"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1500, "height": 1300}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        await pg.get_by_role("button", name="Paste a hand history").click(); await pg.wait_for_timeout(400)
        box = pg.get_by_label("Hand history text"); await box.fill(SESSION); await pg.get_by_role("button", name="Load", exact=True).click(); await pg.wait_for_timeout(1200)
        panel = pg.locator("section.panel", has_text="Load a hand you played")
        head = flat(await panel.locator("p", has_text="hands in this session").inner_text()); print(head[:160])
        if not head.startswith("3 hands in this session. 2 can be studied"): bad.append("the typed session is not listed as 3 hands, 2 to study")
        pr = [flat(x) for x in await panel.locator("[data-hh-problems] li").all_inner_texts()]; print(pr)
        if not (len(pr) == 1 and pr[0].startswith("Hand 3 could not be read. Line 4") and "already in front" in pr[0]): bad.append("the hand with a mistake is not named with its line")
        rows = [flat(x) for x in await panel.locator("table").first.locator("tbody tr").all_inner_texts()]; print(rows)
        # one hand into the setup
        await panel.get_by_role("button", name="Study", exact=True).first.click(); await pg.wait_for_timeout(1500)
        done = flat(await panel.locator("span", has_text="Loaded").first.inner_text()); print(done)
        if "Typed hand" not in done: bad.append("the typed hand did not load into the setup")
        await pg.screenshot(path="/tmp/shots/typed_session.png")
        # Write a hand: by clicking
        await box.fill(""); await panel.locator("[data-writer-open]").click(); await pg.wait_for_timeout(400)
        W = panel.locator("[data-writer]")
        await W.locator("[data-w-cards]").click()
        for c in ["Ah", "Qh"]: await W.locator(f'[data-w-card="{c}"]').click()
        async def act(street, seat, what, amount=None):
            await W.locator(f'[data-w-seat="{street}"]').select_option(seat)
            if amount is not None: await W.locator(f'[data-w-amount="{street}"]').fill(str(amount))
            await W.locator(f'[data-w-do="{street}-{what}"]').click()
        await act("pre", "CO", "bet", 6); nxt = await W.locator('[data-w-seat="pre"]').input_value()
        if nxt != "BTN": bad.append(f"after the cutoff the button is not offered next ({nxt})")
        await act("pre", "BTN", "call")
        await W.locator('[data-w-board="flop"]').click()
        for c in ["Kh", "7h", "2c"]: await W.locator(f'[data-w-card="{c}"]').click()
        await pg.wait_for_timeout(300); first = await W.locator('[data-w-seat="flop"]').input_value()
        if first != "CO": bad.append(f"the flop does not start with the first seat still in ({first})")
        await act("flop", "CO", "bet", 8); await act("flop", "BTN", "call")
        text = await W.locator("[data-w-text]").inner_text(); print(repr(text))
        if text.strip() != "1/2, 6 players, 200 effective, hero BTN AhQh\nCO 6, BTN call\nflop Kh 7h 2c: CO 8, BTN call": bad.append("the written hand is not the expected text")
        # a mistake in the form is said at once
        await act("flop", "CO", "check"); await pg.wait_for_timeout(300)
        prob = flat(await W.locator("[data-w-problem]").inner_text()) if await W.locator("[data-w-problem]").count() else ""; print("problem:", prob)
        if not prob.startswith("The flop: CO acts here, but the betting on this street was over"): bad.append("a check after a called bet is not caught in the form")
        await W.get_by_label("Remove CO check").click(); await pg.wait_for_timeout(200)
        await pg.screenshot(path="/tmp/shots/typed_writer.png")
        await W.locator("[data-w-add]").click(); await pg.wait_for_timeout(1500)
        val = await box.input_value(); done = flat(await panel.locator("span", has_text="Loaded").first.inner_text()) if await panel.locator("span", has_text="Loaded").count() else ""
        print("box:", repr(val[:60]), "|", done)
        if "hero BTN AhQh" not in val or "Typed hand" not in done: bad.append("the written hand was not added to the box and loaded")
        # the guide
        await panel.locator("[data-guide-open]").click(); await pg.wait_for_timeout(300)
        if not await panel.locator("[data-hand-guide]", has_text="Review the whole session in one go").count(): bad.append("the step-by-step guide does not open")
        await panel.locator("[data-guide-open]").click()
        # the leak finder over the typed session
        await box.fill(SESSION); await pg.get_by_role("button", name="Load", exact=True).click(); await pg.wait_for_timeout(1200)
        L = panel.locator("[aria-label='Leak finder']"); await L.locator("#leak-simple").check(); await L.get_by_role("button", name="Start").click()
        await L.locator("p", has_text="reviewed,").wait_for(timeout=420000); await pg.wait_for_function("() => ![...document.querySelectorAll('button')].some(e => e.offsetParent !== null && e.innerText.trim() === 'Stop' && e.closest('[aria-label=\"Leak finder\"]'))", timeout=420000)
        res = flat(await L.locator("p", has_text="reviewed,").inner_text()); print(res[:200])
        # (the other hand starts on the flop with wide ranges: here it is over the size limit and left out)
        if not re.match(r"[12] hands? reviewed", res): bad.append("the leak finder did not review the typed hands")
        await pg.screenshot(path="/tmp/shots/typed_leaks.png", full_page=True)
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
