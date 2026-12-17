import asyncio, re, time
from playwright.async_api import async_playwright
# The trainer's drills on a three-player result: the price and the rule of thumb when facing a bet in Practice, and
# the three range drills (kinds of hand, pick the bluffs, prices), each for whichever seat has a decision to ask about.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1700, "height": 1000}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split()); t0 = time.time()
        await pg.get_by_role("button", name="Tournament", exact=True).click(); await pg.get_by_role("button", name="3-handed", exact=True).click(); await pg.wait_for_timeout(400)
        await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Raise, two callers", exact=True).click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Clear", exact=True).click()
        for c in ["K♥", "9♠", "6♦", "4♣", "2♠"]: await pg.get_by_role("button", name=c, exact=True).click()
        await pg.wait_for_timeout(2500); await pg.get_by_role("button", name="Solve this spot").click(); await pg.wait_for_timeout(2500)
        await pg.wait_for_function("() => [...document.querySelectorAll('button.action-row')].some(e => e.offsetParent !== null) && ![...document.querySelectorAll('[role=progressbar]')].some(e => e.offsetParent !== null)", timeout=400000); await pg.wait_for_timeout(2000)
        print("solved in", round(time.time() - t0), "s")
        await pg.locator("[data-toolrow]:visible button", has_text="Practice").click(); await pg.wait_for_timeout(2000)
        P = pg.locator("[data-practice]:visible"); R = P.locator("[data-rangedrill]")
        seats = [flat(x) for x in await P.get_by_label("Which player to play").locator("option").all_inner_texts()]; print("seats:", seats)
        seat_ix = [k for k, s in enumerate(seats) if not re.search(r"turn|rotate|each", s, re.I)][:3]

        # --- hands: face a bet, and the lines say whose defence it is
        await P.get_by_label("When to stop and show the answer").select_option("always")
        facing = ""
        for seat in reversed(seat_ix):
            await P.get_by_label("Which player to play").select_option(index=seat); await pg.wait_for_timeout(1500)
            for hand in range(14):
                try: await P.locator("[data-act], [data-over]").first.wait_for(timeout=30000)
                except Exception: break
                if await P.locator("[data-over]").count() and not await P.locator("[data-act]").count():
                    if await P.locator("[data-next]").count(): await P.locator("[data-next]").click(); await pg.wait_for_timeout(900)
                    continue
                acts = [flat(x) for x in await P.locator("[data-act]").all_inner_texts()]; was = any("Fold" in a for a in acts)
                pick = next((k for k, a in enumerate(acts) if "Call" in a), 0) if was else next((k for k, a in enumerate(acts) if "Check" in a), 0)
                await P.locator("[data-act]").nth(pick).click()
                try: await P.locator("[data-answer]").wait_for(timeout=30000)
                except Exception: break
                await pg.wait_for_timeout(300)
                if was: facing = flat(await P.locator("[data-facing]").inner_text()) if await P.locator("[data-facing]").count() else "(none)"; await pg.screenshot(path="/tmp/shots/three_facing.png"); break
                for _ in range(8):
                    if await P.locator("[data-continue]").count(): await P.locator("[data-continue]").click(); await pg.wait_for_timeout(700)
                    elif await P.locator("[data-next]").count(): await P.locator("[data-next]").click(); await pg.wait_for_timeout(900); break
                    else: break
                    if await P.locator("[data-act]").count() and not await P.locator("[data-answer]").count(): break
            if facing: print("facing a bet, as", seats[seat], ":", facing[:420]); break
        if not re.search(r"Price: .* A call has to win \d+% of the time to break even\.", facing): bad.append("three players: Practice does not give the price when facing a bet")
        if "Rule of thumb" in facing and not re.search(r"(between them, the players facing this bet continue with \d+%.*for this player alone|continue with \d+% of the range.*This solve continues with \d+%)", facing): bad.append("three players: the rule of thumb is not worded for the players facing the bet")

        async def ask(mode):
            await P.locator(f'[data-drill="{mode}"]').click()
            for seat in seat_ix:
                await P.get_by_label("Which player to play").select_option(index=seat)
                await pg.wait_for_function("() => { const r = document.querySelector('[data-rangedrill]'); return r && (r.querySelector('[data-rd-question]') || r.querySelector('[role=alert]')); }", timeout=120000)
                if await R.locator("[data-rd-question]").count(): return seats[seat]
                print("   ", mode, "as", seats[seat], ":", flat(await R.locator("[role=alert]").inner_text())[:150])
            return None
        # --- kinds of hand
        who = await ask("kind")
        if not who: bad.append("three players: no kinds-of-hand question for any seat")
        else:
            for k in range(3):
                await R.locator("[data-rd-question]").wait_for(timeout=120000); qn = flat(await R.locator("[data-rd-question]").inner_text()); line = flat(await R.locator("[data-rd-line]").inner_text())
                opts = [flat(x) for x in await R.locator("[data-rd-opt]").all_inner_texts()]; await R.locator("[data-rd-opt]").first.click(); ans = flat(await R.locator("[data-rd-answer]").inner_text())
                if k == 0: print("kind, as", who, ":", line, "|", qn, opts); print("  ", ans[:330]); await pg.screenshot(path="/tmp/shots/three_kind.png")
                if "For example:" not in ans or not re.search(r"Right|Not this time", ans): bad.append("three players: the kinds-of-hand answer is not complete"); break
                await R.locator("[data-rd-next]").click()
        # --- pick the bluffs
        who = await ask("bluff")
        if not who: print("pick the bluffs: no seat has a decision with weak hands on both sides in this solve")
        else:
            hs = await R.locator("[data-rd-hand]").evaluate_all("els => els.map(e => e.getAttribute('data-rd-hand'))"); await R.locator("[data-rd-hand]").first.click(); await R.locator("[data-rd-check]").click()
            fr = [flat(x) for x in await R.locator("[data-rd-freq]").all_inner_texts()]; ans = flat(await R.locator("[data-rd-answer]").inner_text())
            print("bluffs, as", who, ":", flat(await R.locator("[data-rd-line]").inner_text()), "|", hs, fr); print("  ", ans[:400]); await pg.screenshot(path="/tmp/shots/three_bluff.png")
            if len(hs) != 5 or len(fr) != 5 or len(set(h[0] + h[2] for h in hs)) < 5 or not re.search(r"\d of 5 right", ans): bad.append("three players: pick the bluffs does not show five different hands and grade them")
        # --- prices
        who = await ask("price")
        if not who: bad.append("three players: no decision facing a bet for the price drill")
        else:
            qn = flat(await R.locator("[data-rd-question]").inner_text()); line_p = flat(await R.locator("[data-rd-line]").inner_text()); told = flat(await R.locator("p", has_text="in it, and it is").inner_text()); opts = [flat(x) for x in await R.locator("[data-rd-opt]").all_inner_texts()]
            await R.locator("[data-rd-opt]").first.click(); ans = flat(await R.locator("[data-rd-answer]").inner_text())
            print("price, as", who, ":", flat(await R.locator("[data-rd-line]").inner_text()), "|", qn, opts); print("  ", told); print("  ", ans[:460]); await pg.screenshot(path="/tmp/shots/three_price.png")
            tn = re.search(r"The pot is ([\d.]+) ?bb with the bet(?: and the call)? in it, and it is ([\d.]+) ?bb to call", told); an = re.search(r"is (\d+)%\.", ans)
            if not tn or not an or abs(round(100 * float(tn.group(2)) / (float(tn.group(1)) + float(tn.group(2)))) - int(an.group(1))) > 1: bad.append("three players: the price does not follow from its own numbers")
            if not re.search(r"(bets?|raises? to|go(es)? all-in)", qn): bad.append(f"three players: the price question does not name the bet being faced ({qn})")
            if who and not who.startswith("You") and re.search(r"You \(", qn + line_p): bad.append("three players: another seat is called You while this seat is being played")
            # the pot on screen has to be the same pot the sum uses
            head = flat(await R.locator("div.tabular-nums.text-muted").first.inner_text()); print("  ", head)
            if tn and not re.search(rf"Pot {re.escape(tn.group(1))} ?bb", head): bad.append(f"three players: the pot shown ({head}) is not the pot the price is worked out on")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
