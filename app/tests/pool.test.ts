import { poolHabits, poolReadings, likelyRange, POOL_FEW } from "../src/guided/pool";
import { STARS, GG, WINAMAX, P888, PARTY, ACR, IGNITION, POKERNOW } from "./hands";
const ok = (c: boolean, m: string) => { if (!c) { console.log("FAIL", m); process.exitCode = 1; } };
const near = (a: number, b: number) => Math.abs(a - b) < 1e-6;

// The sample hand: Hero bets 15 into 42 on the flop and Ann raises; Ann bets 60 into 132 on the turn after Hero
// checks and Hero calls; Ann bets 75 into 252 on the river after Hero checks and Hero folds.
const all = poolHabits(STARS, "all");
ok(all.hands === 1 && all.unread === 0 && all.hero === "Hero", "one hand, dealt to Hero");
const [flop, turn, river] = all.rows;
ok(flop.first.n === 1 && flop.first.bets === 1 && flop.faced.n === 1 && flop.faced.raises === 1, "flop: Hero leads, Ann raises " + JSON.stringify(flop));
ok(near(flop.faced.need, 15 / 57) && near(flop.faced.size, 15 / 42), "flop price from a 42 pot: " + flop.faced.need);
ok(turn.first.n === 1 && turn.first.bets === 0 && turn.checkedTo.n === 1 && turn.checkedTo.bets === 1 && turn.faced.calls === 1, "turn " + JSON.stringify(turn));
ok(near(turn.faced.need, 60 / 192), "turn price from a 132 pot: " + turn.faced.need);
ok(river.faced.folds === 1 && near(river.faced.need, 75 / 327), "river price from a 252 pot: " + river.faced.need);

// everyone but the player dealt in: Ann's raise on the flop and her two bets when checked to, none of Hero's play
const others = poolHabits(STARS);
ok(others.rows[0].faced.n === 1 && others.rows[0].first.n === 0, "others: Ann's flop raise only");
ok(others.rows[1].checkedTo.bets === 1 && others.rows[1].faced.n === 0 && others.rows[2].faced.n === 0 && others.rows[2].checkedTo.bets === 1, "others: Ann bets when checked to; Hero's call and fold are not hers");
const hero = poolHabits(STARS, "Hero");
ok(hero.rows[1].faced.calls === 1 && hero.rows[2].faced.folds === 1 && hero.rows[0].faced.n === 0, "one player by name");
ok(others.players[0].decisions >= 3 && others.players.some((p) => p.name === "Cy" && p.decisions === 0), "players listed with their decisions");

// the same hand in the other layouts gives the same counts and the same prices
for (const [name, text] of [["GG", GG], ["Winamax", WINAMAX], ["888", P888], ["Party", PARTY], ["ACR", ACR], ["Ignition", IGNITION], ["PokerNow", POKERNOW]] as const) {
  const p = poolHabits(text, "all");
  ok(p.hands === 1, `${name}: read`);
  const t = p.rows[1], r = p.rows[2];
  ok(t.checkedTo.bets === 1 && t.faced.calls === 1 && r.faced.folds === 1, `${name}: turn call and river fold ` + JSON.stringify([t, r]));
  ok(Math.abs(r.faced.need / (r.faced.n || 1) - 75 / 327) < 0.02, `${name}: river price ${r.faced.need}`);
}

// three players left on a street are not counted
const three = STARS.replace("Cy: folds\nAnn: calls $14", "Cy: calls $18\nAnn: calls $14");
ok(poolHabits(three, "all").rows.every((r) => r.faced.n === 0 && r.first.n === 0), "three-way streets left out");

// readings: a made-up session where the river bet is half the pot (needs a third)
const hand = (i: number, fold: boolean) => `PokerStars Hand #${i}: Hold'em No Limit ($1/$2 USD) - 2026/01/01 12:00:00 ET
Table 'T' 2-max Seat #1 is the button
Seat 1: Hero ($200 in chips)
Seat 2: Bo ($200 in chips)
Hero: posts small blind $1
Bo: posts big blind $2
*** HOLE CARDS ***
Dealt to Hero [Ah Kd]
Hero: raises $2 to $4
Bo: calls $2
*** FLOP *** [Ks 7d 2c]
Bo: checks
Hero: checks
*** TURN *** [Ks 7d 2c] [9h]
Bo: checks
Hero: checks
*** RIVER *** [Ks 7d 2c 9h] [3s]
Bo: checks
Hero: bets $4
Bo: ${fold ? "folds" : "calls $4"}
*** SUMMARY ***
Board [Ks 7d 2c 9h 3s]`;
const session = (n: number, folds: number) => Array.from({ length: n }, (_, i) => hand(i + 1, i < folds)).join("\n\n\n");
let rd = poolReadings(poolHabits(session(40, 26)))[2];
ok(rd.verdict === "folds_more" && rd.habit === "folds_too_much" && near(rd.need, 1 / 3) && near(rd.folds, 0.65) && rd.low > 1 / 3, "folds more: " + JSON.stringify(rd));
rd = poolReadings(poolHabits(session(40, 4)))[2];
ok(rd.verdict === "folds_less" && rd.habit === "calls_river" && rd.high < 1 / 3, "folds less: " + JSON.stringify(rd));
rd = poolReadings(poolHabits(session(40, 15)))[2];
ok(rd.verdict === "close" && rd.habit === null, "close: " + rd.verdict);
rd = poolReadings(poolHabits(session(POOL_FEW - 1, POOL_FEW - 1)))[2];
ok(rd.verdict === "few" && rd.habit === null, "too few gives no reading");
ok(poolReadings(poolHabits(session(40, 26)))[0].verdict === "none", "no flop bets");
const fl = poolHabits(session(40, 26)).rows[0];
ok(fl.first.n === 40 && fl.first.bets === 0 && fl.checkedTo.n === 0, "Bo checks first 40 times; Hero's checks are not the pool's");
const [lo, hi] = likelyRange(26, 40);
ok(lo > 0.49 && lo < 0.5 && hi > 0.77 && hi < 0.79, "likely range " + lo + " " + hi);
ok(likelyRange(0, 0)[1] === 1, "nothing seen");
console.log(process.exitCode ? "pool habits: FAILED" : "pool habits: all checks passed");

