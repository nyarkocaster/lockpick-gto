// "Why they differ": the rules, on made-up spots where the right reasons are known.
import { bands, explain, type WhyPlay, type WhySide } from "../src/guided/why";

let failed = 0;
const ok = (name: string, cond: boolean, got?: unknown) => { if (cond) console.log("ok  ", name); else { failed++; console.log("FAIL", name, got ?? ""); } };
const board = ["Kh", "9s", "6d", "4c"];
// a small range: sets, top pairs, a middle pair, a draw and air. freqs follow the plays of the side it is put in.
const hands = (mix: Record<string, number[]>) => Object.entries(mix).map(([hand, freqs]) => ({ hand, weight: 1, freqs }));
const play = (label: string, freq: number, size = 0, reply?: WhyPlay["reply"]): WhyPlay => ({ label, kind: /^Fold/.test(label) ? "fold" : /^(Check|Call)/.test(label) ? "passive" : "aggressive", allIn: /^All-in/.test(label), size, freq, reply });
const side = (over: Partial<WhySide>): WhySide => ({ pot: 100, board, player: 0, names: ["Big blind", "Button"], behind: 400, toCall: 0, plays: [], own: { player: 0, combos: [] }, others: [{ player: 1, combos: hands({ KsQs: [], AhAd: [], "7s7d": [], QsJs: [], "3s2s": [] }) }], equity: [0.5, 0.5], ev: [50, 50], ...over });
const bettor = (bet: number, range: Record<string, number[]>, over: Partial<WhySide> = {}) => side({ plays: [play("Check", 1 - bet, 0, { player: 1, fold: 0, passive: 0.55, aggressive: 0.45 }), play("Bet 75", bet, 0.75, { player: 1, fold: 0.4, passive: 0.5, aggressive: 0.1 })], own: { player: 0, combos: hands(range) }, ...over });
const base = { KsKd: [0.5, 0.5], KcQc: [0.6, 0.4], "8s8d": [0.9, 0.1], QsJs: [0.7, 0.3], "3s2s": [0.8, 0.2] };

