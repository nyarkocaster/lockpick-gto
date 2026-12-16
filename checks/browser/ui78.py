import asyncio, json, re, time
from playwright.async_api import async_playwright
# A second solve from the setup page. The solver's counters keep the first solve's last numbers until the second one
# takes its first step (in the app that can be a while: the first result is put away first). Here that wait is made
# on purpose: for four seconds the second solve is answered with the first one's last reading. The solving panel must
# not show a finished solve in that time, and must not stay at 100 for the rest of the solve.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1600, "height": 950}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        state = {"last": None, "hold_until": 0.0}
        async def progress(route):
            if time.time() < state["hold_until"] and state["last"] is not None: await route.fulfill(status=200, content_type="application/json", body=state["last"], headers={"access-control-allow-origin": "*"}); return
            r = await route.fetch(); body = await r.text()
            try:
                if json.loads(body)[1] > 0: state["last"] = body
            except Exception: pass
            await route.fulfill(response=r, body=body)
        await pg.route("**/study_progress", progress)
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1500)
        await pg.get_by_role("button", name="Tournament").click(); await pg.get_by_role("button", name="Heads-up", exact=True).click(); await pg.wait_for_timeout(500)
        i = pg.locator("label.field", has_text="Usual stack").locator("input"); await i.fill("8"); await i.dispatch_event("change"); await pg.wait_for_timeout(600)
        await pg.get_by_role("button", name="Raise and one call", exact=True).click(); await pg.wait_for_timeout(400)
        await pg.get_by_role("button", name="Clear", exact=True).click()
        for c in ["K♥", "9♠", "6♦"]: await pg.get_by_role("group", name="Board cards").get_by_role("button", name=c, exact=True).click()
        await pg.wait_for_timeout(1500)
        for rep in range(2):
            await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(1200)
            if rep == 1: state["hold_until"] = time.time() + 4
            t0 = time.time(); await pg.get_by_role("button", name="Solve this spot").click(); seen = []
            while time.time() - t0 < 200:
                await pg.wait_for_timeout(150)
                try:
                    v = await pg.evaluate("() => { const b = [...document.querySelectorAll('[role=progressbar]')].find(e => e.offsetParent !== null); if (!b) return null; const box = b.parentElement; return [Number(b.getAttribute('aria-valuenow')), box.querySelectorAll('.lockpins i.set').length, (box.querySelector('.fact')?.innerText ?? '').slice(0, 40)]; }")
                    if v is not None: seen.append([round(time.time() - t0, 1)] + v)
                    elif seen and await pg.locator(".res-grid button.action-row:visible").count(): break
                except Exception: pass
            took = time.time() - t0; early = [x for x in seen if x[0] < took - 3 and (x[1] >= 100 or x[2] >= 5)]
            print(f"solve {rep + 1}: {took:.1f}s, {len(seen)} readings; at 100 or all pins set more than 3 s before the end: {len(early)}", early[:2])
            if rep == 1: print("   in the first four seconds:", [x[1:] for x in seen if x[0] < 4][:3])
            if early: bad.append(f"solve {rep + 1} looked finished while it was still running")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