// a clear reading becomes a habit to solve against, with a strength taken from the count
import { habitFromReading, MEASURED_MAX, MEASURED_MIN } from "../src/guided/pool";
let mh = habitFromReading(poolReadings(poolHabits(session(40, 26)))[2], "Your opponents")!;
// folds 65% where a third is needed: (0.65 - 1/3) / (1 - 1/3) = 0.475 of the calls become folds
ok(mh.effect === "fold_more" && mh.street === "river" && Math.abs(mh.strength - 0.475) < 0.006 && mh.label === "Folds too easily, river", "folds more as a habit: " + JSON.stringify(mh));
ok(/26 of 40/.test(mh.source) && /65%/.test(mh.source) && /33%/.test(mh.source) && /4[78]%/.test(mh.source) && mh.source.startsWith("Your opponents folded"), "where it came from: " + mh.source);
mh = habitFromReading(poolReadings(poolHabits(session(40, 4)))[2], "Bo")!;
// folds 10% where a third is needed: 1 - 0.1 / (1/3) = 0.7 of the folds become calls
ok(mh.effect === "fold_less" && near(mh.strength, 0.7) && mh.label === "Calls too much, river" && mh.source.startsWith("Bo folded"), "folds less as a habit: " + JSON.stringify(mh));
ok(habitFromReading(poolReadings(poolHabits(session(40, 15)))[2], "x") === null && habitFromReading(poolReadings(poolHabits(session(10, 10)))[2], "x") === null, "no habit from an unclear or small count");
mh = habitFromReading(poolReadings(poolHabits(session(60, 60)))[2], "x")!;
ok(mh.strength === MEASURED_MAX && MEASURED_MIN === 0.05, "the strength is capped: " + mh.strength);


// betting when checked to, and raising: a reading only when the count is clearly outside the rule of thumb
import { otherReadings } from "../src/guided/pool";
const hand2 = (i: number, turn: "bet" | "check", river: "raise" | "call") => `PokerStars Hand #7${i}: Hold'em No Limit ($1/$2 USD) - 2026/01/01 12:00:00 ET
Table 'T' 2-max Seat #1 is the button
Seat 1: Bo ($200 in chips)
Seat 2: Hero ($200 in chips)
Bo: posts small blind $1
Hero: posts big blind $2
*** HOLE CARDS ***
Dealt to Hero [Ah Kd]
Bo: raises $2 to $4
Hero: calls $2
*** FLOP *** [Ks 7d 2c]
Hero: checks
Bo: checks
*** TURN *** [Ks 7d 2c] [9h]
Hero: checks
Bo: ${turn === "bet" ? "bets $4\nHero: calls $4" : "checks"}
*** RIVER *** [Ks 7d 2c 9h] [3s]
Hero: bets $8
Bo: ${river === "raise" ? "raises $16 to $24\nHero: folds" : "calls $8"}
*** SUMMARY ***
Board [Ks 7d 2c 9h 3s]`;
// Bo never bets the flop when checked to (0 of 80), bets the turn 72 of 80, and never raises the river bet (0 of 80:
// with 40 the range the sample allows still reaches 9%, so nothing would be said)
let o = otherReadings(poolHabits(Array.from({ length: 80 }, (_, i) => hand2(i, i < 72 ? "bet" : "check", "call")).join("\n\n\n")), "Bo");
const get = (k: string) => o.find((x) => `${x.street}:${x.kind}:${x.verdict}` === k);
ok(!!get("flop:bets_checked_to:less") && get("flop:bets_checked_to:less")!.habit!.effect === "bet_less" && get("flop:bets_checked_to:less")!.habit!.strength === 0.9, "never bets the flop when checked to: " + JSON.stringify(o.map((x) => [x.street, x.kind, x.verdict])));
const tb = get("turn:bets_checked_to:more")!;
// 90% where about half is usual: (0.9 - 0.5) / 0.5 = 0.8 of the checks become bets
ok(!!tb && tb.habit!.effect === "bet_more" && near(tb.habit!.strength, 0.8) && tb.habit!.label === "Bets too often when checked to, turn" && /72 of 80/.test(tb.habit!.source) && /rule of thumb/.test(tb.text) && tb.habit!.source.startsWith("Bo bet"), "bets the turn too often: " + JSON.stringify(tb));
const rr = get("river:raises:less")!;
ok(!!rr && rr.habit!.effect === "raise_less" && rr.habit!.strength === 0.9 && rr.habit!.label === "Rarely raises, river", "never raises the river: " + JSON.stringify(rr));
// a count inside the rule of thumb, or a small one, gives nothing
o = otherReadings(poolHabits(Array.from({ length: 40 }, (_, i) => hand2(i, i < 20 ? "bet" : "check", i < 4 ? "raise" : "call")).join("\n\n\n")), "Bo");
ok(!o.some((x) => x.street === "turn") && !o.some((x) => x.kind === "raises"), "half the time, and one raise in ten: nothing to say " + JSON.stringify(o.map((x) => [x.street, x.kind])));
ok(otherReadings(poolHabits(Array.from({ length: 12 }, (_, i) => hand2(i, "bet", "call")).join("\n\n\n")), "Bo").length === 0, "too few");
