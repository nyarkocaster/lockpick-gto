import { chartFigures, huBands, statCheck, kindOf, THUMB, CHECK_FEW, bandText } from "../src/guided/statCheck";
import { sessionStats } from "../src/guided/handStats";
import type { Preflop } from "../src/guided/api3";
import hu20 from "../src/assets/preflop/hu_20bb.json";
import hu40 from "../src/assets/preflop/hu_40bb_noante.json";
const ok = (c: boolean, m: string) => { if (!c) { console.log("FAIL", m); process.exitCode = 1; } };
const near = (a: number, b: number, tol = 1e-6) => Math.abs(a - b) < tol;

// ---- a chart small enough to work by hand
// Small blind: folds 20%, limps 30%, raises 50%. After a limp the big blind checks 60% and raises 40%; the small
// blind then folds half and calls half. Facing the raise the big blind folds 40%, calls 50% and re-raises 10%;
// the small blind then folds 70% and calls 30%.
const node = (id: number, player: string, actions: string[], freqs: number[], next: number[]) => ({ id, path: "", player, situation: "", actions, amounts_bb: [], freqs, reach: 0, strategy: [], range: [], next });
const toy = { nodes: [
  node(0, "Small blind", ["Fold", "Limp", "Raise to 2"], [0.2, 0.3, 0.5], [-1, 1, 3]),
  node(1, "Big blind", ["Check", "Raise to 3"], [0.6, 0.4], [-1, 2]),
  node(2, "Small blind", ["Fold", "Call"], [0.5, 0.5], [-1, -1]),
  node(3, "Big blind", ["Fold", "Call", "Re-raise to 5"], [0.4, 0.5, 0.1], [-1, -1, 4]),
  node(4, "Small blind", ["Fold", "Call"], [0.7, 0.3], [-1, -1]),
] } as unknown as Preflop;
const f = chartFigures(toy);
// small blind plays 80% of hands; big blind puts money in by choice when it raises a limp (0.3 x 0.4) or continues against a raise (0.5 x 0.6)
ok(near(f.vpip, (0.8 + 0.12 + 0.3) / 2), "played the hand: " + f.vpip);
ok(near(f.pfr, (0.5 + 0.12 + 0.05) / 2), "raised: " + f.pfr);
// one raise faced by the other player: the small blind after limp-raise (0.12, never re-raises), the big blind against the open (0.5, re-raises 10%)
ok(near(f.threeBet, 0.05 / 0.62), "re-raised: " + f.threeBet);
ok(near(f.foldTo3, 0.7), "folded to a re-raise: " + f.foldTo3);
// a flop for both unless someone folded: total fold reach is 0.2 + 0.06 + 0.2 + 0.035
ok(near(f.sawFlop, 1 - 0.495), "saw the flop: " + f.sawFlop);

// ---- the shipped charts read sensibly, and the band spans them
const a = chartFigures(hu20 as unknown as Preflop), b = chartFigures(hu40 as unknown as Preflop);
for (const [name, x] of [["20 bb", a], ["40 bb", b]] as const) {
  ok(x.vpip > 0.6 && x.vpip < 0.95 && x.pfr > 0.15 && x.pfr < x.vpip && x.threeBet > 0.05 && x.threeBet < 0.5 && x.foldTo3 > 0.2 && x.foldTo3 < 0.9 && x.sawFlop > 0.4 && x.sawFlop < x.vpip + 0.1, `${name}: ` + JSON.stringify(x));
}
const bands = huBands([hu20, hu40] as unknown as Preflop[]);
ok(near(bands.vpip!.lo, Math.min(a.vpip, b.vpip)) && near(bands.vpip!.hi, Math.max(a.vpip, b.vpip)) && bands.cbet === undefined, "band is the lowest to the highest chart");
ok(bandText({ lo: 0.8, hi: 0.803 }) === "about 80%" && bandText({ lo: 0.2, hi: 0.27 }) === "20% to 27%", "band in words");

