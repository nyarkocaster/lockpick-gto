import { readLock, lockPercents } from "../src/guided/typedLock";
const ok = (c: boolean, m: string) => { if (!c) { console.log("FAIL", m); process.exitCode = 1; } };
const eq = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);
// a decision with nobody having bet: check, a third of the pot, three quarters, all-in (pot 100)
const OPEN = ["Check", "Bet 33", "Bet 75", "All-in 400"], OA = [0, 33, 75, 400];
// a decision facing a bet
const FACING = ["Fold", "Call", "Raise 90", "All-in 400"], FA = [0, 30, 90, 400];
const rd = (t: string, a = OPEN, am = OA) => { const r = readLock(t, a, am, 100); if (!r.ok) throw new Error(t + ": " + r.problem); return r.lock; };
const bad = (t: string, a = OPEN, am = OA) => { const r = readLock(t, a, am, 100); return r.ok ? "" : r.problem; };

let l = rd("always bet two pair");
ok(eq(l.types, ["Two pair"]) && eq(l.plays, [1, 2, 3]) && l.share === 1 && l.says === "Two pair: always bet (any size)", "always bet two pair: " + JSON.stringify(l));
// what two pair does now: check 40, small 40, big 20, all-in 0 -> the bets keep their proportions in 100
ok(eq(lockPercents([0.4, 0.4, 0.2, 0], l, OPEN), [0, 67, 33, 0]), "always bet: " + lockPercents([0.4, 0.4, 0.2, 0], l, OPEN));
// hands that never bet now: the bets share it evenly
ok(eq(lockPercents([1, 0, 0, 0], l, OPEN), [0, 34, 33, 33]) || eq(lockPercents([1, 0, 0, 0], l, OPEN), [0, 33, 34, 33]) || eq(lockPercents([1, 0, 0, 0], l, OPEN), [0, 33, 33, 34]), "always bet from all checks: " + lockPercents([1, 0, 0, 0], l, OPEN));

l = rd("never raise", FACING, FA);
ok(eq(l.types, []) && eq(l.plays, [2, 3]) && l.share === 0 && l.says === "Every hand: never raise (any size)", "never raise: " + JSON.stringify(l));
ok(eq(lockPercents([0.5, 0.3, 0.15, 0.05], l, FACING), [62, 38, 0, 0]) || eq(lockPercents([0.5, 0.3, 0.15, 0.05], l, FACING), [63, 37, 0, 0]), "never raise keeps fold and call in proportion: " + lockPercents([0.5, 0.3, 0.15, 0.05], l, FACING));
// a hand that only raises now: with raises gone it calls
ok(eq(lockPercents([0, 0, 1, 0], l, FACING), [0, 100, 0, 0]), "a hand that only raised now calls: " + lockPercents([0, 0, 1, 0], l, FACING));

l = rd("check top pair 70%");
ok(eq(l.types, ["Top pair"]) && eq(l.plays, [0]) && Math.abs(l.share - 0.7) < 1e-9 && l.says === "Top pair: 70% of the time check", "check top pair 70%: " + JSON.stringify(l));
ok(eq(lockPercents([0.2, 0.6, 0.2, 0], l, OPEN), [70, 22, 8, 0]) || eq(lockPercents([0.2, 0.6, 0.2, 0], l, OPEN), [70, 23, 7, 0]), "70% check: " + lockPercents([0.2, 0.6, 0.2, 0], l, OPEN));

l = rd("Bets big with sets or better half the time.");
ok(eq(l.plays, [2]) && l.share === 0.5 && l.types.includes("Three of a kind") && l.types.includes("Full house") && l.types.includes("Straight flush") && !l.types.includes("Two pair"), "sets or better, big, half: " + JSON.stringify(l));
ok(l.says === "Three of a kind or better: 50% of the time bet the largest size", "or better reads back short: " + l.says);
l = rd("never bluffs");   // "bluffs" is both the hands (no pair) and the play
ok(eq(l.types, ["No pair"]) && l.share === 0 && eq(l.plays, [1, 2, 3]), "never bluffs: " + JSON.stringify(l));
ok(eq(lockPercents([0.5, 0.3, 0.2, 0], l, OPEN), [100, 0, 0, 0]), "no bluffs: all checks");
l = rd("bet 75% pot with flush draws and gutshots 40%");
ok(eq(l.plays, [2]) && Math.abs(l.share - 0.4) < 1e-9 && eq(l.types, ["Flush draw", "Gutshot"]) && /75% of the pot/.test(l.says), "a size and a share: " + JSON.stringify(l));
l = rd("always jams draws");
ok(eq(l.plays, [3]) && eq(l.types, ["Flush draw", "Open-ended straight draw", "Gutshot"]), "jam draws: " + JSON.stringify(l));
l = rd("folds weak pairs and air every time", FACING, FA);
ok(eq(l.plays, [0]) && l.share === 1 && eq(l.types, ["Low pair", "No pair"]), "fold weak pairs and air: " + JSON.stringify(l));
l = rd("calls with any pair", FACING, FA);
ok(eq(l.plays, [1]) && eq(l.types, ["Overpair", "Top pair", "Middle pair", "Low pair"]), "any pair: " + JSON.stringify(l));
l = rd("raise small a third of the time", FACING, FA);
ok(eq(l.plays, [2]) && Math.abs(l.share - 1 / 3) < 1e-9 && eq(l.types, []), "raise small a third: " + JSON.stringify(l));
l = rd("bets the smallest size with everything");
ok(eq(l.plays, [1]) && eq(l.types, []) && l.share === 1, "smallest with everything: " + JSON.stringify(l));
// the word "bet" facing a bet means the raises
ok(eq(rd("never bets", FACING, FA).plays, [2, 3]), "bet means raise when facing one");
// things it cannot do are said, not guessed
ok(/no fold/i.test(bad("always fold top pair")) && /no check/i.test(bad("check", FACING, FA)) && /no call/i.test(bad("always call")), "plays that are not there: " + bad("always fold top pair"));
ok(/No play was found/.test(bad("two pair")) && /Type what/.test(bad("  ")) && /no all-in/i.test(bad("jam", ["Check", "Bet 33"], [0, 33])), "nothing to read");
// percentages always add up to 100
for (const now of [[0.333, 0.333, 0.334, 0], [0.01, 0.01, 0.01, 0.97], [0, 0, 0, 1]]) for (const t of ["always bet", "never bet", "check 35%", "bet small 12%"]) {
  const p = lockPercents(now, rd(t), OPEN); ok(p.reduce((a, x) => a + x, 0) === 100 && p.every((x) => x >= 0), `${t} on ${now}: ${p}`);
}
if (!process.exitCode) console.log("typed lock: all checks passed");
