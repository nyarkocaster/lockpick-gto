import asyncio, re, sys
from playwright.async_api import async_playwright
# The report of a pack: its flops averaged by kind of flop. Needs a pack folder on this machine (a sweep's output).
PACK = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/libwt/out/hu20a_raise"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1500, "height": 900}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear(); localStorage.setItem('lockpick.welcomed', '1')"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        await pg.get_by_role("button", name="Library").first.click(); await pg.wait_for_timeout(800)
        await pg.locator('[data-tab="packs"]').click(); await pg.wait_for_timeout(600)
        box = pg.locator("[data-addfolder]").locator("xpath=preceding-sibling::input[1]"); await box.fill(PACK); await pg.locator("[data-addfolder]").click(); await pg.wait_for_timeout(1500)
        P = pg.locator("[data-pack]")
        if not await P.count(): bad.append("the pack did not open"); print("FAILED", bad); return
        total = int(re.search(r"of (\d+)", flat(await P.inner_text())).group(1)); print("flops in the pack:", total)
        # the flops view: the suit filter now finds two-suited flops
        await P.get_by_role("button", name="Two of a suit").click(); await pg.wait_for_timeout(300)
        two = await P.locator("[data-flops] button").count(); print("two of a suit:", two)
        if two == 0: bad.append("the suit filter finds no two-suited flops")
        await P.get_by_role("button", name="Any suits").click()
        # the report
        await P.locator('[data-view="report"]').click(); await pg.wait_for_timeout(400)
        R = P.locator("[data-report]"); rows = R.locator("[data-report-row]")
        keys = [await rows.nth(i).get_attribute("data-report-row") for i in range(await rows.count())]; print("rows:", keys)
        if keys[:1] != ["all"] or len(keys) < 3: bad.append("the report has no rows by kind of flop")
        txt = [flat(await rows.nth(i).inner_text()) for i in range(await rows.count())]
        for t in txt: print("  ", t[:150])
        n = [int(re.search(r"^\D*?(\d+) ", t.replace("few flops", "")).group(1)) if re.search(r"^\D*?(\d+) ", t.replace("few flops", "")) else -1 for t in txt]
        if n[0] != total or sum(n[1:]) != total: bad.append(f"the groups do not add up to the pack: {n}")
        s = flat(await R.locator("[data-report-summary]").inner_text()) if await R.locator("[data-report-summary]").count() else ""; print("summary:", s)
        if "bets most on" not in s and "does not decide it" not in s: bad.append("no summary sentence")
        if "bb" not in txt[0] or "%" not in txt[0]: bad.append("a row lacks its figures")
        bars = await R.locator('[data-report-row] [role="img"]').count()
        if bars != len(keys): bad.append("a row lacks its bar")
        await pg.screenshot(path="/tmp/shots/report_height.png")
        for g in ("pairing", "suits", "connected"):
            await R.locator(f'[data-by="{g}"]').click(); await pg.wait_for_timeout(250)
            k = [await rows.nth(i).get_attribute("data-report-row") for i in range(await rows.count())]; print(g, k)
            if len(k) < 2 or "other" in k: bad.append(f"grouping by {g} leaves flops unplaced: {k}")
        await pg.screenshot(path="/tmp/shots/report_connected.png")
        # from a row to its flops
        last = rows.nth(1); want = int(re.search(r"(\d+)", flat(await last.locator("td").nth(1).inner_text())).group(1)); label = flat(await last.locator("td button").inner_text())
        await last.locator("td button").click(); await pg.wait_for_timeout(400)
        got = await P.locator("[data-flops] button").count(); print(f"'{label}': {want} flops in the report, {got} shown")
        if got != want: bad.append("a row of the report does not open its own flops")
        if not await P.locator("[data-conn-clear]").count(): bad.append("the connectedness filter cannot be seen or cleared")
        else:
            await P.locator("[data-conn-clear]").click(); await pg.wait_for_timeout(300)
            if await P.locator("[data-flops] button").count() != total: bad.append("clearing the filter does not bring every flop back")
        # no sideways scrolling at a small laptop size
        await pg.set_viewport_size({"width": 1366, "height": 768}); await P.locator('[data-view="report"]').click(); await pg.wait_for_timeout(400)
        over = await pg.evaluate("() => { const t = document.querySelector('[data-report-table]').parentElement; return t.scrollWidth - t.clientWidth; }"); print("sideways overflow at 1366:", over)
        if over > 2: bad.append("the report table scrolls sideways at 1366 wide")
        await pg.screenshot(path="/tmp/shots/report_1366.png")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