// ---- the check on a session
ok(kindOf(2) === "hu" && kindOf(4) === "short" && kindOf(6) === "six" && kindOf(9) === "full", "table kinds");
const hand6 = (i: number, play: "fold" | "call" | "raise") => `PokerStars Hand #${i}: Hold'em No Limit ($1/$2 USD) - 2026/01/01 12:00:00 ET
Table 'T' 6-max Seat #1 is the button
Seat 1: A ($200 in chips)
Seat 2: B ($200 in chips)
Seat 3: C ($200 in chips)
Seat 4: Hero ($200 in chips)
Seat 5: D ($200 in chips)
Seat 6: E ($200 in chips)
B: posts small blind $1
C: posts big blind $2
*** HOLE CARDS ***
Dealt to Hero [Ah Kd]
Hero: ${play === "fold" ? "folds" : play === "call" ? "calls $2" : "raises $4 to $6"}
D: folds
E: folds
A: folds
B: folds
${play === "fold" ? "" : play === "call" ? "C: checks\n*** FLOP *** [Ks 7d 2c]\nC: checks\nHero: checks\n*** TURN *** [Ks 7d 2c] [9h]\nC: checks\nHero: checks\n*** RIVER *** [Ks 7d 2c 9h] [3s]\nC: checks\nHero: checks\n*** SHOW DOWN ***" : "C: folds"}
*** SUMMARY ***`;
const hu = (i: number) => `PokerStars Hand #9${i}: Hold'em No Limit ($1/$2 USD) - 2026/01/01 12:00:00 ET
Table 'U' 2-max Seat #1 is the button
Seat 1: Hero ($200 in chips)
Seat 2: Bo ($200 in chips)
Hero: posts small blind $1
Bo: posts big blind $2
*** HOLE CARDS ***
Dealt to Hero [Ah Kd]
Hero: folds
*** SUMMARY ***`;
// 100 six-handed hands: 50 limped, 10 raised, 40 folded; and 5 heads-up hands that must not be counted
const text = [...Array.from({ length: 100 }, (_, i) => hand6(i, i < 50 ? "call" : i < 60 ? "raise" : "fold")), ...Array.from({ length: 5 }, (_, i) => hu(i))].join("\n\n\n");
const all = sessionStats(text);
ok(all.hands === 105 && all.tables[6] === 100 && all.tables[2] === 5, "table sizes counted: " + JSON.stringify(all.tables));
const only = sessionStats(text, (n) => n === 6);
ok(only.hands === 100 && only.players.find((p) => p.hero)!.name === "Hero" && only.players.find((p) => p.hero)!.hands === 100 && !only.players.some((p) => p.name === "Bo"), "only the six-handed hands");
const c = statCheck(text);
ok(c.hero === "Hero" && c.kind === "six" && c.hands === 100 && c.allHands === 105, "the check picks the table most hands were at: " + JSON.stringify([c.kind, c.hands, c.allHands]));
const row = (k: string) => c.rows.find((r) => r.key === k)!;
ok(row("vpip").verdict === "above" && row("vpip").made === 60 && row("vpip").chances === 100 && row("vpip").band === THUMB.six.vpip && /60% against 19% to 27%/.test(row("vpip").text), "plays too many hands: " + row("vpip").text);
ok(row("pfr").verdict === "unclear" && /Nothing clear yet/.test(row("pfr").text), "10% raised against 15% to 23% is not clear at 100 hands: " + row("pfr").verdict + " " + row("pfr").low + " " + row("pfr").high);
ok(row("threeBet").verdict === "none" && row("sawFlop").verdict === "noref", "no chances, and no reference: " + row("threeBet").verdict + " " + row("sawFlop").verdict);
ok(row("showdown").verdict === "above" && row("showdown").chances === 50, "showdown every time: " + row("showdown").text);
ok(row("cbet").verdict === "none" || row("cbet").chances < CHECK_FEW, "no flop bets after raising");
// few chances: no verdict
const few = statCheck(Array.from({ length: CHECK_FEW - 1 }, (_, i) => hand6(i, "call")).join("\n\n\n"));
ok(few.rows.find((r) => r.key === "vpip")!.verdict === "few", "too few hands gives no verdict");
// heads-up: the reference comes from the charts handed in; without them there is none
const huText = Array.from({ length: 60 }, (_, i) => hu(i)).join("\n\n\n");
const none = statCheck(huText), withCharts = statCheck(huText, bands);
ok(none.kind === "hu" && none.rows.find((r) => r.key === "vpip")!.verdict === "noref", "heads-up without charts");
const v = withCharts.rows.find((r) => r.key === "vpip")!;
ok(v.verdict === "below" && v.share === 0 && /hands that show a profit are being folded/.test(v.text), "folding every small blind is below the charts: " + v.text);
ok(withCharts.rows.find((r) => r.key === "cbet")!.verdict === "none", "no flops");
// nobody dealt in: nothing to check
ok(statCheck(huText.replace(/Dealt to Hero \[Ah Kd\]\n/g, "*** x ***\n")).rows.length === 0, "no player to check");
if (!process.exitCode) console.log("stat check: all checks passed");
