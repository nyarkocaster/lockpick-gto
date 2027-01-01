import { dayKey, hashText, pickOfDay, streak } from "../src/guided/spotOfDay";
const ok = (c: boolean, m: string) => { if (!c) { console.log("FAIL", m); process.exitCode = 1; } };
const pack = (id: string, n: number, found = true) => ({ id, found, flops: Array.from({ length: n }, (_, i) => ({ file: `${id}_${String(i).padStart(3, "0")}.plib` })) });
const packs = [pack("b", 100), pack("a", 50), pack("gone", 500, false)];
ok(dayKey(new Date(2027, 0, 5)) === "2027-01-05", "the local date");
ok(hashText("2027-01-05#0") === hashText("2027-01-05#0") && hashText("2027-01-05#0") !== hashText("2027-01-06#0"), "a steady number from the date");
const a = pickOfDay(packs, "2027-01-05")!, again = pickOfDay([...packs].reverse(), "2027-01-05")!;
ok(a.of === 150 && a.pack.id !== "gone", "only packs that are on the computer: " + a.of);
ok(a.pack.id === again.pack.id && a.flop.file === again.flop.file, "the same day gives the same spot whatever order the packs are listed in");
// a year of days spreads over the flops, and "another one" moves on
const seen = new Set<string>(); for (let d = 1; d <= 365; d++) { const p = pickOfDay(packs, dayKey(new Date(2027, 0, d)))!; seen.add(p.flop.file); }
ok(seen.size > 100, "a year of days reaches most of 150 flops: " + seen.size);
const more = new Set<string>(); for (let e = 0; e < 40; e++) more.add(pickOfDay(packs, "2027-01-05", e)!.flop.file);
ok(more.size > 30, "another one gives other flops: " + more.size);
ok(pickOfDay([pack("gone", 5, false)], "2027-01-05") === null && pickOfDay([], "2027-01-05") === null, "no packs, no spot");
// days in a row
ok(streak(["2027-01-03", "2027-01-04", "2027-01-05"], "2027-01-05") === 3, "three days up to today");
ok(streak(["2027-01-03", "2027-01-04"], "2027-01-05") === 2, "today not done yet: the run up to yesterday still shows");
ok(streak(["2027-01-01", "2027-01-03"], "2027-01-05") === 0 && streak([], "2027-01-05") === 0, "a gap ends it");
ok(streak(["2026-12-31", "2027-01-01"], "2027-01-01") === 2, "across the new year");
if (!process.exitCode) console.log("spot of the day: all checks passed");