// the range bands
{
  const b = bands({ player: 0, combos: hands({ KsKd: [], KcQc: [], "8s8d": [], "3s2s": [], Js2s: [] }) }, board); // 3s2s has a gutshot; Js2s has nothing
  ok("bands: one hand in each of five", [b.strong, b.top, b.mid, b.draw, b.air].every((x) => Math.abs(x - 0.2) < 1e-9), b);
  const sq = Array.from({ length: 169 }, () => ({ weight: 0 })); sq[0] = { weight: 6 }; sq[14] = { weight: 3 }; // AA: 6 hands; KK: 3 left with the Kh on the board
  const c = bands({ player: 1, cells: sq }, board);
  ok("bands from squares: KK is a set, AA an overpair", Math.abs(c.strong - 3 / 9) < 1e-9 && Math.abs(c.top - 6 / 9) < 1e-9, c);
}
// nothing differs
{
  const w = explain(bettor(0.3, base), bettor(0.3, base));
  ok("same spot twice: quiet, no reasons, no hands", w.quiet && !w.reasons.length && !w.hands.length, w);
}
// a lock: the button now always bets when checked to, so checking strong hands gains
{
  const locked = bettor(0.1, { KsKd: [1, 0], KcQc: [0.9, 0.1], "8s8d": [1, 0], QsJs: [0.8, 0.2], "3s2s": [0.8, 0.2] });
  locked.plays[0].reply = { player: 1, fold: 0, passive: 0, aggressive: 1 };
  const w = explain(bettor(0.3, base), locked, { lockedName: "the locks" });
  ok("lock: says it is one spot with and without the locks, first", w.reasons[0]?.id === "lock", w.reasons.map((r) => r.id));
  const r = w.reasons.find((x) => x.id === "reply-check");
  ok("lock: the bet after a check is the reason, and the change goes its way", !!r && /bets 100% of the time there, against 45% here/.test(r.fact) && r.fits === "fits", r);
  ok("lock: the change is told in a sentence", /bets less often: 10% against 30% here/.test(w.changed[0]), w.changed);
  ok("lock: strong hands lead the change", w.hands[0]?.name === "Three of a kind" && w.hands[0].a === 0.5 && w.hands[0].b === 0, w.hands);
}
// a reply at a play that one solve never makes is not read
{
  const a = bettor(0, base); a.plays[1].reply = { player: 1, fold: 0, passive: 1, aggressive: 0 };
  const w = explain(a, bettor(0.3, base));
  ok("a reply to a bet that is never made is left out", !w.reasons.some((r) => r.id === "reply-fold" || r.id === "reply-raise"), w.reasons.map((r) => r.id));
}
// the other player folds more to the bet: bluffs gain
{
  const b = bettor(0.45, { ...base, "3s2s": [0.2, 0.8], QsJs: [0.3, 0.7] }); b.plays[1].reply = { player: 1, fold: 0.6, passive: 0.35, aggressive: 0.05 };
  const w = explain(bettor(0.3, base), b);
  const r = w.reasons.find((x) => x.id === "reply-fold");
  ok("more folds: named, with the figures, and fits more betting", !!r && /folds 60% of the time there, against 40% here/.test(r.fact) && r.fits === "fits", w.reasons);
  ok("more folds: the change is in bluffs", /bluffs/.test(w.from), w.from);
}
// a stronger range, and less money behind
{
  const w = explain(bettor(0.3, base), bettor(0.5, base, { equity: [0.58, 0.42], behind: 120 }));
  const e = w.reasons.find((x) => x.id === "equity"), d = w.reasons.find((x) => x.id === "depth");
  ok("stronger range: wins 58% against 50%, fits", !!e && /wins 58% of the time there, against 50% here/.test(e.fact) && e.fits === "fits", e);
  ok("less behind: 1.2 pots against 4.0", !!d && /1\.2 pots behind there, against 4\.0 here/.test(d.fact), d);
}
// facing a bigger bet: the price
{
  const caller = (toCall: number, fold: number) => side({ pot: 100 + toCall, toCall, plays: [play("Fold", fold), play("Call", 1 - fold - 0.05), play("Raise 250", 0.05, 2.5)], own: { player: 0, combos: hands({ KsKd: [0, 0.9, 0.1], KcQc: [0.1, 0.9, 0], "8s8d": [fold, 1 - fold, 0], QsJs: [fold, 1 - fold, 0], "3s2s": [1, 0, 0] }) } });
  const w = explain(caller(33, 0.3), caller(100, 0.5));
  const r = w.reasons.find((x) => x.id === "price");
  ok("price: a call has to win 33% against 20%, and more folding fits", !!r && /has to win 33% of the time there, against 20% here/.test(r.fact) && r.fits === "fits", w.reasons);
  ok("facing a bet the change is told as folding", w.changed.some((c) => /folds more: 50% against 30%/.test(c)), w.changed);
}
// another turn card
{
  const w = explain(bettor(0.3, base), bettor(0.3, base, { board: ["Kh", "9s", "6d", "6c"] }));
  const r = w.reasons.find((x) => x.id === "board");
  ok("board: both boards written out, the pair noted", !!r && /4♣ here/.test(r.fact) && /6♣ there/.test(r.fact) && /paired there/.test(r.fact), r);
}
// other bet sizes on offer
{
  const b = bettor(0.3, base); b.plays[1] = play("Bet 33", 0.3, 0.33, { player: 1, fold: 0.2, passive: 0.7, aggressive: 0.1 });
  const w = explain(bettor(0.3, base), b);
  ok("sizes: 75% here, 33% there", w.reasons.some((r) => r.id === "sizes" && /75% here; 33% there/.test(r.fact)), w.reasons);
  ok("sizes: the usual bet is smaller", w.changed.some((c) => /smaller: 33% of the pot against 75%/.test(c)), w.changed);
}
// three players: two other ranges are each compared, and nothing breaks
{
  const three = (air: number[]) => side({ names: ["Small blind", "Big blind", "Button"], plays: [play("Check", 0.7), play("Bet 50", 0.3, 0.5)], own: { player: 0, combos: hands(base) }, equity: [0.34, 0.33, 0.33], ev: [30, 30, 40],
    others: [{ player: 1, combos: hands({ KsQs: [], "7s7d": [], QsJs: [], "3s2s": [] }) }, { player: 2, combos: air.map((_x, i) => ({ hand: ["AhAd", "JhTh", "5h3h", "8h2h", "7h2h"][i], weight: air[i] })) }] });
  const w = explain(three([1, 1, 1, 0, 0]), three([1, 1, 1, 3, 3]));
  ok("three players: the button's emptier range is found, the big blind's unchanged range is not", w.reasons.some((r) => r.id === "air" && /^Button/.test(r.fact)) && !w.reasons.some((r) => /^Big blind holds/.test(r.fact)), w.reasons.map((r) => r.fact));
}
if (failed) { console.log(`${failed} failed`); process.exit(1); } else console.log("all passed");
