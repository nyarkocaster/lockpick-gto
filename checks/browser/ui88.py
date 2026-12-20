import asyncio, re, time
from playwright.async_api import async_playwright
# The solving bar driven by the clock: it moves from the start, never goes back, never stands still for long, and says
# how long is left. And the option that makes a deep solve smaller: river raises all-in only.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1600, "height": 950}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear(); localStorage.setItem('lockpick.welcomed', '1')"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        est = lambda: pg.evaluate("() => { const e = [...document.querySelectorAll('p.hint.fact')].find(x => x.offsetParent !== null && /GB|MB/.test(x.innerText)); return e ? e.innerText : ''; }")
        def size(t):
            m = re.search(r"([\d.]+)\s*(GB|MB)", t); return (float(m.group(1)) * (1024 if m.group(2) == "GB" else 1)) if m else 0
        # --- a deep cash spot: the river option makes it smaller, and is offered when the solve does not fit
        await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(600)
        await pg.get_by_role("button", name="Clear", exact=True).click()
        for c in ["K♥", "9♠", "6♦"]: await pg.get_by_role("group", name="Board cards").get_by_role("button", name=c, exact=True).click()
        await pg.wait_for_timeout(2500); t0 = flat(await est()); m0 = size(t0)
        box = pg.locator("[data-river-shove] input")
        if not await box.is_visible(): await pg.locator("button:visible, summary:visible", has_text=re.compile("Advanced|advanced|bet sizes", re.I)).first.click(); await pg.wait_for_timeout(400)
        await box.set_checked(True); await pg.wait_for_timeout(2500); t1 = flat(await est()); m1 = size(t1)
        print("deep spot:", t0[:110]); print("  river raises all-in only:", t1[:110]); print(f"  {m0:.0f} MB -> {m1:.0f} MB ({100 * (1 - m1 / m0):.0f}% less)" if m0 else "  no figure read")
        if not (m0 > 0 and m1 > 0 and m1 < m0 * 0.95): bad.append("river raises all-in only does not make the solve smaller")
        await pg.screenshot(path="/tmp/shots/river_shove.png")
        await box.set_checked(False); await pg.wait_for_timeout(1500)
        # --- a short-stack flop that fits here: watch the bar
        await pg.get_by_role("button", name="Tournament").click(); await pg.get_by_role("button", name="Heads-up", exact=True).click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(500)
        i = pg.locator("label.field", has_text="Usual stack").locator("input"); await i.fill("8"); await i.dispatch_event("change"); await pg.wait_for_timeout(600)
        await pg.get_by_role("button", name="Raise and one call", exact=True).click(); await pg.wait_for_timeout(400)
        await pg.get_by_role("button", name="Clear", exact=True).click()
        for c in ["K♥", "9♠", "6♦"]: await pg.get_by_role("group", name="Board cards").get_by_role("button", name=c, exact=True).click()
        await pg.wait_for_timeout(1500)
        t0 = time.time(); await pg.get_by_role("button", name="Solve this spot").click(); seen = []; lefts = []
        while True:
            await pg.wait_for_timeout(250)
            try:
                v = await pg.evaluate("() => { const b = [...document.querySelectorAll('[role=progressbar]')].find(e => e.offsetParent !== null); return b ? Number(b.getAttribute('aria-valuenow')) : null; }")
                if v is not None: seen.append((time.time() - t0, v))
                l = await pg.evaluate("() => [...document.querySelectorAll('[data-time-left]')].find(e => e.offsetParent !== null)?.innerText ?? ''")
                if l and (not lefts or lefts[-1][1] != l): lefts.append((round(time.time() - t0), flat(l)))
            except Exception: pass
            if await pg.locator(".res-grid button.action-row:visible").count() and not await pg.locator("[role=progressbar]:visible").count(): break
            if time.time() - t0 > 300: bad.append("the solve did not finish"); break
        total = time.time() - t0; vals = [v for _t, v in seen]
        marks = [f"{round(100 * t / total)}%:{v}" for k, (t, v) in enumerate(seen) if k % max(1, len(seen) // 10) == 0]
        print(f"solve {total:.0f}s; time gone : bar  {'  '.join(marks)}"); print("  left:", lefts[:8])
        if any(y < x for x, y in zip(vals, vals[1:])): bad.append("the bar went back")
        # the longest time the bar showed the same whole number, away from the very start and end
        flat_run = 0.0; worst = 0.0; prev = None; since = 0.0
        for t, v in seen:
            if v != prev: prev = v; since = t
            elif 5 < v < 97: worst = max(worst, t - since)
        print(f"  longest time on one number: {worst:.1f}s")
        if worst > max(6.0, total / 5): bad.append(f"the bar stood still for {worst:.0f}s of {total:.0f}s")
        first_move = next((t for t, v in seen if v >= 2), None)
        if first_move is None or first_move > max(8, total / 4): bad.append(f"the bar did not move early ({first_move})")
        if not lefts: bad.append("no time left is shown")
        off = max((abs(v - 100 * t / total) for t, v in seen if t > total * 0.15), default=0); print(f"  furthest from even with the clock: {off:.0f} points")
        if off > 35: bad.append(f"the bar is far from even with the clock ({off:.0f} points)")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
