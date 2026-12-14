// Straddles and cash antes in the setup, and a straddled hand read from a pasted history.
import { actingOrder, buildPreflop, seatsFor, type Act, type SeatInput, type TableSetup, type TypeId } from "../src/guided/preflop";
import { parseHandHistory } from "../src/guided/handHistory";

let failed = 0;
const ok = (name: string, cond: boolean, got?: unknown) => { if (cond) console.log("ok  ", name); else { failed++; console.log("FAIL", name, got ?? ""); } };
const mk = (t: TableSetup, acts: Record<string, [Act, number?]>): SeatInput[] =>
  seatsFor(t.size).map((s) => ({ seat: s, act: acts[s]?.[0] ?? "fold", raiseTo: acts[s]?.[1] ?? 0, reply: "call" as const, stack: t.startStack, type: "solid" as TypeId }));

// 1/3, under-the-gun straddle to 6: the cutoff raises to 20, the straddle calls
{
  const t: TableSetup = { game: "cash", size: 9, sb: 1, bb: 3, ante: "none", startStack: 300, straddles: [{ seat: "UTG", amt: 6 }] };
  ok("order starts after the straddle", actingOrder(t).join() === "UTG+1,MP,LJ,HJ,CO,BTN,SB,BB,UTG", actingOrder(t).join());
  const p = buildPreflop(t, mk(t, { CO: ["raise", 20], UTG: ["call"] }), "CO");
  ok("pot 20 + 20 + 1 + 3", p.pot === 44, p.pot);
  ok("two players, straddle first after the flop", p.players.map((x) => x.seat).join() === "UTG,CO", p.players.map((x) => x.seat));
  ok("stacks behind 280", p.players.every((x) => x.behind === 280), p.players.map((x) => x.behind));
  ok("base is the straddle", p.base === 6 && p.lastBlind === "UTG");
  ok("first raise is at least 12", p.options.CO.minRaise === 12, p.options.CO.minRaise);
  ok("no errors", !p.errors.length, p.errors);
}
// limped: the button calls 6, the big blind completes, the straddle checks
{
  const t: TableSetup = { game: "cash", size: 6, sb: 1, bb: 3, ante: "none", startStack: 300, straddles: [{ seat: "LJ", amt: 6 }] };
  const p = buildPreflop(t, mk(t, { BTN: ["limp"], BB: ["limp"], LJ: ["limp"] }), "BTN");
  ok("limped pot 6 + 6 + 6 + 1", p.pot === 19, p.pot);
  ok("roles", p.players.map((x) => x.role).join("|") === "completes|checks|calls the straddle", p.players.map((x) => x.role));
}
// button straddle: the small blind acts first, the button last
{
  const t: TableSetup = { game: "cash", size: 6, sb: 2, bb: 5, ante: "none", startStack: 500, straddles: [{ seat: "BTN", amt: 10 }] };
  ok("button straddle order", actingOrder(t).join() === "SB,BB,LJ,HJ,CO,BTN", actingOrder(t).join());
  const p = buildPreflop(t, mk(t, { HJ: ["raise", 35], BTN: ["raise", 120] }), "HJ");
  ok("3-bet pot 120 + 120 + 2 + 5", p.pot === 247 && p.raises === 2, [p.pot, p.raises]);
}
// button straddle with the under-the-gun-first rule: the blinds act just before the button
{
  const t: TableSetup = { game: "cash", size: 6, sb: 2, bb: 5, ante: "none", startStack: 500, straddles: [{ seat: "BTN", amt: 10 }], btnStraddleFirst: "utg" };
  ok("button straddle, under the gun first", actingOrder(t).join() === "LJ,HJ,CO,SB,BB,BTN", actingOrder(t).join());
  const p = buildPreflop(t, mk(t, { CO: ["raise", 30], BB: ["call"], BTN: ["call"] }), "CO");
  ok("three-way pot 30 x 3 + 2", p.pot === 92 && p.players.map((x) => x.seat).join() === "BB,CO,BTN", [p.pot, p.players.map((x) => x.seat)]);
  ok("the big blind's call is a call of the raise", p.players[0].role === "calls", p.players[0].role);
}
// double straddle: 6 then 12
{
  const t: TableSetup = { game: "cash", size: 9, sb: 1, bb: 3, ante: "none", startStack: 300, straddles: [{ seat: "UTG", amt: 6 }, { seat: "UTG+1", amt: 12 }] };
  ok("double order", actingOrder(t)[0] === "MP" && actingOrder(t).slice(-2).join() === "UTG,UTG+1", actingOrder(t));
  const p = buildPreflop(t, mk(t, { BTN: ["raise", 40], "UTG+1": ["call"] }), "BTN");
  ok("double pot 40 + 40 + 6 + 1 + 3", p.pot === 90, p.pot);
}
// a straddle from any seat: the cutoff straddles, the button acts first and the cutoff last
{
  const t: TableSetup = { game: "cash", size: 6, sb: 1, bb: 2, ante: "none", startStack: 200, straddles: [{ seat: "CO", amt: 4 }] };
  ok("cutoff straddle order", actingOrder(t).join() === "BTN,SB,BB,LJ,HJ,CO", actingOrder(t).join());
  const p = buildPreflop(t, mk(t, { BTN: ["raise", 12], CO: ["call"] }), "BTN");
  ok("cutoff straddle pot 12 + 12 + 1 + 2", p.pot === 27 && p.lastBlind === "CO", p.pot);
}
// a third blind: 1/2/5 with the 5 under the gun plays as a straddle that every hand has
{
  const t: TableSetup = { game: "cash", size: 9, sb: 1, bb: 2, ante: "none", startStack: 500, thirdBlind: { seat: "UTG", amt: 5 } };
  ok("third blind acts last", actingOrder(t)[0] === "UTG+1" && actingOrder(t)[8] === "UTG", actingOrder(t));
  const p = buildPreflop(t, mk(t, { CO: ["raise", 15], UTG: ["call"] }), "CO");
  ok("third blind pot 15 + 15 + 1 + 2", p.pot === 33 && p.base === 5, [p.pot, p.base]);
  ok("the story calls it a third blind", /posts a third blind of \$5/.test(p.story) && !/straddles/.test(p.story), p.story);
  // a straddle on top of it, from the next seat
  const u: TableSetup = { ...t, straddles: [{ seat: "UTG+1", amt: 10 }] };
  ok("straddle over a third blind", actingOrder(u)[0] === "MP" && actingOrder(u).slice(-2).join() === "UTG,UTG+1", actingOrder(u));
  const q = buildPreflop(u, mk(u, { BTN: ["raise", 30], "UTG+1": ["call"] }), "BTN");
  ok("pot 30 + 30 + 5 + 1 + 2", q.pot === 68 && q.base === 10 && /straddles to \$10/.test(q.story) && !/again/.test(q.story), [q.pot, q.story]);
  // a straddle no bigger than the third blind does not count
  const v: TableSetup = { ...t, straddles: [{ seat: "UTG+1", amt: 5 }] };
  ok("a straddle has to beat the third blind", buildPreflop(v, mk(v, {}), "BB").lastBlind === "UTG");
}
// a button blind the size of the big blind: no change of order, the button just has it in
{
  const t: TableSetup = { game: "cash", size: 6, sb: 5, bb: 5, ante: "none", startStack: 500, thirdBlind: { seat: "BTN", amt: 5 } };
  ok("small third blind keeps the usual order", actingOrder(t).join() === "LJ,HJ,CO,BTN,SB,BB", actingOrder(t).join());
  const p = buildPreflop(t, mk(t, { HJ: ["raise", 20], BB: ["call"] }), "HJ");
  ok("the folded button blind stays in the pot: 20 + 20 + 5 + 5", p.pot === 50, p.pot);
  const q = buildPreflop(t, mk(t, { BTN: ["limp"], SB: ["limp"], BB: ["limp"] }), "BTN");
  ok("the button completes for nothing more", q.pot === 15 && q.players.find((x) => x.seat === "BTN")!.behind === 495 && q.players.find((x) => x.seat === "BTN")!.role === "completes", [q.pot, q.players.map((x) => x.role)]);
}
// a straddle is ignored heads-up and in tournaments; a small one is ignored
{
  const t: TableSetup = { game: "cash", size: 2, sb: 1, bb: 2, ante: "none", startStack: 200, straddles: [{ seat: "BTN", amt: 4 }] };
  ok("heads-up: no straddle", buildPreflop(t, mk(t, { BTN: ["raise", 6], BB: ["call"] }), "BB").pot === 12);
  const u: TableSetup = { game: "cash", size: 6, sb: 1, bb: 2, ante: "none", startStack: 200, straddles: [{ seat: "LJ", amt: 2 }] };
  ok("a straddle no bigger than the big blind is ignored", buildPreflop(u, mk(u, {}), "BB").base === 2);
}
// cash antes: paid by the button, and by each player
{
  const t: TableSetup = { game: "cash", size: 6, sb: 2, bb: 5, ante: "btn", anteAmt: 5, startStack: 500 };
  const p = buildPreflop(t, mk(t, { BTN: ["raise", 15], BB: ["call"] }), "BB");
  ok("button ante: pot 15 + 15 + 2 + 5", p.pot === 37 && p.dead === 5, [p.pot, p.dead]);
  ok("button ante comes off the button's stack", p.players.find((x) => x.seat === "BTN")!.behind === 480 && p.players.find((x) => x.seat === "BB")!.behind === 485);
  const e: TableSetup = { ...t, ante: "each", anteAmt: 1 };
  const q = buildPreflop(e, mk(e, { BTN: ["raise", 15], BB: ["call"] }), "BB");
  ok("each pays 1: pot 15 + 15 + 2 + 6", q.pot === 38 && q.players.every((x) => x.behind === 484), [q.pot, q.players.map((x) => x.behind)]);
}
// without the new fields nothing changes
{
  const t: TableSetup = { game: "tourney", size: 9, sb: 0.5, bb: 1, ante: "bb", startStack: 25 };
  const p = buildPreflop(t, mk(t, { LJ: ["raise", 2.2], BTN: ["call"] }), "BTN");
  ok("tournament as before: 2.2 + 2.2 + 0.5 + 1 + 1", p.pot === 6.9 && p.base === 1 && p.lastBlind === "BB", p.pot);
}
// a pasted hand with a straddle (PokerNow-style lines are covered in hand_formats; this is the Stars layout the reader ends with)
{
  const hand = `PokerStars Hand #1: Hold'em No Limit ($1/$3)
Table 'T' Seat #4 is the button
Seat 1: A ($300 in chips)
Seat 2: B ($300 in chips)
Seat 3: C ($300 in chips)
Seat 4: D ($300 in chips)
Seat 5: E ($300 in chips)
Seat 6: F ($300 in chips)
E: posts small blind $1
F: posts big blind $3
A: posts straddle $6
*** HOLE CARDS ***
Dealt to C [Ah Kd]
B: folds
C: raises $14 to $20
D: folds
E: folds
F: folds
A: calls $14
*** FLOP *** [Ks 7d 2c]
A: checks
C: bets $25
A: folds
`;
  const h = parseHandHistory(hand);
  ok("straddle read as a straddle", h.table.straddles?.length === 1 && h.table.straddles[0].seat === "LJ" && h.table.straddles[0].amt === 6, h.table.straddles);
  ok("no straddle note", !h.notes.some((n) => /straddle/i.test(n)), h.notes);
  const p = buildPreflop(h.table, h.seats, h.hero);
  ok("pasted: single-raised pot of 44", p.pot === 44 && p.raises === 1, [p.pot, p.raises]);
  ok("pasted: hero is the raiser, straddle called", p.players.map((x) => x.seat).join() === "LJ,CO" && p.players[1].raisedLast, p.players.map((x) => x.seat));
}
// a pasted hand with a straddle from the cutoff
{
  const hand = `PokerStars Hand #2: Hold'em No Limit ($1/$2)
Table 'T' Seat #4 is the button
Seat 1: A ($200 in chips)
Seat 2: B ($200 in chips)
Seat 3: C ($200 in chips)
Seat 4: D ($200 in chips)
Seat 5: E ($200 in chips)
Seat 6: F ($200 in chips)
E: posts small blind $1
F: posts big blind $2
C: posts straddle $4
*** HOLE CARDS ***
Dealt to D [Ah Kd]
D: raises $8 to $12
E: folds
F: folds
A: folds
B: folds
C: calls $8
*** FLOP *** [Ks 7d 2c]
C: checks
D: bets $15
C: folds
`;
  const h = parseHandHistory(hand);
  ok("cutoff straddle read as a straddle", h.table.straddles?.length === 1 && h.table.straddles[0].seat === "CO" && !h.notes.some((n) => /straddle/i.test(n)), [h.table.straddles, h.notes]);
  const p = buildPreflop(h.table, h.seats, h.hero);
  ok("pasted cutoff straddle: pot 27, one raise", p.pot === 27 && p.raises === 1 && p.players.map((x) => x.seat).join() === "CO,BTN", [p.pot, p.raises, p.players.map((x) => x.seat)]);
}
if (failed) { console.log(`${failed} failed`); process.exit(1); } else console.log("all passed");
