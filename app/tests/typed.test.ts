// Hands typed in Lockpick's own short notation (src/guided/handNotes.ts) read to the same spot as a site's hand
// history, a session of them splits and lists, and a line that cannot be read says which line and what to write.
// Run: node scripts/test_hand_formats.mjs tests/typed.test.ts
import { parseHandHistory, readSession, type ParsedHand } from "../src/guided/handHistory";
import { splitHands, toStarsLayout } from "../src/guided/handFormats";
import { looksTyped, writeTyped } from "../src/guided/handNotes";
import * as H from "./hands";

let failed = 0, passed = 0;
function ok(name: string, good: boolean, detail: unknown = "") { if (good) passed++; else { failed++; console.log(`FAIL ${name}${detail ? "\n     " + (typeof detail === "string" ? detail : JSON.stringify(detail)) : ""}`); } }
const fails = (name: string, text: string, want: RegExp) => { try { parseHandHistory(text); ok(name, false, "it was read without complaint"); } catch (e) { const m = String((e as Error).message); ok(name, want.test(m), m); } };
const seat = (p: ParsedHand, s: string) => p.seats.find((x) => x.seat === s)!;

const ref = parseHandHistory(H.STARS);
const TYPED = `1/2, 6 players, hero SB AhKd, BTN 200, SB 210.5, BB 250, CO 195
BTN 6, SB 20, BTN call
flop Ks 7d 2c: SB 15, BTN raise 45, SB call
turn 9h: SB check, BTN 60, SB call
river 3s: SB check, BTN all-in, SB fold`;
{
  ok("the typed hand is told from a site's hand history", looksTyped(TYPED) && !looksTyped(H.STARS) && !looksTyped(H.GG));
  const p = parseHandHistory(TYPED);
  ok("typed: recognised", p.site === "Typed", p.site);
  ok("typed: table", p.table.game === ref.table.game && p.table.size === 6 && p.table.sb === 1 && p.table.bb === 2, p.table);
  ok("typed: hero and cards", p.hero === ref.hero && p.heroHand === ref.heroHand, [p.hero, p.heroHand]);
  for (const s of ["BTN", "SB", "BB", "CO"]) ok(`typed: ${s} did what it did in the site's hand`, JSON.stringify(seat(p, s)) === JSON.stringify(seat(ref, s)), [seat(p, s), seat(ref, s)]);
  ok("typed: seats not written folded", p.seats.filter((x) => !["BTN", "SB"].includes(x.seat)).every((x) => x.act === "fold"), p.seats);
  ok("typed: board", p.board.join() === ref.board.join());
  ok("typed: everything after the flop is the same", JSON.stringify(p.later) === JSON.stringify(ref.later), [p.later, ref.later]);
  ok("typed: no warnings about amounts", !p.notes.some((n) => /add up to more/.test(n)), p.notes);
}
// looser spellings of the same hand
{
  const loose = `Hand 1: $1/$2 live, 6-max, Hero sb A♥K♦, bu 200, sb 210.50, bb 250, cutoff 195
pre: button opens to 6, hero 3bet 20, button calls
Flop: K♠7♦2♣ hero bets 15, bu raises to 45, hero calls
Turn 9♥: hero x, bu b 60, hero c
River: 3♠, hero check, bu shoves, hero folds
# he showed a set`;
  const p = parseHandHistory(loose);
  ok("loose spellings: the same hand", JSON.stringify(p.later) === JSON.stringify(ref.later) && p.heroHand === "AhKd" && seat(p, "BTN").raiseTo === 6 && seat(p, "SB").raiseTo === 20, [p.later, p.seats]);
}
// what is left out is filled in, and said
{
  const p = parseHandHistory(`hero BTN AhQh\nCO 3, BTN call, BB call\nflop Kh 7h 2c: CO 5, BTN call\nturn 4s: CO 2/3 pot, BTN call`);
  ok("no blinds, no stacks: big blinds, 100 each, and it says so", p.table.bb === 1 && seat(p, "BTN").stack === 100 && p.notes.some((n) => /100 big blinds each/.test(n)) && p.notes.some((n) => /6-player table/.test(n)), [p.table, p.notes]);
  const acts = p.later.filter((s) => s.kind === "action") as Extract<ParsedHand["later"][number], { kind: "action" }>[];
  ok("seats passed over check when there is no bet and fold when there is", acts[0].seat === "BB" && acts[0].verb === "check" && acts[3].seat === "BB" && acts[3].verb === "fold", acts);
  // pot on the turn: 0.5 + 3 * 3 + 5 + 5 = 19.5; two thirds is 13
  ok("a bet written as a share of the pot", acts.some((a) => a.seat === "CO" && a.verb === "bet" && a.to === 13), acts);
}
// what the Write a hand form writes with its ante and straddle boxes filled, read back
{
  const base = { sb: 1, bb: 2, size: 6, stack: 200, hero: "BTN", heroCards: "AhQh", pre: [{ seat: "BTN", what: "bet" as const, amount: 12 }, { seat: "BB", what: "call" as const }], flop: "Kh7h2c", flopActs: [{ seat: "BB", what: "check" as const }, { seat: "BTN", what: "bet" as const, amount: 10 }, { seat: "BB", what: "fold" as const }], turn: "", turnActs: [], river: "", riverActs: [] };
  const plain = parseHandHistory(writeTyped(base));
  const st = writeTyped({ ...base, straddle: 4 }); const ps = parseHandHistory(st);
  ok("form: a straddle is written and read as one, by the seat after the big blind", /, straddle 4,/.test(st) && (ps.table.straddles ?? []).length === 1 && ps.table.straddles![0].amt === 4 && ps.table.straddles![0].seat !== "BTN", [st, ps.table.straddles]);
  // with the button straddling the blinds act first: the big blind calls the straddle, the button raises, the big blind calls
  const sb = writeTyped({ ...base, straddle: 4, straddleSeat: "BTN", pre: [{ seat: "BB", what: "call" }, { seat: "BTN", what: "bet", amount: 12 }, { seat: "BB", what: "call" }] }); const pb = parseHandHistory(sb);
  ok("form: after a button straddle the blinds act before the button", seat(pb, "BB").act !== "fold" && seat(pb, "SB").act === "fold", pb.seats);
  ok("form: a button straddle is written and read as the button's", /, BTN straddle 4,/.test(sb) && (pb.table.straddles ?? []).some((x) => x.seat === "BTN" && x.amt === 4), [sb, pb.table.straddles]);
  const an = writeTyped({ ...base, ante: 0.5 }); const pa = parseHandHistory(an);
  ok("form: an ante from each player is written and read", /, ante 0\.5,/.test(an) && JSON.stringify(pa.table) !== JSON.stringify(plain.table), [an, pa.table]);
  const ba = writeTyped({ ...base, tourney: true, bbAnte: 2 }); const pbb = parseHandHistory(ba);
  ok("form: a big blind ante is written and read", /, bb ante 2,/.test(ba) && JSON.stringify(pbb.table) !== JSON.stringify(plain.table), [ba, pbb.table]);
  ok("form: heads-up never writes a straddle", !/straddle/.test(writeTyped({ ...base, size: 2, hero: "SB", pre: [], flopActs: [], straddle: 4 })));
  // two straddles typed by hand: the second by the next seat round
  const two = parseHandHistory("1/2, 6 players, 200 effective, straddle 4, straddle 8, hero BTN AhQh\nBTN 20, UTG call\nflop Kh7h2c: UTG check, BTN 15, UTG fold");
  ok("typed: two straddles are two posts by two seats", (two.table.straddles ?? []).length === 2 && new Set(two.table.straddles!.map((x) => x.seat)).size === 2 && two.table.straddles![1].amt === 8, two.table.straddles);
}
// nine players, a straddle, a tournament with an ante
{
  const p = parseHandHistory(`1/2/5, 400 effective, hero CO KsQs\nUTG+1 15, CO call, BB call\nflop Qd 8s 3c: BB check, UTG+1 25, CO call`);
  ok("UTG+1 makes it a nine-player table, the third number is a straddle", p.table.size === 9 && (p.table.straddles ?? []).length === 1 && p.table.straddles![0].amt === 5, p.table);
  const t = parseHandHistory(`session: 100/200, bb ante 200, 3 players, 5000 effective, tournament\nhero BTN AdJd\nBTN 400, BB call\nflop Jc 6s 2h: BB check, BTN 300, BB call`);
  ok("tournament, three players, big blind ante", t.table.game !== "cash" && t.table.size === 3 && t.hero === "BTN", t.table);
  const five = parseHandHistory(`1/2, 5 players, 200 effective, hero BB 9h9d\nCO 6, BB call\nflop 9c 5s 2h: BB check, CO 8, BB call`);
  ok("a five-player table is read as six with the first seat folded, and it says so", five.table.size === 6 && seat(five, "LJ").act === "fold" && five.notes.some((n) => /5-player table is read as a 6-player/.test(n)), five.notes);
}
// a session of typed hands
{
  const text = `session: 1/2, 9 players, 300 effective\n\nhero BTN AhQh\nCO 10, BTN call, BB call\nflop Kh 7h 2c: BB check, CO 15, BTN call\nturn 4s: CO 40, BTN call\nriver 9h: CO check, BTN 90, CO call\n\nhero BB 7c7d\nHJ 8, BB call\nflop 7s 5d 2c: BB check, HJ 10, BB raise 30, HJ call\n\nhero SB AcKc\nUTG 6, SB fold\n\nhero CO JsTs, CO 500\nCO 7, BTN call\nflop: Qs 9d 2h, CO 10, BTN 5`;
  const parts = splitHands(text);
  ok("session: four hands, each carrying the session line", parts.length === 4 && parts.every((x) => /^session:/.test(x)), parts.length);
  const s = readSession(text);
  const big = s.hands.find((h) => h.heroHand === "AhQh");
  ok("session: two can be studied; the three-player pot is for study, the two-player one for review", s.total === 4 && s.hands.length === 2 && big?.heroPut === 72.5 && big.players === 3 && s.hands[0].heroHand === "7c7d" && s.hands[0].kind === "review", s);
  ok("session: the hand that ended before the flop is left out as such", s.left.some((l) => /ended before the flop/.test(l.why)), s.left);
  ok("session: the hand with a mistake is listed with its line", !!s.problems?.length && s.problems[0].no === 4 && /Line \d+.*already in front/.test(s.problems[0].message), s.problems);
  ok("one stack on the hand's own line overrides the session's", parseHandHistory(`session: 1/2, 300 effective\nhero CO JsTs, CO 500\nCO 7, BTN call\nflop Qs 9d 2h: CO 10, BTN call`).seats.find((x) => x.seat === "CO")!.stack === 500);
}
// mistakes are named with their line
fails("a seat that folded acts later", `1/2, hero BTN AhQh\nCO 10, BTN call\nflop Kh 7h 2c: BB check, CO 15`, /Line 3.*BB acts here but folded earlier.*add what BB did/);
fails("a seat the table does not have", `1/2, 6 players, hero BTN AhQh\nUTG+1 10, BTN call\nflop Kh 7h 2c: UTG+1 15`, /no seat "UTG\+1" at a 6-player table/);
fails("a check facing a bet", `1/2, hero BTN AhQh\nCO 10, BTN call\nflop Kh 7h 2c: CO 15, BTN check`, /BTN cannot check, there is a bet of 15/);
fails("an action after the betting is over", `1/2, hero BTN AhQh\nCO 10, BTN call\nflop Kh 7h 2c: CO 15, BTN call, CO check`, /CO acts here, but the betting on this street was over.*turn line/);
fails("two cards on the flop", `1/2, hero BTN AhQh\nCO 10, BTN call\nflop Kh 7h: CO 15`, /flop needs three cards.*2 were read/);
fails("a card used twice", `1/2, hero BTN AhQh\nCO 10, BTN call\nflop Kh 7h Ah: CO 15`, /the Ah is in the hand twice/);
fails("an amount that is not one", `1/2, hero BTN AhQh\nCO big, BTN call`, /amount "big".*was not understood/);
fails("a turn with no flop", `1/2, hero BTN AhQh\nCO 10, BTN call\nturn 4s: CO 15`, /turn comes after the flop, and there is no flop line yet/);
fails("something else on the first line", `1/2, deep and loose, hero BTN AhQh\nCO 10, BTN call`, /first line has a part that was not understood: "deep and loose"/);
// the form writes what the reader reads
{
  const text = writeTyped({ sb: 1, bb: 2, size: 6, stack: 300, hero: "BTN", heroCards: "Ah Qh", pre: [{ seat: "CO", what: "bet", amount: 10 }, { seat: "BTN", what: "call" }, { seat: "BB", what: "call" }],
    flop: "Kh7h2c", flopActs: [{ seat: "BB", what: "check" }, { seat: "CO", what: "bet", amount: 15 }, { seat: "BTN", what: "call" }, { seat: "BB", what: "fold" }], turn: "4s", turnActs: [{ seat: "CO", what: "check" }, { seat: "BTN", what: "allin" }], river: "", riverActs: [] });
  ok("the form's text", text === "1/2, 6 players, 300 effective, hero BTN AhQh\nCO 10, BTN call, BB call\nflop Kh 7h 2c: BB check, CO 15, BTN call, BB fold\nturn 4s: CO check, BTN all-in", text);
  const p = parseHandHistory(text);
  ok("the form's text reads back", p.hero === "BTN" && p.heroHand === "AhQh" && p.later.length === 8, p.later);
}
ok("a site's hand is still read as before", toStarsLayout(H.STARS).site === "PokerStars");
if (failed) { console.log(`${failed} failed, ${passed} passed`); process.exit(1); } else console.log(`all passed (${passed})`);
