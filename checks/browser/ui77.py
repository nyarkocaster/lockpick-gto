import asyncio, re, time, sys
# The solving page: the bar never goes back, and when a solve takes longer than a plain one (the bet sizes picked by a
# rough solve first) the page says why.
from playwright.async_api import async_playwright
PORT = "5173"; CARDS = ["K♥", "9♠", "6♦"]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width": 1600, "height": 950})
        await pg.goto(f"http://127.0.0.1:{PORT}/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1500)
        await pg.get_by_role("button", name="Tournament").click(); await pg.get_by_role("button", name="Heads-up", exact=True).click(); await pg.wait_for_timeout(500)
        bad = []
        for rep, auto in enumerate([False, True]):
            await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(500)
            i = pg.locator("label.field", has_text="Usual stack").locator("input"); await i.fill("8"); await i.dispatch_event("change"); await pg.wait_for_timeout(600)
            await pg.get_by_role("button", name="Raise and one call", exact=True).click(); await pg.wait_for_timeout(400)
            await pg.get_by_role("button", name="Clear", exact=True).click()
            for c in CARDS: await pg.get_by_role("group", name="Board cards").get_by_role("button", name=c, exact=True).click()
            await pg.wait_for_timeout(1500)
            box = pg.locator("label", has_text="Pick the bet sizes for me").locator("input")
            if not await box.is_visible(): await pg.locator("button:visible, summary:visible", has_text=re.compile("Advanced|advanced|bet sizes", re.I)).first.click(); await pg.wait_for_timeout(400)
            await box.set_checked(auto); await pg.wait_for_timeout(1500)
            note = await pg.locator("[data-auto-note]:visible").count()
            if bool(note) != auto: bad.append(f"the note by the Solve button is {'missing' if auto else 'shown'} (pick sizes {auto})")
            t0 = time.time(); await pg.get_by_role("button", name="Solve this spot").click(); seen = []; why = ""; said = []
            while True:
                await pg.wait_for_timeout(200)
                try:
                    v = await pg.evaluate("() => { const b = [...document.querySelectorAll('[role=progressbar]')].find(e => e.offsetParent !== null); return b ? Number(b.getAttribute('aria-valuenow')) : null; }")
                    if v is not None and (not seen or seen[-1] != v): seen.append(v)
                    ph = await pg.evaluate("() => { const b = [...document.querySelectorAll('[role=progressbar]')].find(e => e.offsetParent !== null); return b ? (b.parentElement.querySelector('b')?.innerText ?? '') : ''; }")
                    if ph and (not said or said[-1] != ph): said.append(ph)
                    w = await pg.evaluate("() => [...document.querySelectorAll('[data-slow-why]')].find(e => e.offsetParent !== null)?.innerText ?? ''")
                    if w: why = " ".join(w.split())
                except Exception: pass
                if await pg.locator(".res-grid button.action-row:visible").count() and not await pg.locator("[role=progressbar]:visible").count(): break
                if time.time() - t0 > 300: break
            print(f"pick sizes {auto}: {time.time() - t0:.1f}s; bar: {seen}"); print("   said:", said); print("   why:", why[:330])
            if any(b < a for a, b in zip(seen, seen[1:])): bad.append(f"the bar went back (pick sizes {auto})")
            if auto and not (len(said) == 2 and said[0].startswith("Solve 1 of 2: a rough solve") and said[1].startswith("Solve 2 of 2")): bad.append("the two solves are not named as they run")
            if auto and "solved twice" not in why: bad.append("with the sizes picked first, the solving page does not say why it takes longer")
            if not auto and why: bad.append("a plain solve shows a reason for being slow")
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK")
        await b.close()
asyncio.run(main())
