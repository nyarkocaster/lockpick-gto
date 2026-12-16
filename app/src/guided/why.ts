// "Why do these two solves differ?" Measured differences between two spots at the same decision, each with what
// usually follows from it, ranked by size. No model writes this: every sentence is a rule over numbers the solves
// already hold. The measures take any number of players (the ranges of the others are a list, and so are the
// replies to a play), so a three-player page can feed the same function.
import { MADE, classify } from "./handClass";
import { showBoard } from "./data";

/** A player's range at the decision: exact hands where the solve gives them, else the 169 squares. */
export interface WhyRange {
  player: number;
  combos?: { hand: string; weight: number; freqs?: number[] }[];
  cells?: { weight: number }[];
}
/** What the next player to act does after one of the plays. */
export interface WhyReply {
  player: number; fold: number; passive: number; aggressive: number;
  /** with more players: what came between the play and this reply ("a fold from Small blind") */
  after?: string;
}
export interface WhyPlay {
  label: string; kind: "fold" | "passive" | "aggressive"; allIn: boolean;
  /** a bet or raise as a share of the pot (0 for the rest) */
  size: number; freq: number;
  /** the next player's reply (two players) */
  reply?: WhyReply;
  /** with more players: each other player's reply in turn, each given that the ones before folded (or checked) */
  replies?: WhyReply[];
  /** with more players: the chance that every other player folds to this play */
  takes?: number;
}
export interface WhySide {
  pot: number; board: string[]; player: number; names: string[];
  /** chips the player to act has behind */
  behind: number;
  /** chips to call (0 when nobody has bet) */
  toCall: number;
  plays: WhyPlay[];
  own: WhyRange; others: WhyRange[];
  /** each player's chance to win and what the spot is worth to them, by player number */
  equity: number[]; ev: number[];
}
export interface WhyReason {
  id: string; weight: number;
  /** what is measurably different between the two spots */
  fact: string;
  /** what usually follows from a difference like that */
  follows: string;
  /** whether the change in play goes the way this difference would push it */
  fits: "fits" | "against" | "";
}
export interface WhyHands { name: string; share: number; a: number; b: number; what: string }
export interface Why {
  /** the two strategies are the same to within a few points */
  quiet: boolean;
  /** the change in play, in a sentence or two */
  changed: string[];
  reasons: WhyReason[];
  hands: WhyHands[];
  /** which part of the range the change comes from, in a sentence */
  from: string;
  /** what was set up differently, in a sentence ("" when it is not known) */
  setup: string;
  /** exactly one thing was set up differently, so the whole change comes from it */
  single: boolean;
}
/** A part of the setup that differs between the two solves ("the board", "the pot and the stacks"). */
export interface WhyPart { id: string; word: string }

const RANKS = "AKQJT98765432", SUITS = "shdc";
const pc = (x: number) => `${Math.round(x * 100)}%`;
const pts = (x: number) => `${Math.round(Math.abs(x) * 100)} points`;
const SUIT_SIGN: Record<string, string> = { s: "♠", h: "♥", d: "♦", c: "♣" };
const showCard = (c: string) => (c[0] === "T" ? "10" : c[0]) + SUIT_SIGN[c[1]];

