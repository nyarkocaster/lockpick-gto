import asyncio, re
from playwright.async_api import async_playwright
# Read the board: the drill on the flops of the library packs. Needs the devserver able to fetch a pack.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1600, "height": 950}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear(); localStorage.setItem('lockpick.welcomed', '1')"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split()); nav = lambda name: pg.locator("header, nav").get_by_text(name, exact=True).first
        await nav("Practice").click(); await pg.wait_for_timeout(500); await pg.locator("[data-boards-tab]").click(); await pg.wait_for_timeout(800)
        if not await pg.locator("[data-bd-none]").count(): bad.append("with no pack, the drill does not say one is needed")
        await nav("Library").click(); await pg.wait_for_timeout(600); await pg.locator('[data-tab="packs"]').click(); await pg.wait_for_timeout(600)
        await pg.locator('[data-offer="lockpick-library-hu-15bb-no-ante"] [data-offer-get]').click(); await pg.locator("[data-offer-added]").wait_for(timeout=120000)
        await nav("Practice").click(); await pg.wait_for_timeout(1200)
        D = pg.locator("[data-boarddrill]"); await D.locator("[data-bd-question]").wait_for(timeout=20000)
        print("spots:", [flat(x) for x in await D.locator("[data-bd-pack] option").all_inner_texts()])
        await pg.wait_for_timeout(700); await pg.screenshot(path="/tmp/shots/board_q.png")
        kinds = set()
        for k in range(16):
            qn = flat(await D.locator("[data-bd-question]").inner_text()); opts = [flat(x) for x in await D.locator("[data-bd-opt]").all_inner_texts()]
            kind = "size" if "which size" in qn else "edge" if "Whose range" in qn else "lead" if "bet first" in qn else "freq"; kinds.add(kind)
            if await D.locator(".bd-me").count(): bad.append("the flop is marked on the chart before the answer")
            await D.locator("[data-bd-opt]").first.click(); await pg.wait_for_timeout(250)
            ans = flat(await D.locator("[data-bd-answer]").inner_text()); cmp_ = flat(await D.locator("[data-bd-compare]").inner_text()); right = [flat(x) for x in await D.locator(".bd-right").all_inner_texts()]
            if k < 4 or kind == "size": print(f"  [{kind}] {qn} {opts} -> {right} | {ans[:150]}")
            if len(right) != 1: bad.append("not exactly one choice is marked right"); break
            if kind in ("freq", "lead"):
                m = re.search(r"bets (\d+)% of the time here", ans); v = int(m.group(1)) if m else -1
                band = "Under 25%" if v < 25 else "25 to 50%" if v < 50 else "50 to 75%" if v < 75 else "Over 75%"
                # a number that rounds onto an edge may sit in either band
                if band not in right[0] and v not in (25, 50, 75): bad.append(f"the band marked right ({right[0]}) does not hold the number said ({v}%)")
            if kind == "edge":
                m = re.search(r"(\w+) wins (\d+)% of the time and (\w+) (\d+)%", ans)
                if m:
                    a, ea, bb, eb = m.group(1), int(m.group(2)), m.group(3), int(m.group(4)); want = "About even" if abs(ea - eb) <= 3 else a if ea > eb else bb
                    if want not in right[0] and abs(abs(ea - eb) - 3) > 1: bad.append(f"whose range wins more is marked wrong ({right[0]} for {ea} against {eb})")
            if "Across this spot's" not in cmp_: bad.append("the answer does not place the flop among the others")
            if await D.locator(".bd-me").count() != 1: bad.append("the flop is not marked on the chart with the answer")
            if k == 0: await pg.wait_for_timeout(700); await pg.screenshot(path="/tmp/shots/board_a.png")
            await D.locator("[data-bd-next]").click(); await pg.wait_for_timeout(150)
        print("kinds of question seen:", sorted(kinds), "| asked:", await D.locator("[data-bd-asked]").inner_text())
        if not {"freq", "edge"} <= kinds: bad.append("the frequency and range questions did not both come up")
        # one flop opens as a result
        await D.locator("[data-bd-opt]").first.click(); await D.locator("[data-bd-open]").click()
        try: await pg.wait_for_function("() => [...document.querySelectorAll('.res-grid button.action-row')].some(e => e.offsetParent !== null)", timeout=60000)
        except Exception: bad.append("Open this flop as a result did not open it")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(sorted(set(bad))) if bad else "ALL OK"); await b.close()
asyncio.run(main())
