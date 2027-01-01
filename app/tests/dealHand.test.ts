import { afterPlay, classOf, coverage, dealCards, packFor, pathAfter, pickFlop, playWords, stepWord, villainPlay } from "../src/guided/dealHand";
import type { Preflop } from "../src/guided/api3";
import a20 from "../src/assets/preflop/hu_20bb.json"; import n20 from "../src/assets/preflop/hu_20bb_noante.json";
import n10 from "../src/assets/preflop/hu_10bb_noante.json"; import n40 from "../src/assets/preflop/hu_40bb_noante.json"; import a15 from "../src/assets/preflop/hu_15bb.json"; import a25 from "../src/assets/preflop/hu_25bb.json";
const ok = (c: boolean, m: string) => { if (!c) { console.log("FAIL", m); process.exitCode = 1; } };
ok(stepWord("Raise to 3") === "raise 3" && stepWord("Re-raise to 7.5") === "raise 7.5" && stepWord("Limp") === "limp" && stepWord("All-in") === "all-in" && stepWord("Call") === "call", "plays as the chart writes them");
ok(playWords("Raise to 3") === "raises to 3" && playWords("Re-raise to 5") === "re-raises to 5" && playWords("Limp") === "limps" && playWords("All-in") === "goes all-in" && playWords("Check") === "checks" && playWords("Fold") === "folds", "plays in the story");
// in every chart: each step's written line is the next decision's own path, every line that reaches a flop is one the
// chart lists, and every line the chart lists is reached
for (const [name, raw] of [["20 ante", a20], ["20", n20], ["10", n10], ["40", n40], ["15 ante", a15], ["25 ante", a25]] as const) {
  const chart = raw as unknown as Preflop; const flops = new Set<string>(); let folds = 0, allins = 0;
  for (const node of chart.nodes) node.actions.forEach((_a, i) => {
    const r = afterPlay(chart, node, i);
    if ("next" in r) { ok(chart.nodes[r.next].path === pathAfter(node, i), `${name}: ${pathAfter(node, i)} against ${chart.nodes[r.next].path}`); return; }
    if (r.end.kind === "fold") folds++; else if (r.end.kind === "allin") allins++;
    else { flops.add(r.end.path); ok(!!r.end.line && r.end.line.pot_bb > 0 && r.end.line.behind_bb > 0, `${name}: the chart has no entry for the flop line ${r.end.path}`); }
  });
  ok(folds > 3 && allins > 2 && flops.size === chart.lines.length && chart.lines.every((l) => flops.has(l.path)), `${name}: ${flops.size} flop lines against ${chart.lines.length} listed`);
}
const chart = n20 as unknown as Preflop;
// a fold and an all-in call end the hand before the flop
const root = chart.nodes[0];
const fold = afterPlay(chart, root, root.actions.indexOf("Fold")); ok("end" in fold && fold.end.kind === "fold" && fold.end.folder === "SB", "the button folds");
const jam = chart.nodes.find((n) => n.path === "SB all-in")!; const call = afterPlay(chart, jam, jam.actions.indexOf("Call"));
ok("end" in call && call.end.kind === "allin", "an all-in and a call");
// packs: matched by stack, ante and line
const pack = (id: string, stack: number, ante: number, line: string, found = true, n = 3) => ({ id, found, stack_bb: stack, ante_bb: ante, preflop_line: line, flops: Array.from({ length: n }, (_x, i) => ({ flop: ["Kh9s6d", "AhAd2c", "7c5c3c"][i % 3], file: `${i}.plib` })) });
const packs = [pack("a", 20, 0, "SB raise 2 > BB call"), pack("b", 20, 0.125, "SB raise 2 > BB call"), pack("c", 20, 0, "SB limp > BB check"), pack("gone", 20, 0, "SB limp > BB raise 3 > SB call", false), pack("empty", 25, 0, "SB limp > BB check", true, 0), { id: "plain", found: true, flops: [{ flop: "Kh9s6d", file: "x.plib" }] }];
ok(packFor(packs, 20, 0, "SB raise 2 > BB call")?.id === "a" && packFor(packs, 20, 0.125, "SB raise 2 > BB call")?.id === "b" && packFor(packs, 20, 0, "SB limp > BB check")?.id === "c", "the pack for a line");
ok(packFor(packs, 20, 0, "SB limp > BB raise 3 > SB call") === null && packFor(packs, 25, 0, "SB limp > BB check") === null && packFor(packs, 15, 0, "SB raise 2 > BB call") === null, "a pack that has gone, an empty one, another stack");
const cov = coverage(chart, packs, 20, 0);
ok(cov.length === chart.lines.length && cov[0].freq >= cov[1].freq && cov.filter((c) => c.pack).length === 2, "which lines have a pack: " + cov.map((c) => `${c.path}:${c.pack?.id ?? "-"}`).join(" | "));
// a flop never uses a card that is held
ok(pickFlop(packs[0].flops, "AhKh", 0)?.flop === "7c5c3c" && pickFlop(packs[0].flops, "AhKh", 0.99)?.flop === "7c5c3c" && pickFlop(packs[0].flops, "QsQc", 0.5)?.flop === "AhAd2c" && pickFlop(packs[0].flops, "QsQc", 0.99)?.flop === "7c5c3c", "flops without the cards held");
ok(pickFlop([{ flop: "AhKh2c" }], "AhQd", 0.5) === null, "no flop left");
// cards: two different ones, every hand possible
let seed = 12345; const roll = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
const seen = new Set<string>(); let pairs = 0;
for (let i = 0; i < 20000; i++) { const c = dealCards(roll); ok(c.length === 4 && c.slice(0, 2) !== c.slice(2), "two cards: " + c); seen.add(c); if (c[0] === c[2]) pairs++; ok(classOf(chart, c) >= 0, "in the chart: " + c); }
ok(seen.size > 1300 && Math.abs(pairs / 20000 - 78 / 1326) < 0.01, `every hand comes up, pairs about one in seventeen: ${seen.size} ${pairs}`);
ok(classOf(chart, "AhKd") === chart.classes.indexOf("AKo") && classOf(chart, "7c7d") === chart.classes.indexOf("77") && classOf(chart, "9s8s") === chart.classes.indexOf("98s"), "the kind of hand");
// the other player's play follows the chart's shares
const counts = root.actions.map(() => 0); for (let i = 0; i < 20000; i++) counts[villainPlay(root, roll())]++;
ok(root.freqs.every((f, i) => Math.abs(counts[i] / 20000 - f) < 0.015), "drawn as often as the chart plays it: " + counts.map((c) => (c / 20000).toFixed(3)) + " against " + root.freqs);
ok(villainPlay(root, 0) === root.freqs.findIndex((f) => f > 0) && villainPlay(root, 1) === root.actions.length - 1 - [...root.freqs].reverse().findIndex((f) => f > 0), "the ends of the roll");
if (!process.exitCode) console.log("a hand from the deal: all checks passed");
