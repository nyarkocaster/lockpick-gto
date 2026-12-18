# A sweep for formatting faults at one window size: walks the main pages and practice states, lists text that is cut,
# boxes that scroll where the page is meant to fit, labels that wrap and things off the edge, and saves a picture of
# each state to /tmp/work/sweep. Run: fmt_sweep.py 1366 768   (the devserver must be able to fetch a pack)
import asyncio, json, sys, time
from playwright.async_api import async_playwright
W, H = int(sys.argv[1]), int(sys.argv[2]); tag = f"{W}x{H}"
PROBE = """() => {
  const out = []; const vis = (e) => e.offsetParent !== null && e.getClientRects().length;
  const name = (e) => (e.getAttribute('data-testid') || [...e.attributes].filter(a => a.name.startsWith('data-') && !a.name.startsWith('data-v-')).map(a => a.name).join(',') || e.className.toString().split(' ').slice(0, 3).join('.') || e.tagName).slice(0, 60);
  if (document.documentElement.scrollWidth > window.innerWidth + 2) out.push(['page wider than the window', document.documentElement.scrollWidth - window.innerWidth, '']);
  for (const e of document.querySelectorAll('*')) {
    if (!vis(e)) continue; const cs = getComputedStyle(e); const r = e.getBoundingClientRect(); if (r.width < 8 || r.height < 8) continue;
    // a box that scrolls though the page is meant to fit
    if ((cs.overflowY === 'auto' || cs.overflowY === 'scroll') && e.scrollHeight > e.clientHeight + 6 && e.clientHeight > 40) out.push(['scrolls', e.scrollHeight - e.clientHeight, name(e)]);
    // text cut short sideways
    if ((cs.overflowX === 'hidden' || cs.textOverflow === 'ellipsis') && e.scrollWidth > e.clientWidth + 2 && e.childElementCount === 0 && e.textContent.trim()) out.push(['text cut', e.scrollWidth - e.clientWidth, name(e) + ': ' + e.textContent.trim().slice(0, 50)]);
    // a button or tab whose label wraps
    if ((e.tagName === 'BUTTON' || e.getAttribute('role') === 'tab') && e.childElementCount <= 2) { const lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.4; if (r.height > lh * 2.4 + 16 && e.textContent.trim().length < 40 && !e.querySelector('.tcard, svg, img')) out.push(['button wraps', Math.round(r.height), e.textContent.trim().slice(0, 40)]); }
    // something sticking out of the window
    if (r.right > window.innerWidth + 2 && r.left < window.innerWidth && cs.position !== 'fixed' && e.childElementCount === 0 && e.textContent.trim()) out.push(['off the right edge', Math.round(r.right - window.innerWidth), name(e) + ': ' + e.textContent.trim().slice(0, 40)]);
  }
  // rows of controls that wrap onto a second line
  for (const e of document.querySelectorAll('.flex.flex-wrap, [data-toolrow]')) { if (!vis(e) || e.children.length < 4) continue; const tops = new Set([...e.children].filter(vis).map(c => Math.round(c.getBoundingClientRect().top / 8))); const r = e.getBoundingClientRect(); if (tops.size > 1 && r.top < 140) out.push(['top bar wraps', tops.size, name(e)]); }
  const seen = new Set(); return out.filter(o => { const k = o[0] + o[2]; if (seen.has(k)) return false; seen.add(k); return true; });
}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width": W, "height": H}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:5173/"); await pg.wait_for_timeout(2500)
        now = int(time.time()); rows = [[now - 3600 * k, 1, 3, 90, 0, 1, 0, 1] for k in range(1, 7)] + [[now - 3600 * k, 0, 2, 30, 0, 0, 1, 2] for k in range(1, 5)] + [[now - 3600 * k, 2, 4, 250, 0, 1, 1, 0] for k in range(1, 4)] + [[now - 3600 * k, 1, 0, 0, 0, 1, 1, 1] for k in range(1, 30)] + [[now - 100, 0, 0, 0, 1], [now - 90, 0, 3, 0, 2], [now - 80, 0, 0, 0, 3], [now - 70, 0, 0, 0, 4]]
        await pg.evaluate("r => { localStorage.clear(); localStorage.setItem('lockpick-progress', JSON.stringify(r)); }", rows); await pg.reload(); await pg.wait_for_timeout(1500)
        nav = lambda name: pg.locator("header, nav").get_by_text(name, exact=True).first
        found = {}
        async def look(state, wait=700):
            await pg.wait_for_timeout(wait); r = await pg.evaluate(PROBE); found[state] = r; await pg.screenshot(path=f"/tmp/work/sweep/{tag}_{state}.png")
        await look("setup")
        await nav("About").click(); await look("about")
        await nav("Library").click(); await pg.wait_for_timeout(500); await pg.locator('[data-tab="packs"]').click(); await look("packs_none")
        await pg.locator('[data-offer="lockpick-library-hu-15bb-no-ante"] [data-offer-get]').click(); await pg.locator("[data-offer-added]").wait_for(timeout=120000); await look("packs_one", 1200)
        await nav("Practice").click(); await look("hub_charts", 1200)
        await pg.get_by_role("tab", name="Solved spots").click(); await look("hub_spots")
        await pg.locator("[data-boards-tab]").click(); await pg.locator("[data-bd-question]").wait_for(timeout=20000); await look("boards_q", 900)
        await pg.locator("[data-bd-opt]").first.click(); await look("boards_a", 900)
        await pg.locator("[data-progress-tab]").click(); await look("progress")
        # a two-player solve
        await nav("Study a spot").click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Tournament").click(); await pg.get_by_role("button", name="Heads-up", exact=True).click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Study a spot").first.click(); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Clear", exact=True).click()
        for c in ["K♥", "9♠", "6♦", "4♣"]: await pg.get_by_role("group", name="Board cards").get_by_role("button", name=c, exact=True).click()
        await look("setup_ready", 2000)
        await pg.get_by_role("button", name="Solve this spot").click()
        await pg.wait_for_function("() => [...document.querySelectorAll('.res-grid button.action-row')].some(e => e.offsetParent !== null) && ![...document.querySelectorAll('[role=progressbar]')].some(e => e.offsetParent !== null)", timeout=300000); await look("result", 1500)
        await pg.locator("[data-toolrow] button:visible:text-is('Difference')").click(); await look("difference", 1200)
        await pg.get_by_role("button", name="Back to the result").first.click(); await pg.wait_for_timeout(500)
        await pg.locator("[data-toolrow] button:visible:text-is('Practice')").click(); await pg.wait_for_timeout(1500)
        P = pg.locator("[data-practice]:visible"); R = P.locator("[data-rangedrill]")
        await P.get_by_label("When to stop and show the answer").select_option("always")
        await P.locator("[data-act]").first.wait_for(timeout=60000); await look("practice_deciding", 900)
        # play until a late street so the story is long
        for k in range(8):
            if not await P.locator("[data-act]").count(): break
            acts = [" ".join(x.split()) for x in await P.locator("[data-act]").all_inner_texts()]
            await P.locator("[data-act]").nth(next((i for i, a in enumerate(acts) if "Call" in a or "Check" in a), 0)).click(); await P.locator("[data-answer]").wait_for(timeout=30000); await pg.wait_for_timeout(400)
            if await P.locator("[data-next]").count() or k >= 3: break
            if await P.locator("[data-continue]").count(): await P.locator("[data-continue]").click(); await pg.wait_for_timeout(900)
        await look("practice_answer", 700)
        story = await pg.evaluate("() => { const s = document.querySelector('[data-story] .story-now'); const st = s && s.closest('.stage'); if (!s || !st) return null; const a = s.getBoundingClientRect(), b = st.getBoundingClientRect(); return [Math.round(a.bottom - b.bottom), s.textContent.trim()]; }")
        found["practice_answer"].append(["newest story line below the table area by", story[0] if story else "?", story[1] if story else ""]) if story and story[0] > 0 else None
        for mode in ["kind", "bluff", "price"]:
            await P.locator(f'[data-drill="{mode}"]').click()
            await pg.wait_for_function("() => { const r = document.querySelector('[data-rangedrill]'); return r && (r.querySelector('[data-rd-question]') || r.querySelector('[role=alert]')); }", timeout=90000); await look(f"drill_{mode}_q", 900)
            if mode == "bluff": await R.locator("[data-rd-hand]").first.click(); await R.locator("[data-rd-check]").click()
            else:
                await R.locator("[data-rd-opt]").first.click()
                if mode == "price" and await R.locator("[data-rd-part]").count(): await R.locator("[data-rd-part]").click(); await pg.wait_for_timeout(300); await R.locator("[data-rd-opt]").first.click()
            await look(f"drill_{mode}_a", 900)
        print(json.dumps({"size": tag, "errors": errs, "found": {k: v for k, v in found.items() if v}}))
        await b.close()
asyncio.run(main())