/** the exact hands of a square of the 13 by 13 chart that the board leaves possible */
function cellHands(i: number, dead: Set<string>): string[] {
  const r = Math.floor(i / 13), c = i % 13; const out: string[] = [];
  for (let x = 0; x < 4; x++) for (let y = 0; y < 4; y++) {
    if (r === c ? x >= y : r < c ? x !== y : x === y) continue;
    const hi = RANKS[Math.min(r, c)] + SUITS[x], lo = RANKS[Math.max(r, c)] + SUITS[y];
    if (!dead.has(hi) && !dead.has(lo)) out.push(hi + lo);
  }
  return out;
}
function handsOf(r: WhyRange, board: string[]): { hand: string; weight: number; freqs?: number[] }[] {
  if (r.combos?.length) return r.combos.filter((c) => c.weight > 0);
  const dead = new Set(board); const out: { hand: string; weight: number }[] = [];
  (r.cells ?? []).forEach((cell, i) => {
    if (!cell || !(cell.weight > 0)) return;
    const hs = cellHands(i, dead); if (!hs.length) return;
    // the squares do not say which suits are left, so a square's weight is spread evenly over its hands
    hs.forEach((hand) => out.push({ hand, weight: cell.weight / hs.length }));
  });
  return out;
}
const STRONG = MADE.indexOf("Two pair"), TOP = MADE.indexOf("Top pair"), LOW = MADE.indexOf("Low pair");
type Band = "strong" | "top" | "mid" | "draw" | "air";
const BAND_WORD: Record<Band, string> = { strong: "two pair or better", top: "top pair or an overpair", mid: "a middle or low pair", draw: "a draw and no pair", air: "no pair and no draw" };
function bandOf(hand: string, board: string[]): { band: Band; made: string } {
  const k = classify(hand, board); const m = MADE.indexOf(k.made);
  return { band: m <= STRONG ? "strong" : m <= TOP ? "top" : m <= LOW ? "mid" : k.draws.length ? "draw" : "air", made: k.made };
}
/** how a range splits into strong hands, one pair, draws and nothing, as shares of itself */
export function bands(r: WhyRange, board: string[]): Record<Band, number> & { hands: number } {
  const out = { strong: 0, top: 0, mid: 0, draw: 0, air: 0, hands: 0 };
  if (board.length < 3) return out;
  for (const h of handsOf(r, board)) { out[bandOf(h.hand, board).band] += h.weight; out.hands += h.weight; }
  if (out.hands > 0) (["strong", "top", "mid", "draw", "air"] as Band[]).forEach((b) => { out[b] /= out.hands; });
  return out;
}
/** how far apart two ranges are: the share of one that would have to move to make the other (0 to 1) */
function rangeGap(a: WhyRange, b: WhyRange, boardA: string[], boardB: string[]): number {
  const map = (r: WhyRange, board: string[]) => { const m = new Map<string, number>(); let t = 0; for (const h of handsOf(r, board)) { m.set(h.hand, (m.get(h.hand) ?? 0) + h.weight); t += h.weight; } return { m, t }; };
  const x = map(a, boardA), y = map(b, boardB); if (!(x.t > 0) || !(y.t > 0)) return 0;
  let d = 0; const keys = new Set([...x.m.keys(), ...y.m.keys()]);
  keys.forEach((k) => { d += Math.abs((x.m.get(k) ?? 0) / x.t - (y.m.get(k) ?? 0) / y.t); });
  return d / 2;
}
function boardFacts(board: string[]): { paired: boolean; flush: boolean; flushDraw: boolean; straight: boolean; top: number } {
  const rk = board.map((c) => "23456789TJQKA".indexOf(c[0]));
  const suit = new Map<string, number>(); board.forEach((c) => suit.set(c[1], (suit.get(c[1]) ?? 0) + 1));
  const most = Math.max(0, ...suit.values());
  // three board cards inside a run of five ranks (the ace also low): a straight can be made with two cards
  const set = new Set(rk); if (set.has(12)) set.add(-1);
  let straight = false;
  for (let lo = -1; lo <= 8; lo++) { let n = 0; for (let r = lo; r < lo + 5; r++) if (set.has(r)) n++; if (n >= 3) straight = true; }
  return { paired: new Set(rk).size < rk.length, flush: most >= 3, flushDraw: most === 2 && board.length < 5, straight, top: Math.max(...rk) };
}
const total = (s: WhySide, kind: WhyPlay["kind"]) => s.plays.reduce((t, p) => t + (p.kind === kind ? p.freq : 0), 0);
/** the usual bet as a share of the pot: the sizes weighted by how often each is used */
function usualSize(s: WhySide): number | null {
  const agg = s.plays.filter((p) => p.kind === "aggressive" && p.freq > 0); const f = agg.reduce((t, p) => t + p.freq, 0);
  return f >= 0.03 ? agg.reduce((t, p) => t + p.freq * p.size, 0) / f : null;
}
/** the play of the other spot that stands for this one: the same kind, then the nearest size */
function twin(p: WhyPlay, others: WhyPlay[]): WhyPlay | null {
  const same = others.filter((o) => o.kind === p.kind && o.allIn === p.allIn && (p.kind !== "passive" || /^Check/.test(o.label) === /^Check/.test(p.label)));
  return same.sort((x, y) => Math.abs(x.size - p.size) - Math.abs(y.size - p.size))[0] ?? null;
}

