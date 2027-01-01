import asyncio, re, sys
from playwright.async_api import async_playwright
# A hand from the deal: the play before the flop against the chart, then on to a flop of a pack made for that line,
# with the same cards and seat, and back to the deal when the hand is over. Needs packs made from the 20 bb no-ante
# chart's lines (folders of a sweep whose spot carries "made_from").
PACKS = sys.argv[1:] or ["/tmp/dealpk/packs/hu20n_raise", "/tmp/dealpk/packs/hu20n_limp"]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1366, "height": 900}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear(); localStorage.setItem('lockpick.welcomed', '1')"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        async def page():
            await pg.get_by_role("button", name="Practice").first.click(); await pg.wait_for_timeout(400)
            await pg.locator("[data-deal-tab]").click(); await pg.wait_for_timeout(1200)
            return pg.locator("[data-dealdrill]")
        D = await page()
        if not await D.count(): bad.append("no page for a hand from the deal"); print("FAILED", bad, errs); return
        cover = flat(await D.locator("[data-deal-cover]").inner_text()); print("no packs:", cover)
        if "No pack on this computer" not in cover and "lines to a flop have a pack" not in cover: bad.append("wording with no pack: " + cover)
        await pg.get_by_role("button", name="Library").first.click(); await pg.wait_for_timeout(800)
        await pg.locator('[data-tab="packs"]').click(); await pg.wait_for_timeout(600)
        for path in PACKS:
            box = pg.locator("[data-addfolder]").locator("xpath=preceding-sibling::input[1]"); await box.fill(path); await pg.locator("[data-addfolder]").click(); await pg.wait_for_timeout(1500)
        D = await page()
        cover = flat(await D.locator("[data-deal-cover]").inner_text()); print("with packs:", cover)
        if not re.search(r"2 of this game's \d+ lines", cover): bad.append("the two packs are not matched to lines of the 20 bb chart: " + cover)
        print("lines:", flat(await D.locator("[data-deal-lines]").inner_text())[:260])
        # play hands: stay in when the chart's lines with packs allow it (limp or raise to 2 on the button, check or call in the big blind)
        await D.locator('select[aria-label="Which seat to play"]').select_option("SB"); await pg.wait_for_timeout(300)
        want = ["Raise to 2", "Limp", "Check", "Call"]
        went = 0; ends = {}; seats = set()
        for hand in range(60):
            for _ in range(8):
                if await D.locator("[data-deal-end]").count(): break
                acts = [flat(t) for t in await D.locator("[data-act]").all_inner_texts()]
                if not acts: await pg.wait_for_timeout(150); continue
                names = [re.sub(r"^\d+", "", a).strip() for a in acts]
                k = next((names.index(w) for w in want if w in names), 0)
                await D.locator(f'[data-act="{k}"]').click(force=True); await pg.wait_for_timeout(120)
            title = flat(await D.locator("[data-deal-situation]").inner_text()); ends[title] = ends.get(title, 0) + 1
            if await D.locator("[data-deal-flop]").count():
                seats.add(flat(await D.locator(".cd-felt").inner_text()).split("·")[0].strip())
                mine = flat(await D.locator(".cd-plate-on").inner_text()); story = flat(await D.locator("[data-deal-story]").inner_text()); rows = flat(await D.locator("[data-deal-rows]").inner_text()) if await D.locator("[data-deal-rows]").count() else ""
                seat_sb = "button" in flat(await D.locator(".cd-felt").inner_text()).split("·")[0].lower()
                print(f"hand {hand + 1}: {mine} | {story} | {rows[:120]}")
                if went == 0: await pg.screenshot(path="/tmp/shots/deal_flop.png")
                await D.locator("[data-deal-flop]").click()
                ok = False
                for _ in range(60):
                    await pg.wait_for_timeout(500)
                    if await pg.locator("[data-practice]:visible").count() and await pg.locator("[data-practice] .plate-on, [data-practice] [data-over], [data-practice] [data-act]").count(): ok = True; break
                if not ok: bad.append("Practice did not open on the flop"); break
                await pg.wait_for_timeout(2500)
                P = pg.locator("[data-practice]:visible"); t = flat(await P.inner_text())
                seat_now = flat(await P.locator('select[aria-label="Which player to play"]').evaluate("e => e.options[e.selectedIndex].text"))
                hand_now = await P.locator('input[aria-label^="Always deal me this hand"]').input_value()
                print("   on the flop as:", seat_now, "| hand:", hand_now)
                cls = re.search(r"You: (\w+)", mine).group(1)
                ranks = "".join(sorted([hand_now[0], hand_now[2]], key=lambda r: "23456789TJQKA".index(r), reverse=True))
                if len(hand_now) != 4 or ranks != cls[:2]: bad.append(f"the cards did not come along: dealt {cls}, on the flop {hand_now}")
                if seat_sb != ("small" in seat_now.lower() or "button" in seat_now.lower()): bad.append(f"the seat did not come along: button {seat_sb}, playing {seat_now}")
                if went == 0: await pg.screenshot(path="/tmp/shots/deal_practice.png")
                # play it out with the first play each time
                for _ in range(30):
                    if await P.locator("[data-over]").count(): break
                    if await P.locator("[data-continue]").count(): await P.locator("[data-continue]").click(); await pg.wait_for_timeout(500); continue
                    if await P.locator("[data-act]").count(): await P.locator("[data-act]").first.click()
                    await pg.wait_for_timeout(700)
                if not await P.locator("[data-over]").count(): bad.append("the hand did not finish in Practice: " + t[:200]); break
                nxt = P.locator("[data-next], [data-continue]").first; label = flat(await nxt.inner_text()); print("   end of the hand:", label)
                if "from the deal" not in label: bad.append("the end of the hand does not lead back to the deal: " + label)
                await nxt.click(); await pg.wait_for_timeout(1200)
                if not await pg.locator("[data-dealdrill]:visible").count(): bad.append("did not come back to the deal"); break
                went += 1
                # the first as the button, the second as the big blind, so both seats are carried over at least once
                if went == 1: await D.locator('select[aria-label="Which seat to play"]').select_option("BB"); await pg.wait_for_timeout(300)
                tabs = await pg.locator("[data-tab-id], .result-tab").count()
                if went >= 2: break
            else:
                await D.locator("[data-deal-next]").click(); await pg.wait_for_timeout(120)
        print("how hands ended:", ends, "| went on to a flop:", went)
        if went < 2: bad.append("fewer than two hands went on to a flop in sixty")
        print("seats carried to a flop:", seats)
        if len(seats) < 2: bad.append("only one seat went on to a flop: " + str(seats))
        side = flat(await D.locator("[data-deal-side]").inner_text()); print("session:", side[:230])
        if int(flat(await D.locator("[data-deal-flops]").inner_text())) != went: bad.append("the count of hands that went on is off")
        # the flop of the first hand is not left open beside the second
        await pg.get_by_role("button", name="Result").first.click(); await pg.wait_for_timeout(600)
        open_tabs = await pg.locator(".rtab").count(); print("tabs in the strip (it shows only with two or more results):", open_tabs)
        if open_tabs > 1: bad.append("the first hand's flop was left open beside the second")
        if errs: bad.append("page errors: " + "; ".join(errs[:3]))
        print("PASSED" if not bad else "FAILED", bad); await b.close()
asyncio.run(main())
