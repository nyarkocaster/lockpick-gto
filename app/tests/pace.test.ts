import { SolvePace, expectedSteps, leftWords, usualSteps } from "../src/guided/pace";
// Real solves, measured with checks/src/speedprobe.rs (percent of the pot at every tenth step). The first rises for a
// while around step 70 before it falls again; the bar must take that without stopping or going back.
const FLOP = [27.03, 11.8, 3.1, 1.52, 0.92, 0.65, 1.16, 1.97, 1.1, 0.66, 0.43]; // close at step 60, then up threefold
const FLOP2 = [24.92, 8.94, 2.5, 1.25, 0.8, 0.84, 1.55, 0.64, 0.42];
const DEEP = [40.06, 27.51, 7.05, 3.87, 2.37, 1.75, 1.76, 3.71, 1.56, 0.95, 0.71, 0.58, 0.5];
const TURN = [43.16, 19.93, 5.25, 2.34, 1.62, 1.21, 1.38, 0.92, 0.72, 0.61, 0.52, 0.45];
const TURN2 = [24.67, 13.26, 3.7, 1.9, 1.17, 0.79, 0.91, 0.49];
const RIVER = [56.36, 6.41, 2.51, 2.02, 1.08, 0.63, 0.83, 0.47];
const SHORT = [9.5, 1.6, 0.72, 0.43]; // 8 bb stacks: done in 40 steps
const FINE = [43.16, 19.93, 5.25, 2.34, 1.62, 1.21, 1.38, 0.92, 0.72, 0.61, 0.52, 0.45, 0.38, 0.34, 0.3, 0.27, 0.24, 0.22, 0.2]; // the same turn, taken to 0.2%
let fails = 0; const ok = (name: string, pass: boolean, got?: unknown) => { if (!pass) { fails++; console.log("FAIL " + name, got ?? ""); } };

function run(name: string, gaps: number[], secPerStep: number, build: number, target = 0.5, cards = 3, spr = 0) {
  const pace = new SolvePace(target, 1000, cards, spr); const total = build + gaps.length * 10 * secPerStep; let prev = 0; let worstStall = 0; let stall = 0; let worstOff = 0; const marks: string[] = []; let leftAtHalf = -1;
  let longestFlat = 0; let beforeEnd = 0;
  for (let t = 0; t <= total + 0.41; t += 0.4) {
    const step = t < build ? 0 : Math.min(gaps.length * 10, Math.floor((t - build) / secPerStep + 1e-9));
    const k = Math.floor(step / 10); const reading = k > 0 ? { step: k * 10, gap: gaps[k - 1] } : null;
    const r = pace.tick(t * 1000, step, reading);
    if (r.pct < prev - 1e-9) { fails++; console.log(`FAIL ${name}: went back at ${t.toFixed(1)}s`); }
    // a stall: the bar moving at under a fifth of the even pace
    const even = (0.4 / total) * 100; if (r.pct - prev < even / 5 && r.pct < 100 && t > build + 2) { stall += 0.4; worstStall = Math.max(worstStall, stall); } else stall = 0;
    longestFlat = worstStall;
    if (t > total * 0.15) worstOff = Math.max(worstOff, Math.abs(r.pct - (t / total) * 100));
    if (Math.abs(t - total / 2) < 0.2 && r.left !== null) leftAtHalf = r.left;
    if (Math.round(t / 0.4) % Math.round(total / 0.4 / 8) === 0) marks.push(`${Math.round((t / total) * 100)}%:${r.pct.toFixed(0)}`);
    if (r.pct < 100) beforeEnd = r.pct;
    prev = r.pct;
  }
  console.log(`${name}: time gone : bar  ${marks.join("  ")}  | furthest from even ${worstOff.toFixed(0)} points, longest stall ${longestFlat.toFixed(1)}s of ${total.toFixed(0)}s, at half time it said ${leftAtHalf.toFixed(0)}s left (really ${(total / 2).toFixed(0)}s)`);
  ok(`${name}: ends at 100`, prev === 100, prev);
  ok(`${name}: the end is not a big jump`, beforeEnd >= 60, beforeEnd);
  ok(`${name}: never slows to a crawl for more than a sixth of the solve`, longestFlat <= total / 6, longestFlat);
  ok(`${name}: within 25 points of even`, worstOff <= 25, worstOff);
  ok(`${name}: time left at half way within a factor of three`, leftAtHalf > total / 6 && leftAtHalf < total * 1.5, leftAtHalf);
}
run("flop, 0.6 s a step", FLOP, 0.6, 1, 0.5, 3, 4.5);
run("flop, big tree, 12 s a step", FLOP, 12, 25, 0.5, 3, 4.5);
run("second flop, 0.3 s a step", FLOP2, 0.3, 0.5, 0.5, 3, 4.4);
run("deep flop, 0.7 s a step", DEEP, 0.7, 1, 0.5, 3, 6);
run("deep flop, stack not known", DEEP, 0.7, 1);
run("short-stack flop, 0.33 s a step", SHORT, 0.33, 0.5, 0.5, 3, 1.5);
run("turn, 0.03 s a step", TURN, 0.03, 0.2, 0.5, 4, 8);
run("second turn, 1 s a step", TURN2, 1, 1, 0.5, 4, 4.5);
run("river, 0.2 s a step", RIVER, 0.2, 0.1, 0.5, 5, 9);
run("turn to 0.2%, 2 s a step", FINE, 2, 2, 0.2, 4, 8);
ok("usual steps", Math.abs(usualSteps(0.5) - 105.5) < 1 && Math.abs(usualSteps(0.5, 3, 1.5) - 48.5) < 1 && Math.abs(usualSteps(0.5, 5, 9) - 80) < 1 && usualSteps(1) < 70 && usualSteps(0.2) > 160, [usualSteps(1), usualSteps(0.2)]);
ok("no reading: the usual count, leaning long", Math.abs(expectedSteps([], 3, 0.5, 1000) - 116) < 1, expectedSteps([], 3, 0.5, 1000));
ok("never before the next measurement", expectedSteps([{ step: 60, gap: 0.51 }, { step: 70, gap: 0.505 }], 71, 0.5, 1000) >= 80);
ok("a reading at the target: done at that step", expectedSteps([{ step: 80, gap: 0.4 }], 80, 0.5, 1000) === 80);
ok("a rising reading does not run away", expectedSteps(FLOP.slice(0, 8).map((g, i) => ({ step: (i + 1) * 10, gap: g })), 80, 0.5, 1000) < 220, expectedSteps(FLOP.slice(0, 8).map((g, i) => ({ step: (i + 1) * 10, gap: g })), 80, 0.5, 1000));
ok("no target: the step limit", expectedSteps([], 10, 0, 200) === 200);
ok("words", leftWords(3) === "a few seconds left" && leftWords(42) === "about 40 s left" && leftWords(200) === "about 3 min left" && leftWords(null) === "");
if (fails) { console.log(`${fails} FAILED`); process.exit(1); }
console.log("solve pace: all checks passed");
