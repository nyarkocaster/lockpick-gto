import asyncio
from playwright.async_api import async_playwright
# Straddles and cash antes in the setup: a straddle choice beside the blinds changes who acts last, what the first
# raise is made over, and the pot; an ante can be paid by the big blind, the button or each player. A saved setup
# without a straddle clears one that is on screen.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1600, "height": 1000}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(1500)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(2000)
        sel = pg.locator("[data-straddle]")
        if not await sel.count(): bad.append("no straddle choice"); print(bad); return
        async def seats(): return [ (await x.inner_text()).split("\n")[0].strip() for x in await pg.locator(".seat .font-display").all() ]
        async def story(): return await pg.locator("p.hint", has_text="Player types change").inner_text()
        base = await seats(); print("order without:", base)
        await sel.select_option("utg"); await pg.wait_for_timeout(500)
        o = await seats(); print("order with an under-the-gun straddle:", o)
        if o[-1] != "UTG" or o[0] != "UTG+1": bad.append("the straddle does not act last")
        amt = await pg.locator("[data-straddle-amt]").input_value(); print("straddle amount:", amt)
        if float(amt) != 6: bad.append("default straddle is not twice the big blind")
        st = await story(); print("story:", st[:160])
        if "straddles to $6" not in st: bad.append("the story does not mention the straddle")
        if not await pg.locator("[data-straddle-note]").count(): bad.append("no note about ranges")
        # the first raise is three times the straddle; the straddle's own choices are check or raise
        lj = pg.locator(".seat", has=pg.locator(".font-display", has_text="LJ")).first
        to = await lj.locator("input[aria-label='LJ raise size']").input_value(); print("LJ opens to:", to)
        if float(to) != 18: bad.append(f"opening raise {to}, not 18")
        utg = pg.locator(".seat").last
        opts = [await x.inner_text() for x in await utg.locator("select").first.locator("option").all()]; print("straddle's choices:", opts)
        await pg.locator("button", has_text="Limped pot").first.click(); await pg.wait_for_timeout(500)
        st = await story(); print("limped:", st[:200])
        if "Under the gun checks" not in st: bad.append("the straddle does not check in a limped pot")
        opts = [await x.inner_text() for x in await pg.locator(".seat", has=pg.locator(".font-display", has_text="CO")).first.locator("select").first.locator("option").all()]; print("CO's choices:", opts)
        if not any("Calls $6" in x for x in opts): bad.append("a limp is not shown as calling the straddle")
        await pg.screenshot(path="/tmp/shots/straddle_utg.png")
        await sel.select_option("btn"); await pg.wait_for_timeout(500)
        o = await seats(); print("order with a button straddle:", o)
        if o[0] != "SB" or o[-1] != "BTN": bad.append("button straddle order")
        await sel.select_option("btnutg"); await pg.wait_for_timeout(500)
        o = await seats(); print("button straddle, under the gun first:", o)
        if o[0] != "UTG" or o[-3:] != ["SB", "BB", "BTN"]: bad.append("button straddle with under the gun first")
        await pg.screenshot(path="/tmp/shots/straddle_btn_utg.png")
        await sel.select_option("double"); await pg.wait_for_timeout(500)
        o = await seats(); st = await story(); print("double:", o, "|", st[:120])
        if o[-2:] != ["UTG", "UTG+1"] or "$12" not in st: bad.append("double straddle")
        # a straddle from any other seat
        await sel.select_option("seat"); await pg.wait_for_timeout(500)
        frm = pg.locator("[data-straddle-from]"); print("another seat, default:", await frm.input_value(), "| choices:", [await x.get_attribute("value") for x in await frm.locator("option").all()])
        o = await seats(); print("order:", o)
        if await frm.input_value() != "CO" or o[-1] != "CO" or o[0] != "BTN": bad.append("cutoff straddle")
        await frm.select_option("HJ"); await pg.wait_for_timeout(500)
        o = await seats(); st = await story(); print("hijack straddle:", o, "|", st[:60])
        if o[-1] != "HJ" or "Hijack straddles to $6" not in st: bad.append("hijack straddle")
        if await sel.input_value() != "seat": bad.append("the menu left 'Another seat'")
        # a third blind under the gun, then a straddle on top of it
        await sel.select_option("none"); await pg.wait_for_timeout(300)
        third = pg.locator("[data-third]"); await third.select_option("utg"); await pg.wait_for_timeout(500)
        o = await seats(); st = await story(); print("third blind:", o, "|", st[:70], "| amount", await pg.locator("[data-third-amt]").input_value())
        if o[-1] != "UTG" or "posts a third blind of $6" not in st: bad.append("third blind under the gun")
        label = await pg.locator(".seat").last.locator("[data-straddle-seat]").inner_text(); print("seat label:", label)
        if "Third blind" not in label: bad.append("no third blind label on the seat")
        await sel.select_option("utg"); await pg.wait_for_timeout(500)
        o = await seats(); st = await story(); print("straddle over it:", o, "|", st[:110], "| amount", await pg.locator("[data-straddle-amt]").input_value())
        if o[-2:] != ["UTG", "UTG+1"] or "straddles to $12" not in st: bad.append("straddle over a third blind")
        await pg.screenshot(path="/tmp/shots/third_blind.png")
        # a button blind no bigger than the big blind changes no order
        await sel.select_option("none"); await third.select_option("btn"); await pg.wait_for_timeout(300)
        await pg.locator("[data-third-amt]").fill("3"); await pg.wait_for_timeout(500)
        o = await seats(); st = await story(); print("button blind of $3:", o[0], o[-1], "|", st[:60])
        if o[0] != "UTG" or o[-1] != "BB" or "Button posts a third blind of $3" not in st: bad.append("small button blind")
        if await pg.locator("[data-straddle] option[value=btn]").count() and await sel.input_value() == "btn": bad.append("button straddle on a button blind")
        await third.select_option("none"); await pg.wait_for_timeout(300)
        # heads-up has no straddle
        await pg.get_by_role("button", name="Heads-up", exact=True).click(); await pg.wait_for_timeout(400)
        if await pg.locator("[data-straddle]").count(): bad.append("straddle offered heads-up")
        await pg.get_by_role("button", name="6-max", exact=True).click(); await pg.wait_for_timeout(400)
        print("after heads-up and back:", await pg.locator("[data-straddle]").input_value())
        # six-handed, the first seat is called under the gun, and the story says so
        o = await seats(); st = await story(); print("six-handed seats:", o, "|", st[:60])
        if o[0] != "UTG" or "LJ" in o or "Under the gun raises" not in st: bad.append("six-handed: the first seat is not called under the gun")
        # cash ante
        await pg.locator("[data-straddle]").select_option("none"); await pg.wait_for_timeout(300)
        await pg.locator("[data-cash-ante]").select_option("btn"); await pg.wait_for_timeout(500)
        a = await pg.locator("[data-ante-amt]").input_value(); print("ante amount:", a)
        if float(a) != 3: bad.append("ante does not default to one big blind")
        body = await pg.locator("body").inner_text()
        import re
        m = re.search(r"Pot[^\n]{0,20}\$(\d+(?:\.\d+)?)", body); print("pot text:", m.group(0) if m else None)
        await pg.screenshot(path="/tmp/shots/straddle_ante.png", full_page=True)
        # tournament: neither field
        await pg.get_by_role("button", name="Tournament", exact=True).click(); await pg.wait_for_timeout(400)
        if await pg.locator("[data-straddle]").count() or await pg.locator("[data-cash-ante]").count(): bad.append("cash fields shown in a tournament")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
