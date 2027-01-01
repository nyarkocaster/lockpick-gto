import { cellName, combosOf, paintCells, paintNodes, paintable, scorePaint, HELD_MIN } from "../src/guided/chartPaint";
import type { Preflop } from "../src/guided/api3";
import hu20 from "../src/assets/preflop/hu_20bb.json";
const ok = (c: boolean, m: string) => { if (!c) { console.log("FAIL", m); process.exitCode = 1; } };
const chart = hu20 as unknown as Preflop;
ok(cellName(0, 0) === "AA" && cellName(0, 1) === "AKs" && cellName(1, 0) === "AKo" && cellName(12, 12) === "22" && cellName(3, 11) === "J3s" && cellName(11, 3) === "J3o", "square names");
ok(combosOf("AA") === 6 && combosOf("AKs") === 4 && combosOf("AKo") === 12, "combinations");
const nodes = paintNodes(chart);
ok(nodes.length >= 4 && nodes[0].id === 0 && nodes.every((n, i) => i === 0 || n.reach <= nodes[i - 1].reach) && nodes.every((n) => n.reach >= 0.02), "decisions worth painting, the most common first: " + nodes.map((n) => n.situation).join(" | "));
const root = chart.nodes[0]; const cells = paintCells(chart, root);
ok(cells.length === 169 && cells.every((c) => c.cls >= 0) && cells.every(paintable), "the first decision holds every hand");
const aa = cells[0];
ok(aa.name === "AA" && Math.abs(aa.freqs.reduce((a, x) => a + x, 0) - 1) < 1e-6 && aa.freqs[0] < 0.01, "aces never fold: " + aa.freqs);
// painting what the chart does most is right everywhere
const most = cells.map((c) => c.most);
let s = scorePaint(cells, most, 0.02);
ok(s.squares === 169 && s.painted === 169 && s.right === 169 && s.per100 === 0 && !s.misses.length && Math.abs(s.hands - 1326) < 1e-6 && Math.abs(s.handsRight - 1326) < 1e-6, "the chart's own picture scores full: " + JSON.stringify([s.right, s.hands]));
// folding everything: wrong wherever folding is under 5% and costs more than the noise; the cost is counted per hundred hands
const fold = root.actions.indexOf("Fold");
s = scorePaint(cells, cells.map(() => fold), 0.02);
ok(s.right < 60 && s.per100 > 5 && s.misses.length === 169 - s.right && s.misses[0].loss * s.misses[0].combos >= s.misses[1].loss * s.misses[1].combos && s.marks.filter((m) => m === "wrong").length === s.misses.length, "folding every button: " + JSON.stringify([s.right, s.per100.toFixed(1), s.misses[0]]));
// a mixed square accepts either play the chart makes at least 5% of the time
const mixed = cells.findIndex((c) => c.freqs.filter((f) => f >= 0.05).length >= 2);
ok(mixed >= 0, "a mixed square exists");
const second = cells[mixed].freqs.map((f, i) => [f, i]).filter(([f, i]) => f >= 0.05 && i !== cells[mixed].most)[0][1];
const alt = [...most]; alt[mixed] = second;
ok(scorePaint(cells, alt, 0.02).right === 169 && scorePaint(cells, alt, 0.02).main === 168 && scorePaint(cells, most, 0.02).main === 169, "the other play of a mixed hand is right too, but is not the main play");
// blanks are not right, and are told apart from wrong
const half = most.map((p, i) => (i % 2 ? p : -1));
s = scorePaint(cells, half, 0.02);
ok(s.painted === 84 && s.right === 84 && s.marks.filter((m) => m === "blank").length === 85 && s.handsRight < s.hands, "half painted: " + JSON.stringify([s.painted, s.right]));
// a later decision: hands no longer held are not part of the painting
const later = chart.nodes.find((n) => n.situation.includes("Small blind facing a raise to 3"))!;
const lc = paintCells(chart, later);
const out = lc.filter((c) => !paintable(c)).length;
s = scorePaint(lc, lc.map((c) => c.most), 0.02);
ok(out > 0 && s.squares === 169 - out && s.marks.filter((m) => m === "").length === out && s.right === s.squares && s.hands < 1326 && HELD_MIN === 0.02, "only hands held are painted: " + JSON.stringify([s.squares, out, s.hands.toFixed(0)]));
if (!process.exitCode) console.log("chart painting: all checks passed");
