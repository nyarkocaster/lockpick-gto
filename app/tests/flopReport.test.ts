import { flopReport, kindOf, playLabel, reportSummary } from "../src/guided/flopReport";
import type { PackFlop } from "../src/guided/api";
let fails = 0; const ok = (name: string, pass: boolean, got?: unknown) => { if (!pass) { fails++; console.log("FAIL " + name, got === undefined ? "" : JSON.stringify(got)); } };
const near = (a: number, b: number) => Math.abs(a - b) < 1e-9;
const mk = (flop: string, height: string, suits: string, second: number, plays: [string, number][], extra: Partial<PackFlop> = {}): PackFlop => ({ flop, file: flop + ".plib", bytes: 1, accuracy_pct: 0.3, weight: 1, height, pairing: "unpaired", suits, connected: "disconnected", first_bets: 0, second_bets: second, first_player: "BB", second_player: "SB", equity: [0.55, 0.45], ev_bb: [2.4, 1.8], present: true, first_plays: [["check", 1]], second_plays: plays, ...extra });
const flops: PackFlop[] = [
  mk("AhKd2c", "ace high", "rainbow", 0.9, [["check", 0.1], ["bet0.33", 0.8], ["bet0.75", 0.1]]),
  mk("Ah7d2c", "ace high", "rainbow", 0.7, [["check", 0.3], ["bet0.33", 0.7], ["bet0.75", 0]]),
  mk("7h6h5c", "seven high or lower", "two-tone", 0.3, [["check", 0.7], ["bet0.33", 0.05], ["bet0.75", 0.25]]),
  mk("6h5h4h", "seven high or lower", "one suit", 0.2, [["check", 0.8], ["bet0.33", 0.1], ["bet0.75", 0.1]], { weight: 3 }),
  mk("Qh9d2c", "king to jack high", "rainbow", 0.6, [["check", 0.4], ["bet0.33", 0.6]], { present: false }),
];
ok("words the packs use are read", kindOf(flops[2], "suits") === "two" && kindOf(flops[3], "suits") === "one" && kindOf(flops[0], "height") === "ace" && kindOf(mk("x", "low", "monotone", 0, []), "suits") === "one" && kindOf(mk("x", "low", "monotone", 0, []), "height") === "low");
ok("an unknown word is kept apart", kindOf(mk("x", "wibble", "rainbow", 0, []), "height") === "other");
ok("labels", playLabel("bet0.33") === "Bet 33%" && playLabel("check") === "Check" && playLabel("allin") === "All-in" && playLabel("bet1") === "Bet 100%");
const r = flopReport(flops, "height");
ok("flops whose files are missing are left out", r.all.flops === 4 && r.rows.length === 2, [r.all.flops, r.rows.map((x) => x.key)]);
ok("groups come in the set order", r.rows.map((x) => x.key).join() === "ace,low");
const ace = r.rows[0], low = r.rows[1];
ok("a plain average", near(ace.secondBets, 0.8) && ace.flops === 2);
ok("weights count", near(low.secondBets, (0.3 * 1 + 0.2 * 3) / 4) && near(low.share, 4 / 6), [low.secondBets, low.share]);
ok("the range inside a group", near(ace.secondLow, 0.7) && near(ace.secondHigh, 0.9));
ok("plays are averaged and sorted from check upward", ace.secondPlays.map((p) => p.name).join() === "check,bet0.33,bet0.75" && near(ace.secondPlays[1].share, 0.75) && near(ace.secondPlays.reduce((t, p) => t + p.share, 0), 1), ace.secondPlays);
ok("a play missing on one flop counts as never", near(flopReport([flops[0], mk("Ah3d2c", "ace high", "rainbow", 0.5, [["check", 0.5], ["bet0.33", 0.5]])], "height").rows[0].secondPlays[2].share, 0.05));
ok("the whole pack", near(r.all.secondBets, (0.9 + 0.7 + 0.3 + 0.2 * 3) / 6) && r.all.thin === true && near(r.all.equity[0], 0.55));
ok("small groups are marked thin", ace.thin && low.thin);
ok("nothing is said about thin groups", reportSummary(r, "the small blind", "height") === "");
const many = [...Array(6)].flatMap((_, i) => [mk(`A${i}`, "ace high", "rainbow", 0.85, [["check", 0.15], ["bet0.33", 0.8], ["bet0.75", 0.05]]), mk(`L${i}`, "seven high or lower", "rainbow", 0.35, [["check", 0.65], ["bet0.33", 0.1], ["bet0.75", 0.25]])]);
const s = reportSummary(flopReport(many, "height"), "the small blind", "height");
ok("the summary names the extremes and the size change", s.includes("most on ace high flops (85%)") && s.includes("least on seven high or lower flops (35%)") && s.includes("33% of the pot on the first, 75% on the second"), s);
const flat = [...Array(6)].flatMap((_, i) => [mk(`A${i}`, "ace high", "rainbow", 0.5, [["check", 0.5], ["bet0.33", 0.5]]), mk(`L${i}`, "seven high or lower", "rainbow", 0.52, [["check", 0.48], ["bet0.33", 0.52]])]);
ok("no difference is said as such", reportSummary(flopReport(flat, "height"), "the small blind", "height").includes("does not decide it"));
ok("an empty pack", flopReport([], "suits").rows.length === 0 && flopReport([], "suits").all.flops === 0);
if (fails) { console.log(`${fails} FAILED`); process.exit(1); }
console.log("flop report: all checks passed");
