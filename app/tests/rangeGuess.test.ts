import { guessCells, levelOf, moved, scoreGuess, sharesOf, HAS_FROM, SOME_FROM } from "../src/guided/rangeGuess";
const ok = (c: boolean, m: string) => { if (!c) { console.log("FAIL", m); process.exitCode = 1; } };
const near = (a: number, b: number) => Math.abs(a - b) < 1e-9;
ok(levelOf(0) === 0 && levelOf(0.09) === 0 && levelOf(SOME_FROM) === 1 && levelOf(0.5) === 1 && levelOf(HAS_FROM) === 2 && levelOf(1) === 2, "three steps");
// two players: combinations left out of those possible
let g = [{ full: 6, reach: 6, weight: 5 }, { full: 12, reach: 3, weight: 2 }, { full: 4, reach: 0, weight: 0 }, { full: 0, reach: 0, weight: 0 }];
let r = sharesOf(g);
ok(!r.relative && near(r.shares[0], 1) && near(r.shares[1], 0.25) && r.shares[2] === 0 && r.shares[3] === 0, "shares with two players: " + r.shares);
// three players: only weights, so each hand against the most-held one
g = [{ full: 6, weight: 3 } as never, { full: 12, weight: 12 } as never, { full: 4, weight: 0 } as never];
r = sharesOf(g);
ok(r.relative && near(r.shares[0], 0.5) && near(r.shares[1], 1) && r.shares[2] === 0, "shares with weights only: " + r.shares);
ok(sharesOf([{ full: 6, weight: 0 } as never]).shares[0] === 0, "an empty range");
// the squares asked: started with, and possible on the board
const cells = guessCells([1, 1, 0.5, 0.02, 1, 1], [1, 0.3, 0.5, 0.02, 0, 0.05], [6, 12, 4, 6, 0, 4]);
ok(cells.map((c) => c.asked).join() === "true,true,true,false,false,true", "asked: " + cells.map((c) => c.asked));
// starting weight: 6 + 12 + 2 + 4 = 24 combinations; gone: 0 + 8.4 + 0 + 3.8
ok(near(moved(cells), 12.2 / 24), "how much the range moved: " + moved(cells));
// the right picture: has, sometimes, sometimes, -, -, does not
let s = scoreGuess(cells, [2, 1, 1, -1, -1, 0]);
ok(s.squares === 4 && s.right === 4 && near(s.pct, 1) && !s.misses.length && s.marks.join() === "right,right,right,,,right", "all right: " + JSON.stringify(s));
// everything painted "has it": the second is one step out (half), the third one step out, the last two steps out
s = scoreGuess(cells, [2, 2, 2, 2, 2, 2]);
ok(s.right === 1 && s.near === 2 && s.wrong === 1 && near(s.pct, (6 + 6 + 1) / 24) && s.marks.join() === "right,near,near,,,wrong", "all painted as held: " + JSON.stringify([s.right, s.near, s.wrong, s.pct]));
ok(s.misses.length === 3 && s.misses[0].cell === 1 && s.misses[0].painted === 2 && s.misses[0].is === 1, "the heaviest miss first: " + JSON.stringify(s.misses.map((m) => [m.cell, m.weight])));
// blank counts as "does not"
s = scoreGuess(cells, [-1, -1, -1, -1, -1, -1]);
ok(s.right === 1 && s.wrong === 1 && s.near === 2 && s.marks[5] === "right" && s.marks[0] === "wrong", "blank is does not: " + s.marks);
ok(scoreGuess([], []).pct === 0 && moved([]) === 0, "nothing to paint");
if (!process.exitCode) console.log("range guess: all checks passed");
