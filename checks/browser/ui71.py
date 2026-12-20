import asyncio, os
from playwright.async_api import async_playwright
# Report a problem: opened from Settings and from the About page, it shows a report with the version, the computer and
# what is open, with the lines to fill in at the top; Copy puts it on the clipboard; Esc closes it. Nothing is sent.
PORT = os.environ.get("PORT", "5173")
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        ctx = await b.new_context(viewport={"width": 1500, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
        pg = await ctx.new_page(); errs = []; asked = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("request", lambda r: asked.append(r.url) if not r.url.startswith(("http://127.0.0.1", "http://localhost", "data:", "blob:")) else None)
        await pg.goto(f"http://127.0.0.1:{PORT}/"); await pg.wait_for_timeout(2000)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1500)
        await pg.evaluate("setTimeout(() => { throw new Error('a test error for the report') }, 0)"); await pg.wait_for_timeout(300); errs.clear()
        await pg.locator("[data-settings-open]").click(); await pg.wait_for_timeout(300)
        await pg.locator("[data-settings] [data-report-open]").click(); await pg.wait_for_timeout(400)
        D = pg.locator("[data-report]")
        if not await D.count(): bad.append("the dialog did not open from Settings"); print(bad); return
        if await pg.locator("[data-settings]").count(): bad.append("Settings stayed open behind the dialog")
        text = await D.locator("[data-report-text]").input_value(); print(text)
        for want in ("Lockpick GTO 0.16.0", "What happened:", "Version: 0.16.0", "System:", "Memory:", "Page: Study a spot", "Results open: 0", "a test error for the report"):
            if want not in text: bad.append(f"the report lacks '{want}'")
        sel = await D.locator("[data-report-text]").evaluate("e => e.value.slice(e.selectionStart, e.selectionEnd)")
        if sel != "(write here)": bad.append("the first line to fill in is not selected")
        await pg.keyboard.type("The chart went blank.")
        await D.locator("[data-report-copy]").click(); await pg.wait_for_timeout(300)
        clip = await pg.evaluate("navigator.clipboard.readText()")
        if "The chart went blank." not in clip or "Version: 0.16.0" not in clip: bad.append("the clipboard does not hold the edited report")
        places = [await x.inner_text() for x in await D.locator("[data-report-open]").all()]; print("places:", places)
        if len(places) != 2 or "Discord" not in places[0]: bad.append("the Discord is not the first place offered")
        await pg.screenshot(path="/tmp/shots/report.png")
        await pg.keyboard.press("Escape"); await pg.wait_for_timeout(300)
        if await D.count(): bad.append("Esc did not close the dialog")
        await pg.locator("nav.metal-bar").get_by_role("button", name="About", exact=True).click(); await pg.wait_for_timeout(600)
        await pg.locator("[data-report-about]").click(); await pg.wait_for_timeout(400)
        t2 = await D.locator("[data-report-text]").input_value()
        if "Page: About" not in t2: bad.append("the report from the About page does not say so")
        await D.get_by_role("button", name="Close").click()
        if "discord.gg/" not in (await pg.locator("[data-discord]").get_attribute("href") or ""): bad.append("no Discord link on the About page")
        print("requests outside this computer:", asked)
        if asked: bad.append("the page asked for something outside this computer")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
