import asyncio, re, time
from playwright.async_api import async_playwright
# The trainer's additions. In Practice, a decision facing a bet shows the price of the call and the rule of thumb for
# defending beside what the solve does; the result page shows the same lines. The two range drills (what a kind of
# hand does, pick the bluffs) ask, grade and count. A hand that cost something is kept for the spot. The Progress
# page shows what was recorded.
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); bad = []
        pg = await b.new_page(viewport={"width": 1600, "height": 950}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1500)
        flat = lambda s: " ".join(s.split())
        await pg.get_by_role("button", name="Tournament").click(); await pg.get_by_role("button", name="Heads-up", exact=True).click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Clear", exact=True).click()
        for c in ["K♥", "9♠", "6♦", "4♣"]: await pg.get_by_role("group", name="Board cards").get_by_role("button", name=c, exact=True).click()
        await pg.wait_for_timeout(2000); await pg.get_by_role("button", name="Solve this spot").click()
        await pg.wait_for_function("() => [...document.querySelectorAll('.res-grid button.action-row')].some(e => e.offsetParent !== null) && ![...document.querySelectorAll('[role=progressbar]')].some(e => e.offsetParent !== null)", timeout=300000); await pg.wait_for_timeout(1500)

        # --- the result page, at a decision facing a bet: walk to one
        rows = pg.locator(".res-grid button.action-row:visible")
        async def texts(): return [flat(x) for x in await rows.all_inner_texts()]
        found = False
        for first in range(3):
            t = await texts(); bets = [k for k, x in enumerate(t) if re.search(r"Bet|All-in", x)]
            if not bets: break
            await rows.nth(bets[0]).click(); await pg.wait_for_timeout(1500); t = await texts()
            if any("Fold" in x for x in t): found = True; break
        notes = flat(await pg.locator("body").inner_text())
        m = re.search(r"Price: .{5,60}? A call has to win \d+% of the time to break even\.", notes); r = re.search(r"Rule of thumb \(minimum defence\): continue with \d+% of the range[^.]*\. This solve continues with \d+%\.[^.]*\.", notes)
        print("on the result:", m.group(0) if m else None, "|", r.group(0) if r else None)
        # the arithmetic, from the numbers in the sentence itself: what is called, over the pot with the call in it
        nums = re.search(r"Price: ([\d.]+)bb to call into a pot of ([\d.]+)bb\. A call has to win (\d+)%", notes)
        if nums and abs(round(100 * float(nums.group(1)) / (float(nums.group(1)) + float(nums.group(2)))) - int(nums.group(3))) > 1: bad.append("the price on the result page does not follow from its own numbers")
        if not (found and m and r): bad.append("the result page does not give the price and the rule of thumb at a decision facing a bet")
        await pg.locator(".tile:visible").nth(1).click(); await pg.wait_for_timeout(800)

        # --- Practice: face a bet, see the lines
        await pg.locator("[data-toolrow]:visible button", has_text="Practice").click(); await pg.wait_for_timeout(1500)
        P = pg.locator("[data-practice]:visible")
        await P.get_by_label("When to stop and show the answer").select_option("always")
        await P.get_by_label("Which player to play").select_option(index=1); await pg.wait_for_timeout(1500)
        facing = ""
        for hand in range(25):
            await P.locator("[data-act]").first.wait_for(timeout=30000)
            acts = [flat(x) for x in await P.locator("[data-act]").all_inner_texts()]
            pick = next((k for k, a in enumerate(acts) if "Call" in a), 0) if any("Fold" in a for a in acts) else 0
            was_facing = any("Fold" in a for a in acts)
            await P.locator("[data-act]").nth(pick).click(); await P.locator("[data-answer]").wait_for(timeout=30000); await pg.wait_for_timeout(300)
            if was_facing:
                facing = flat(await P.locator("[data-facing]").inner_text()) if await P.locator("[data-facing]").count() else "(none)"; await pg.screenshot(path="/tmp/shots/train_facing.png"); break
            # carry on to the end of the hand and the next one
            for _ in range(8):
                if await P.locator("[data-continue]").count(): await P.locator("[data-continue]").click(); await pg.wait_for_timeout(700)
                elif await P.locator("[data-next]").count(): await P.locator("[data-next]").click(); await pg.wait_for_timeout(900); break
                else: break
                if await P.locator("[data-act]").count() and not await P.locator("[data-answer]").count(): break
        print("in Practice:", facing[:330])
        if not re.search(r"Price: .* A call has to win \d+% of the time to break even\. Rule of thumb \(minimum defence\): continue with \d+% of the range.* This solve continues with \d+%", facing): bad.append("Practice does not give the price and the rule of thumb when facing a bet")

        # --- what a kind of hand does
        await P.locator('[data-drill="kind"]').click(); R = P.locator("[data-rangedrill]")
        for k in range(3):
            await R.locator("[data-rd-question]").wait_for(timeout=60000)
            qn = flat(await R.locator("[data-rd-question]").inner_text()); opts = [flat(x) for x in await R.locator("[data-rd-opt]").all_inner_texts()]
            await R.locator("[data-rd-opt]").first.click(); ans = flat(await R.locator("[data-rd-answer]").inner_text())
            if k == 0: print("kind:", qn, opts); print("  ", ans[:300]); await pg.screenshot(path="/tmp/shots/train_kind.png")
            if not re.search(r"what does the solve mostly do with it\?$", qn) or "Mixed" not in " ".join(opts) or not re.search(r"(Right|Not this time)", ans) or "For example:" not in ans: bad.append("the kinds-of-hand drill does not ask and answer as it should"); break
            await R.locator("[data-rd-next]").click()
        sess = flat(await R.locator("[data-rd-session]").inner_text()); print("  session:", sess[:60])
        if "3 questions" not in sess: bad.append("the kinds-of-hand drill does not count its questions")

        # --- pick the bluffs (the seat that bets)
        await P.locator('[data-drill="bluff"]').click()
        got = False
        for seat in [1, 0]:
            await P.get_by_label("Which player to play").select_option(index=seat)
            await pg.wait_for_function("() => { const r = document.querySelector('[data-rangedrill]'); return r && (r.querySelector('[data-rd-question]') || r.querySelector('[role=alert]')); }", timeout=90000)
            if await R.locator("[data-rd-question]").count(): got = True; break
            print("  no bluffing decision for seat", seat, ":", flat(await R.locator("[role=alert]").inner_text())[:160])
        if not got: bad.append("no decision to pick bluffs at was found for either seat")
        else:
            hands = await R.locator("[data-rd-hand]").count(); await R.locator("[data-rd-hand]").first.click(); await R.locator("[data-rd-check]").click()
            ans = flat(await R.locator("[data-rd-answer]").inner_text()); fr = [flat(x) for x in await R.locator("[data-rd-freq]").all_inner_texts()]
            print("bluffs:", flat(await R.locator("[data-rd-question]").inner_text())); print("  ", hands, "hands;", fr); print("  ", ans[:330]); await pg.screenshot(path="/tmp/shots/train_bluff.png")
            if hands not in (4, 5) or len(fr) != hands or not re.search(r"\d of \d right", ans): bad.append("pick the bluffs does not show its hands and grade them")
        # --- prices: the call, then the range, then the solve
        await P.locator('[data-drill="price"]').click(); got = False
        for seat in [0, 1]:
            await P.get_by_label("Which player to play").select_option(index=seat)
            await pg.wait_for_function("() => { const r = document.querySelector('[data-rangedrill]'); return r && (r.querySelector('[data-rd-question]') || r.querySelector('[role=alert]')); }", timeout=90000)
            if await R.locator("[data-rd-question]").count(): got = True; break
        if not got: bad.append("no decision facing a bet was found for the price drill")
        else:
            q1 = flat(await R.locator("[data-rd-question]").inner_text()); o1 = [flat(x) for x in await R.locator("[data-rd-opt]").all_inner_texts()]
            await R.locator("[data-rd-opt]").first.click(); a1 = flat(await R.locator("[data-rd-answer]").inner_text())
            print("price:", q1, o1); print("  ", a1[:200])
            told = flat(await R.locator("p", has_text="in it, and it is").inner_text()); tn = re.search(r"The pot is ([\d.]+)bb with the bet in it, and it is ([\d.]+)bb to call", told); an = re.search(r"is (\d+)%\.", a1)
            if not tn or not an or abs(round(100 * float(tn.group(2)) / (float(tn.group(1)) + float(tn.group(2)))) - int(an.group(1))) > 1: bad.append(f"the price drill's answer does not follow from its own numbers ({told} / {a1[:80]})")
            if len(o1) != 4 or "How often does a call have to win" not in q1 or not re.search(r"out of .* is \d+%", a1): bad.append("the price question is not asked and explained as it should be")
            if await R.locator("[data-rd-part]").count():
                await R.locator("[data-rd-part]").click(); q2 = flat(await R.locator("[data-rd-question]").inner_text()); await R.locator("[data-rd-opt]").nth(1).click()
                a2 = flat(await R.locator("[data-rd-answer]").inner_text()); print("  then:", q2); print("  ", a2[:330])
                if "minimum defence" not in q2 or "This solve continues with" not in a2: bad.append("the range question does not end with what the solve does")
            await pg.screenshot(path="/tmp/shots/train_price.png")
        # --- the range chart beside a question: plain before the answer, the plays with it; the session tiles and dots
        await P.locator('[data-drill="kind"]').click(); await R.locator("[data-rd-opt]").first.wait_for(timeout=90000); await pg.wait_for_timeout(600)
        C = R.locator("[data-rd-chart]")
        if not await C.count(): bad.append("no range chart beside the question")
        else:
            before = await C.evaluate("el => ({ tones: new Set([...el.querySelectorAll('[data-cell] div[style*=background]')].map(d => d.style.background)).size, says: el.innerText })")
            if before["tones"] > 1 or "shows with the answer" not in before["says"]: bad.append(f"the chart gives the plays away before the answer ({before['tones']} tones)")
            n0 = int(await R.locator("[data-rd-asked]").inner_text()); await R.locator("[data-rd-opt]").first.click(); await pg.wait_for_timeout(900)
            after = await C.evaluate("el => ({ tones: new Set([...el.querySelectorAll('[data-cell] div[style*=background]')].map(d => d.style.background)).size, says: el.innerText })")
            print("  chart: tones before", before["tones"], "after", after["tones"], "|", flat(after["says"])[-60:])
            if after["tones"] < 2 or "What each hand does" not in after["says"]: bad.append("the chart does not show the plays with the answer")
            if int(await R.locator("[data-rd-asked]").inner_text()) != n0 + 1 or await R.locator("[data-rd-dots] .rd-dot-right, [data-rd-dots] .rd-dot-wrong").count() != n0 + 1: bad.append("the session tiles and dots do not count the answer")
            await pg.set_viewport_size({"width": 1100, "height": 700}); await pg.wait_for_timeout(500)
            sec = R.locator("section").first; await sec.evaluate("el => el.scrollTo(0, 0)")
            top = await R.locator("[data-rd-line]").evaluate("el => el.getBoundingClientRect().top - el.closest('section').getBoundingClientRect().top")
            if top < 0: bad.append(f"in a small window the top of the question cannot be reached ({top:.0f})")
            await pg.set_viewport_size({"width": 1600, "height": 950}); await pg.wait_for_timeout(400); await R.locator("[data-rd-next]").click()
        # --- pick the bluffs again, eight questions: the five hands differ, and the split is not lopsided
        await P.locator('[data-drill="bluff"]').click(); await P.get_by_label("Which player to play").select_option(index=1); await pg.wait_for_timeout(500)
        splits = []; same = 0; kinds = []
        for k in range(8):
            await pg.wait_for_function("() => { const r = document.querySelector('[data-rangedrill]'); return r && (r.querySelector('[data-rd-check]') || r.querySelector('[role=alert]')); }", timeout=90000)
            if not await R.locator("[data-rd-check]").count(): break
            hs = await R.locator("[data-rd-hand]").evaluate_all("els => els.map(e => e.getAttribute('data-rd-hand'))")
            await R.locator("[data-rd-check]").click(); fr = [flat(x) for x in await R.locator("[data-rd-freq]").all_inner_texts()]
            splits.append(sum(1 for f in fr if int(f.split("%")[0]) >= 50)); kinds.append(len(set(f.split("· ")[1] for f in fr)))
            if len(set(h[0] + h[2] for h in hs)) < len(hs): same += 1
            if k == 0: print("  varied:", hs, fr); print("  ", flat(await R.locator("[data-rd-answer]").inner_text())[:420]); await pg.screenshot(path="/tmp/shots/train_bluff2.png")
            await R.locator("[data-rd-next]").click()
        print("  bettors among the five, question by question:", splits, "| kinds of hand shown:", kinds, "| questions with two hands of the same ranks:", same)
        if same: bad.append("pick the bluffs shows two hands of the same ranks")
        if splits and sum(1 for x in splits if x in (2, 3)) < len(splits) / 2: bad.append("pick the bluffs is lopsided most of the time")
        await P.locator('[data-drill="hands"]').click(); await pg.wait_for_timeout(1200)
        # play one hand to its end, so that the count for the spot is written
        for _ in range(14):
            if await P.locator("[data-over]").count(): break
            if await P.locator("[data-continue]").count(): await P.locator("[data-continue]").click()
            elif await P.locator("[data-act]").count(): await P.locator("[data-act]").first.click()
            await pg.wait_for_timeout(900)

        # --- what was kept, and the Progress page
        kept = await pg.evaluate("() => Object.keys(localStorage).filter(k => k.startsWith('pontiac-practice-count:')).map(k => [k.slice(0, 60), (JSON.parse(localStorage.getItem(k)).missed || []).length])"); print("kept for the spot:", kept)
        if not kept or "missed" not in await pg.evaluate("() => localStorage.getItem(Object.keys(localStorage).find(k => k.startsWith('pontiac-practice-count:')))"): bad.append("the hands waiting to come back are not kept with the spot")
        await pg.get_by_role("button", name="Practice", exact=True).first.click() if False else None
        await pg.locator("nav button, header button", has_text=re.compile(r"^\s*Practice\s*$")).first.click(); await pg.wait_for_timeout(900)
        await pg.locator("[data-progress-tab]").click(); await pg.wait_for_timeout(600)
        G = pg.locator("[data-progress]"); n = flat(await G.locator('[data-tile="n"]').inner_text()) if await G.locator('[data-tile="n"]').count() else ""
        print("progress: decisions", n, "| drills:", [flat(x) for x in await G.locator("[data-progress-drills] tr").all_inner_texts()])
        if not n.isdigit() or int(n) < 1: bad.append("the Progress page does not show the decisions played")
        if await G.locator("[data-progress-drills] tr").count() < 2: bad.append("the Progress page does not show the two range drills")
        await pg.screenshot(path="/tmp/shots/train_progress.png")
        print("page errors:", errs); bad += errs
        print("FAILED: " + "; ".join(bad) if bad else "ALL OK"); await b.close()
asyncio.run(main())
