// The price of a call and the rule of thumb for defending (src/guided/practice.ts).
// Run: node scripts/test_hand_formats.mjs tests/facing.test.ts
import { facingBet, facingWords } from "../src/guided/practice";
import { byDay, sum, type Entry } from "../src/guided/progress";
let failed = 0, passed = 0;
function ok(name: string, good: boolean, detail: unknown = "") { if (good) passed++; else { failed++; console.log(`FAIL ${name}\n     ${JSON.stringify(detail)}`); } }
const near = (a: number, b: number) => Math.abs(a - b) < 1e-9;
const cost = (x: number) => `${x} bb`;
{
  // a pot-size bet: 10 into 10, so the pot is 20 with the bet in it
  const f = facingBet(20, 10, 10)!;
  ok("a pot-size bet needs a third", near(f.need, 1 / 3), f);
  ok("a pot-size bet: defend half", near(f.mdf!, 0.5), f);
  // a third of the pot: 10 into 30
  const s = facingBet(40, 10, 10)!;
  ok("a third-pot bet needs a fifth, and three quarters defend", near(s.need, 0.2) && near(s.mdf!, 0.75), s);
  // a raise to 30 over a bet of 10 into 20: the pot is 60, 20 to call, the raiser staked 30
  const r = facingBet(60, 20, 30)!;
  ok("a raise: the call needs a quarter, and half defend (30 staked to win the 30 there before)", near(r.need, 0.25) && near(r.mdf!, 0.5), r);
  ok("nothing to call: nothing to say", facingBet(20, 0, 0) === null);
  ok("the stake not known: the price alone", facingBet(60, 20)!.mdf === null && facingWords(facingBet(60, 20)!, { river: false, cost }).length === 1);
  const w = facingWords(f, { continues: 0.38, river: false, cost });
  ok("the words: price, then the rule beside the solve", /^Price: 10 bb to call into a pot of 20 bb\. A call has to win 33% of the time/.test(w[0]) && /continue with 50% of the range.*This solve continues with 38%\. It folds more than the rule, as solves often do before the river/.test(w[1]), w);
  ok("the words on the river", /bettor's range here is strong enough/.test(facingWords(f, { continues: 0.38, river: true, cost })[1]));
  ok("close to the rule", /close to the rule/.test(facingWords(f, { continues: 0.52, river: true, cost })[1]));
  ok("three players: the defence is shared, and no verdict on one player", /between them, the players facing this bet continue with 50%.*continues with 30% for this player alone\.$/.test(facingWords(f, { continues: 0.3, river: true, callers: 2, cost })[1]), facingWords(f, { continues: 0.3, river: true, callers: 2, cost }));
}
{
  const now = new Date(2026, 11, 17, 12).getTime(); const day = 86400e3;
  const es: Entry[] = [{ t: now, street: "flop", grade: "best", bb: 0, kind: "hand" }, { t: now, street: "turn", grade: "mistake", bb: 2, kind: "hand" }, { t: now - day, street: "flop", grade: "blunder", bb: 6, kind: "hand" }, { t: now - 3 * day, street: "river", grade: "good", bb: 0, kind: "hand" }];
  const s = sum(es); ok("progress: half right, 8 bb over 4 decisions is 200 for every hundred", s.n === 4 && s.right === 2 && near(s.per100, 200), s);
  const d = byDay(es, 4, now); ok("progress: by day, oldest first, an empty day is there", d.length === 4 && d[0].sum.n === 1 && d[1].sum.n === 0 && d[2].sum.n === 1 && d[3].sum.n === 2 && near(d[3].sum.per100, 100), d.map((x) => x.sum));
}
if (failed) { console.log(`${failed} failed, ${passed} passed`); process.exit(1); } else console.log(`all passed (${passed})`);