/**
 * Compares the same decision in two spots. `a` is the solve on screen ("here"), `b` the other ("there").
 * `lockedName`: the two are one result with and without its locks.
 */
export function explain(a: WhySide, b: WhySide, opts: { lockedName?: string; parts?: WhyPart[]; partsFrom?: "setup" | "read" } = {}): Why {
  // "You (Big blind)" reads badly inside a sentence ("You (Big blind) has"): the seat alone is used
  const nm = (i: number, or: string) => (a.names[i] ?? or).replace(/^You \((.+)\)$/, "$1");
  const me = nm(a.player, "The player");
  const dAgg = total(b, "aggressive") - total(a, "aggressive"), dFold = total(b, "fold") - total(a, "fold"), dPass = total(b, "passive") - total(a, "passive");
  const sizeA = usualSize(a), sizeB = usualSize(b); const dSize = sizeA !== null && sizeB !== null ? sizeB - sizeA : null;
  const allIn = (s: WhySide) => s.plays.reduce((t, p) => t + (p.allIn ? p.freq : 0), 0); const dAllIn = allIn(b) - allIn(a);
  const facing = a.toCall > 0 || b.toCall > 0;
  const quiet = Math.abs(dAgg) < 0.03 && Math.abs(dFold) < 0.03 && Math.abs(dPass) < 0.03 && (dSize === null || Math.abs(dSize) < 0.06);

  // --- the change in play, in words
  const changed: string[] = [];
  const betWord = facing ? "raises" : "bets";
  if (Math.abs(dAgg) >= 0.03) changed.push(`There, ${me} ${betWord} ${dAgg > 0 ? "more" : "less"} often: ${pc(total(b, "aggressive"))} against ${pc(total(a, "aggressive"))} here.`);
  if (facing && Math.abs(dFold) >= 0.03) changed.push(`${me} folds ${dFold > 0 ? "more" : "less"}: ${pc(total(b, "fold"))} against ${pc(total(a, "fold"))}.`);
  if (dSize !== null && Math.abs(dSize) >= 0.06) changed.push(`The usual ${facing ? "raise" : "bet"} is ${dSize > 0 ? "bigger" : "smaller"}: ${pc(sizeB!)} of the pot against ${pc(sizeA!)}.`);
  if (Math.abs(dAllIn) >= 0.03) changed.push(`All-in ${dAllIn > 0 ? "more" : "less"} often: ${pc(allIn(b))} against ${pc(allIn(a))}.`);
  if (!changed.length) changed.push(quiet ? "The whole range plays this decision the same way in both solves, to within 3 points." : `The totals are close; the change is in which hands make each play.`);

  // --- does the change go the way a difference would push it?
  const active = Math.abs(dAgg) >= 0.03 ? dAgg : facing && Math.abs(dFold) >= 0.03 ? -dFold : 0; // more betting, or less folding
  const fit = (push: number): WhyReason["fits"] => (quiet || !push ? "" : active ? (push * active > 0 ? "fits" : "against") : "");
  const fitSize = (push: number): WhyReason["fits"] => (dSize !== null && Math.abs(dSize) >= 0.06 ? (push * dSize > 0 ? "fits" : "against") : fit(push));
  const reasons: WhyReason[] = [];

  const many = a.others.length > 1;

  // 1. what the next player does after each play
  const reps = (p: WhyPlay) => p.replies ?? (p.reply ? [p.reply] : []);
  for (const p of a.plays) {
    const q = twin(p, b.plays); if (!q) continue;
    // a reply is only read where the play is really made in both solves, and to a bet of about the same size
    if (Math.min(p.freq, q.freq) < 0.03 || Math.abs(q.size - p.size) > Math.max(0.12, 0.25 * p.size)) continue;
    const lockBoost = opts.lockedName ? 1.6 : 1;
    const size = p.allIn ? "an all-in" : `a ${facing ? "raise" : "bet"} of ${pc(p.size)} of the pot`;
    if (p.kind === "aggressive" && p.takes !== undefined && q.takes !== undefined && Math.abs(q.takes - p.takes) >= 0.05) { const d = q.takes - p.takes;
      reasons.push({ id: "reply-allfold", weight: Math.abs(d) * 1.7 * lockBoost,
        fact: `${size[0].toUpperCase() + size.slice(1)} wins the pot at once ${pc(q.takes)} of the time there, against ${pc(p.takes)} here: that is how often every other player folds.`,
        follows: d > 0 ? "A bet that takes the pot more often makes every bluff worth more. With two players to get through that is rare, so a rise here moves weak hands into the betting range." : "A bet that takes the pot less often has to be right when called. With two players to get through, the betting range moves toward hands that want callers.",
        fits: fit(d) }); }
    reps(p).forEach((rp, k) => {
      const rq = reps(q)[k]; if (!rq || rq.player !== rp.player || (rp.after ?? "") !== (rq.after ?? "")) return;
      const who = nm(rp.player, "the next player"); const after = rp.after ? ` and ${rp.after}` : ""; const later = k ? 0.8 : 1;
      if (p.kind === "passive" && /^Check/.test(p.label)) {
        const d = rq.aggressive - rp.aggressive;
        if (Math.abs(d) >= 0.08) reasons.push({ id: "reply-check", weight: Math.abs(d) * 1.2 * lockBoost * later,
          fact: `After a check${after}, ${who} bets ${pc(rq.aggressive)} of the time there, against ${pc(rp.aggressive)} here.`,
          follows: d > 0 ? "A player who bets more when checked to pays off checks with strong hands (to call or raise) and makes checking weak hands cost more. Strong hands check more and the betting range thins out." : "A player who bets less when checked to lets weak hands see the next card for free, and gives strong hands less reason to wait. Strong hands bet for themselves more.",
          fits: quiet ? "" : Math.abs(dPass) >= 0.03 ? ((d > 0) === (dPass > 0) ? "fits" : "against") : "" });
      }
      if (p.kind === "aggressive") {
        const d = rq.fold - rp.fold; const then = rp.after ? `, after ${rp.after}` : "";
        if (Math.abs(d) >= 0.05) reasons.push({ id: "reply-fold", weight: Math.abs(d) * 1.5 * lockBoost * later,
          fact: `Facing ${size}${then}, ${who} folds ${pc(rq.fold)} of the time there, against ${pc(rp.fold)} here.`,
          follows: d > 0 ? "More folds make every bluff worth more, and give strong hands less to win by betting. Weak hands bet more and some strong hands slow down." : "Fewer folds make bluffs worth less and value bets worth more. The betting range moves toward hands that want to be called.",
          fits: fit(d) });
        const r = rq.aggressive - rp.aggressive;
        if (Math.abs(r) >= 0.05) reasons.push({ id: "reply-raise", weight: Math.abs(r) * 1.3 * lockBoost * later,
          fact: `Facing ${size}${then}, ${who} raises ${pc(rq.aggressive)} of the time there, against ${pc(rp.aggressive)} here.`,
          follows: r > 0 ? "More raises punish thin bets: a medium hand that bets and is raised has to give up the pot. Betting ranges get tighter or smaller." : "Fewer raises make thin bets safer. More medium hands can bet.",
          fits: fit(-r) });
      }
    });
  }

  // 2. whose range is stronger
  const eA = a.equity[a.player], eB = b.equity[b.player];
  if (eA > 0 && eB > 0 && Math.abs(eB - eA) >= 0.02) reasons.push({ id: "equity", weight: Math.abs(eB - eA) * 4,
    fact: `${me}'s range wins ${pc(eB)} of the time there, against ${pc(eA)} here.`,
    follows: eB > eA ? `A range that is ahead more often ${facing ? "folds less and raises more" : "bets more often"}.` : `A range that is behind more often ${facing ? "folds more and raises less" : "checks more"}.`,
    fits: fit(eB - eA) });

  // 3. who holds the strongest hands, and how much of the other range is empty
  const ownA = bands(a.own, a.board), ownB = bands(b.own, b.board);
  a.others.forEach((o) => {
    const o2 = b.others.find((x) => x.player === o.player); if (!o2) return;
    const who = nm(o.player, "the other player"); const xA = bands(o, a.board), xB = bands(o2, b.board);
    if (!(xA.hands > 0) || !(xB.hands > 0) || !(ownA.hands > 0) || !(ownB.hands > 0)) return;
    const leadA = ownA.strong - xA.strong, leadB = ownB.strong - xB.strong;
    if (Math.abs(leadB - leadA) >= 0.03) reasons.push({ id: "nuts", weight: Math.abs(leadB - leadA) * 4,
      fact: `Two pair or better: ${me} ${pc(ownB.strong)}, ${who} ${pc(xB.strong)} there; ${me} ${pc(ownA.strong)}, ${who} ${pc(xA.strong)} here.`,
      follows: leadB > leadA ? `The player with more of the strongest hands can bet big and often, because ${many ? "that" : "the other"} range cannot raise back freely.` : "With fewer of the strongest hands than before, big bets run into more hands that can raise, so bets get smaller or turn into checks.",
      fits: fitSize(leadB - leadA) });
    if (Math.abs(xB.air - xA.air) >= 0.05) reasons.push({ id: "air", weight: Math.abs(xB.air - xA.air) * 2.2,
      fact: `${who} holds no pair and no draw ${pc(xB.air)} of the time there, against ${pc(xA.air)} here.`,
      follows: xB.air > xA.air ? "A range with more empty hands folds more, so bets win the pot more often; small bets do the job." : "A range with fewer empty hands calls more, so bluffs pay less and bets need more behind them.",
      fits: fit(xB.air - xA.air) });
    const gap = rangeGap(o, o2, a.board, b.board);
    if (gap >= 0.1 && a.board.join() === b.board.join()) reasons.push({ id: "range-other", weight: gap * 1.2,
      fact: `${who} arrives with a different range: ${pc(gap)} of it is different hands.`,
      follows: opts.lockedName ? "The lock changes which hands take this line, so the range that gets here is another one. The other lines about that range follow from this." : "The other lines about that range follow from which hands it holds; the two solves are answering different opponents.", fits: "" });
  });
  const ownGap = rangeGap(a.own, b.own, a.board, b.board);
  if (ownGap >= 0.1 && a.board.join() === b.board.join()) reasons.push({ id: "range-own", weight: ownGap * 1.2,
    fact: `${me} arrives with a different range: ${pc(ownGap)} of it is different hands.`,
    follows: opts.lockedName ? "The lock changes which hands take this line. Part of the change is which hands are here to play, and part is how the same hand is played." : "Part of the change is which hands are here to play, and part is how the same hand is played.", fits: "" });

  // 4. money behind against the pot
  const sprA = a.pot > 0 ? a.behind / a.pot : 0, sprB = b.pot > 0 ? b.behind / b.pot : 0;
  if (sprA > 0 && sprB > 0 && Math.abs(sprB - sprA) / Math.max(sprA, sprB) >= 0.2) reasons.push({ id: "depth", weight: Math.min(1, Math.abs(Math.log(sprB / sprA))) * 0.6,
    fact: `${me} has ${sprB.toFixed(1)} pots behind there, against ${sprA.toFixed(1)} here.`,
    follows: sprB < sprA ? "With less behind, one or two bets put the stacks in. One pair is worth playing for everything more often, and all-in shows up sooner." : a.board.length >= 5 ? "With more behind, bigger bets and raises are possible. One pair is worth less against a range that can still raise, and the strongest hands matter more." : "With more behind, there is room for bigger bets on later streets. One pair is worth less against a range that can keep betting, and the strongest hands matter more.",
    fits: Math.abs(dAllIn) >= 0.03 ? ((sprB < sprA) === (dAllIn > 0) ? "fits" : "against") : "" });

  // 5. the price of a call
  if (a.toCall > 0 && b.toCall > 0) {
    const needA = a.toCall / (a.pot + a.toCall), needB = b.toCall / (b.pot + b.toCall);
    if (Math.abs(needB - needA) >= 0.03) reasons.push({ id: "price", weight: Math.abs(needB - needA) * 5,
      fact: `A call has to win ${pc(needB)} of the time there, against ${pc(needA)} here (the bet is ${pc(b.toCall / b.pot)} of the pot against ${pc(a.toCall / a.pot)}).`,
      follows: needB > needA ? "A bigger bet gives a worse price, so more of the range folds, and the hands that continue are stronger." : "A smaller bet gives a better price, so more of the range continues.",
      fits: quiet || Math.abs(dFold) < 0.03 ? "" : (needB > needA) === (dFold > 0) ? "fits" : "against" });
  }

  // 6. the board
  if (a.board.join() !== b.board.join()) {
    const fa = boardFacts(a.board), fb = boardFacts(b.board); const notes: string[] = [];
    if (fa.flush !== fb.flush) notes.push(fb.flush ? "a flush is possible there" : "a flush is possible only here");
    else if (fa.flushDraw !== fb.flushDraw) notes.push(fb.flushDraw ? "a flush draw is possible there" : "a flush draw is possible only here");
    if (fa.paired !== fb.paired) notes.push(fb.paired ? "the board is paired there" : "the board is paired only here");
    if (fa.straight !== fb.straight) notes.push(fb.straight ? "a straight is possible there" : "a straight is possible only here");
    if (fa.top !== fb.top) notes.push(fb.top > fa.top ? "its top card is higher there" : "its top card is lower there");
    reasons.push({ id: "board", weight: 0.45,
      fact: `The boards differ: ${showBoard(a.board).map(showCard).join(" ")} here, ${showBoard(b.board).map(showCard).join(" ")} there${notes.length ? " (" + notes.join("; ") + ")" : ""}.`,
      follows: "A card changes who holds the strong hands and how many draws are left. The other lines here about each range's strength are the board's effect in numbers.", fits: "" });
  }

  // 7. the sizes on offer. A size only one solve has is named with how often it is used and which plays its hands
  // came from; with no size in common the two lists are given.
  {
    const bets = (s: WhySide) => s.plays.filter((p) => p.kind === "aggressive" && !p.allIn);
    const word = facing ? "raise" : "bet"; const sz = (p: WhyPlay) => `${Math.round(p.size * 100)}%`;
    const alone = (xs: WhyPlay[], ys: WhyPlay[]) => xs.filter((p) => !ys.some((q) => Math.abs(q.size - p.size) <= 0.05));
    const onlyA = alone(bets(a), bets(b)), onlyB = alone(bets(b), bets(a));
    // where a size's hands came from: the plays the solve without it makes more often
    const from = (has: WhySide, lacks: WhySide, extra: WhyPlay[]) => {
      const out: { what: string; d: number; lo: number; hi: number }[] = [];
      for (const q of lacks.plays) {
        const p = q.allIn ? has.plays.find((x) => x.allIn) : q.kind === "aggressive" ? has.plays.find((x) => x.kind === "aggressive" && !x.allIn && Math.abs(x.size - q.size) <= 0.05 && !extra.includes(x)) : has.plays.find((x) => x.label.split(" ")[0] === q.label.split(" ")[0]);
        const d = q.freq - (p?.freq ?? 0); if (d >= 0.02) out.push({ what: q.allIn ? "the all-in" : q.kind === "aggressive" ? `the ${word} of ${sz(q)}` : q.kind === "fold" ? "folding" : /^Check/.test(q.label) ? "checking" : "calling", d, lo: p?.freq ?? 0, hi: q.freq });
      }
      return out.sort((x, y) => y.d - x.d).slice(0, 3);
    };
    const tell = (extra: WhyPlay[], has: WhySide, lacks: WhySide, hasWord: string, lacksWord: string) => {
      const used = extra.reduce((t, p) => t + p.freq, 0); const src = from(has, lacks, extra);
      return { fact: `${hasWord[0].toUpperCase() + hasWord.slice(1)} ${me} has ${extra.length > 1 ? `${word} sizes` : `a ${word}`} of ${extra.map(sz).join(" and ")} of the pot that the solve ${lacksWord} does not offer, and uses ${extra.length > 1 ? "them" : "it"} ${pc(used)} of the time.`,
        follows: (src.length ? `The hands that take ${extra.length > 1 ? "them" : "it"} come from ${src.map((x) => `${x.what} (${pc(x.hi)} ${lacksWord}, ${pc(x.lo)} ${hasWord})`).join(" and from ")}. ` : "") + "A size that only one solve has draws hands from the plays on either side of it, even when nothing else is different.", used };
    };
    if (onlyA.length && !onlyB.length) { const t = tell(onlyA, a, b, "here", "there"); reasons.push({ id: "sizes", weight: 0.3 + t.used, fact: t.fact, follows: t.follows, fits: "" }); }
    else if (onlyB.length && !onlyA.length) { const t = tell(onlyB, b, a, "there", "here"); reasons.push({ id: "sizes", weight: 0.3 + t.used, fact: t.fact, follows: t.follows, fits: "" }); }
    else if (onlyA.length && onlyB.length) reasons.push({ id: "sizes", weight: 0.5,
      fact: `The ${word} sizes on offer differ: ${bets(a).map(sz).join(", ")} here; ${bets(b).map(sz).join(", ")} there.`,
      follows: "Each hand takes the size nearest to the one it wants. With other sizes to pick from, hands move between betting and checking even when nothing else changed.", fits: "" });
  }

  reasons.sort((x, y) => y.weight - x.weight);
  // with more players the replies come one line a player: at most three of them are kept, so the ranges and the
  // money still get a line
  let replies = 0; const shown = reasons.filter((r) => !/^reply-/.test(r.id) || ++replies <= 3).slice(0, many ? 5 : 4);

  // --- what was set up differently. One thing: the whole change comes from it, and the lines say how.
  const parts = [...(opts.parts ?? [])];
  if (a.board.join() !== b.board.join() && !parts.some((x) => x.id === "board")) parts.unshift({ id: "board", word: "the board" });
  const list = (w: string[]) => (w.length < 2 ? w.join("") : w.slice(0, -1).join(", ") + " and " + w[w.length - 1]);
  const lead = opts.partsFrom === "read" ? "Of what can be read from the two results, " : "";
  const cap = (t: string) => t[0].toUpperCase() + t.slice(1);
  let setup = "", single = false;
  if (opts.lockedName) { single = true; setup = quiet ? `The only difference in the setup is ${opts.lockedName}, and at this decision it changes nothing.` : `The only difference in the setup is ${opts.lockedName}, so all of the change comes from it. The starting ranges, the stacks and the board are the same; the lines below show the lock at work.`; }
  else if (opts.partsFrom) {
    if (parts.length === 1) { single = true; setup = quiet ? cap(`${lead}the only difference in the setup is ${parts[0].word}, and at this decision it changes nothing.`) : cap(`${lead}the only difference in the setup is ${parts[0].word}, so all of the change comes from it. The lines below show how it does its work.`); }
    else if (parts.length > 1) setup = cap(`${lead}${parts.length} things are set up differently: ${list(parts.map((x) => x.word))}. Each has a part in the change. The lines below rank what follows from them; they do not say how much each accounts for.`);
    else setup = quiet ? "" : cap(`${lead}nothing is set up differently: this is one spot solved twice. A change this size is inside what the two solves' accuracy allows, or one of them was stopped early.`);
  }

  // --- which hands the change comes from: each kind of hand's share of the main play in the two solves
  const kind: WhyPlay["kind"] = Math.abs(dAgg) >= 0.03 || !facing ? "aggressive" : "fold"; const what = kind === "aggressive" ? betWord : "folds";
  const tally = (s: WhySide) => { const m = new Map<string, { w: number; f: number; band: Band }>(); let t = 0;
    if (s.board.length < 3) return { m, t };
    for (const h of s.own.combos ?? []) { if (!(h.weight > 0) || !h.freqs) continue; const k = bandOf(h.hand, s.board); const f = s.plays.reduce((x, p, i) => x + (p.kind === kind ? h.freqs![i] ?? 0 : 0), 0);
      const e = m.get(k.made) ?? { w: 0, f: 0, band: k.band }; e.w += h.weight; e.f += h.weight * f; m.set(k.made, e); t += h.weight; }
    return { m, t }; };
  const ta = tally(a), tb = tally(b); const hands: (WhyHands & { band: Band })[] = [];
  if (ta.t > 0 && tb.t > 0) for (const [name, x] of ta.m) { const y = tb.m.get(name); if (!y || !(x.w > 0) || !(y.w > 0)) continue;
    const share = (x.w / ta.t + y.w / tb.t) / 2, fa = x.f / x.w, fb = y.f / y.w;
    if (share >= 0.02 && Math.abs(fb - fa) >= 0.06) hands.push({ name, share, a: fa, b: fb, what, band: x.band }); }
  hands.sort((x, y) => Math.abs(y.b - y.a) * y.share - Math.abs(x.b - x.a) * x.share);
  const moved: Record<Band, number> = { strong: 0, top: 0, mid: 0, draw: 0, air: 0 };
  hands.forEach((h) => { moved[h.band] += Math.abs(h.b - h.a) * h.share; });
  const all = Object.values(moved).reduce((s, x) => s + x, 0);
  let from = "";
  if (all > 0.01) {
    const value = moved.strong + moved.top, bluff = moved.air + moved.draw, middle = moved.mid;
    const lead = Math.max(value, bluff, middle);
    from = lead === value && value / all >= 0.45 ? `Most of the change is in strong hands (${BAND_WORD.strong}, ${BAND_WORD.top}): it is about getting value.`
      : lead === bluff && bluff / all >= 0.45 ? `Most of the change is in hands with ${BAND_WORD.air} or only a draw: it is about bluffs.`
      : lead === middle && middle / all >= 0.45 ? `Most of the change is in ${BAND_WORD.mid.replace(/^a /, "")}s: it is about protection and keeping the pot small.`
      : "The change is spread across strong, medium and weak hands.";
  }
  return { quiet, changed, reasons: shown, hands: hands.slice(0, 5).map(({ band: _b, ...h }) => h), from, setup, single };
}
