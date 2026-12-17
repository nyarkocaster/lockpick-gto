// Grading for the trainer: what a decision cost, and what to call it.
import type { DrillPrice } from "./api";

import type * as Api2 from "./api";
import type * as Api3 from "./api3";

/** A practice hand as the screen needs it, whatever the number of players. */
export interface PStep {
  history: number[]; events: { kind: string; who: number; label: string; amount: number; card: string; index: number }[];
  board: string[]; street: string; pot: number; bets: number[]; stacks: number[]; folded: boolean[];
  /** the largest amount in when the street began, where the solve keeps it */
  street_base?: number;
  price: DrillPrice | null; over: string | null; winners: number[]; note: string; need_turn: number[] | null;
}
export interface PEngine {
  deal(which: "base" | "locked", start: number[], hero: number, seed: number, hand: string): Promise<string[]>;
  step(which: "base" | "locked", history: number[], hero: number, hands: string[], seed: number): Promise<PStep>;
  price(which: "base" | "locked", history: number[], hand: string): Promise<DrillPrice>;
  solveTurn?(history: number[]): Promise<unknown>;
  /** a decision as the result page reads it: the board, the plays, and every hand of the range with what it does */
  node?(which: "base" | "locked", history: number[]): Promise<Api2.NodeView>;
  /** how the whole range plays a decision: the plays, and how often each is made */
  range?(which: "base" | "locked", history: number[]): Promise<{ actions: string[]; freqs: number[] }>;
}
/** Two players: the solve of a result tab. */
export function engine2(api: typeof Api2, threads: () => number): PEngine {
  return {
    async deal(which, start, hero, seed, hand) { const d = await api.studyDrillDeal(which, start, hero, seed, hand); const out = ["", ""]; out[hero] = d.hero_hand; out[1 - hero] = d.villain_hand; return out; },
    async step(which, history, hero, hands, seed) {
      const s = await api.studyDrillStep(which, history, hero, hands[hero], hands[1 - hero], seed);
      const winners = s.over !== "showdown" ? [] : s.result === "win" ? [hero] : s.result === "lose" ? [1 - hero] : [0, 1];
      return { ...s, stacks: [s.stack, s.stack], folded: [s.over === "fold_hero" ? hero === 0 : s.over === "fold_villain" ? hero === 1 : false, s.over === "fold_hero" ? hero === 1 : s.over === "fold_villain" ? hero === 0 : false], over: s.over === "fold_villain" ? "fold_others" : s.over, winners };
    },
    price: (which, history, hand) => api.studyDrillPrice(which, history, hand),
    solveTurn: (history) => api.studyTurn(history, 0.1, 60, threads()),
    node: (which, history) => api.studyNode(which, history),
    range: (which, history) => api.studyNode(which, history).then((v) => ({ actions: v.actions, freqs: v.action_freqs })),
  };
}
/** Three players. The solve counts a bet from the start of the spot; the screen shows it within the street. */
export function engine3(api: typeof Api3): PEngine {
  const word = (label: string) => label.replace(/\s*-?\d+(\.\d+)?$/, "");
  return {
    async deal(which, start, hero, seed, hand) { return (await api.mwDrillDeal(which, start, hero, seed, hand)).hands; },
    async step(which, history, hero, hands, seed) {
      const s = await api.mwDrillStep(which, history, hero, hands, seed);
      // the labels carry the solve's own count of chips (from the start of the spot); the amounts are within the street
      const price = s.price ? { ...s.price, actions: s.price.actions.map((l, i) => (s.price!.amounts[i] > 0 ? `${word(l)} ${Math.round(s.price!.amounts[i])}` : word(l))) } : null;
      return { ...s, price, need_turn: null };
    },
    async price(which, history, hand) { return api.mwDrillPrice(which, history, hand); },
    node: (which, history) => api.mwNode(which, history, false).then((v) => v as unknown as Api2.NodeView),
    range: (which, history) => api.mwNode(which, history, false).then((v) => ({ actions: v.actions, freqs: v.action_freqs })),
  };
}

export type Grade = "best" | "good" | "slip" | "mistake" | "blunder";
export const GRADES: Grade[] = ["best", "good", "slip", "mistake", "blunder"];
export const GRADE_WORD: Record<Grade, string> = { best: "Best", good: "Good", slip: "Slip", mistake: "Mistake", blunder: "Blunder" };

export interface Graded {
  grade: Grade;
  /** what the action gave up against the best one, in the solve's chips */
  loss: number;
  /** the same as a share of the pot at the decision (0 to 1) */
  share: number;
  /** one plain sentence on why it got this grade */
  why: string;
}

/** A play the solve itself makes at least this often with the hand counts as right. */
export const MIXED = 0.05;

/**
 * Grades one decision.
 * `noise`: the most the solve itself can be off by, in chips (its accuracy times the starting pot). Nothing smaller
 * than that is ever called a mistake, because the solve cannot tell such plays apart.
 */
export function grade(p: Pick<DrillPrice, "freqs" | "evs" | "best">, chosen: number, pot: number, noise: number, cost: (chips: number) => string, potWords = true): Graded {
  const loss = Math.max(0, p.evs[p.best] - p.evs[chosen]);
  const share = pot > 0 ? loss / pot : 0;
  const f = p.freqs[chosen] ?? 0;
  const top = Math.max(...p.freqs);
  if (chosen === p.best || loss <= 1e-9) return { grade: "best", loss: 0, share: 0, why: f >= 0.995 ? "The solve always plays this hand this way." : `The most valuable play. The solve makes it ${pc(f)} of the time with this hand.` };
  if (f >= MIXED && f >= top - 1e-9) return { grade: "best", loss, share, why: `The solve's most common play with this hand (${pc(f)} of the time).` };
  if (f >= MIXED) return { grade: "good", loss, share, why: `The solve mixes here and makes this play ${pc(f)} of the time with this hand.` };
  if (loss <= noise) return { grade: "good", loss, share, why: `Too close to call: it gives up ${cost(loss)}, which is inside the solve's own accuracy (${cost(noise)}).` };
  const g: Grade = share < 0.02 ? "slip" : share < 0.08 ? "mistake" : "blunder";
  return { grade: g, loss, share, why: `It gives up ${cost(loss)}${potWords ? `, ${pc(share)} of the pot` : ""}. The solve ${f < 0.005 ? "never plays" : `plays it only ${pc(f)} of the time with`} this hand${f < 0.005 ? " this way" : ""}.` };
}
const pc = (x: number) => (x > 0 && x < 0.01 ? "under 1%" : `${Math.round(x * 100)}%`);

export interface Tally { hands: number; decisions: number; loss: number; counts: Record<Grade, number>; byStreet: Record<string, { n: number; loss: number; wrong: number }>; timeouts: number }
export const newTally = (): Tally => ({ hands: 0, decisions: 0, loss: 0, counts: { best: 0, good: 0, slip: 0, mistake: 0, blunder: 0 }, byStreet: {}, timeouts: 0 });
export function addTo(t: Tally, g: Graded, street: string) {
  t.decisions += 1; t.loss += g.grade === "best" || g.grade === "good" ? 0 : g.loss; t.counts[g.grade] += 1;
  const s = (t.byStreet[street] ??= { n: 0, loss: 0, wrong: 0 });
  s.n += 1;
  if (g.grade !== "best" && g.grade !== "good") { s.loss += g.loss; s.wrong += 1; }
}

// ---- the arithmetic of facing a bet: the price of a call, and the rule of thumb for how much of a range continues

export interface Facing {
  /** what a call costs, and the pot it is called into (the bet included) */
  toCall: number; pot: number;
  /** how often the call has to win to break even (0 to 1) */
  need: number;
  /** minimum defence: the share of the range that has to continue so that a bet with nothing does not profit by
   *  itself; null when the bettor's own stake on the street is not known */
  mdf: number | null;
}
/**
 * `pot`: everything in the middle, the bet being faced included. `toCall`: what it costs to call.
 * `stake`: what the bettor has put in on this street (the bet, or the whole raise); leave out when it is not known.
 */
export function facingBet(pot: number, toCall: number, stake?: number): Facing | null {
  if (!(toCall > 1e-9) || !(pot > 0)) return null;
  return { toCall, pot, need: toCall / (pot + toCall), mdf: stake && stake > 0 && stake < pot ? 1 - stake / pot : null };
}
/**
 * The price of the call and the rule of thumb, in sentences. `continues`: the share of the range the solve
 * continues with here (0 to 1); `river`: no more cards to come; `callers`: how many players still have to answer
 * the bet (1 with two players).
 */
export function facingWords(f: Facing, o: { continues?: number | null; river: boolean; callers?: number; cost: (chips: number) => string }): string[] {
  const out = [`Price: ${o.cost(f.toCall)} to call into a pot of ${o.cost(f.pot)}. A call has to win ${pcw(f.need)} of the time to break even.`];
  if (f.mdf === null) return out;
  const many = (o.callers ?? 1) > 1;
  let rule = `Rule of thumb (minimum defence): ${many ? "between them, the players facing this bet continue" : "continue"} with ${pcw(f.mdf)} of the range, so that a bet with nothing does not profit by itself.`;
  if (o.continues !== undefined && o.continues !== null) {
    const d = o.continues - f.mdf;
    rule += ` This solve continues with ${pcw(o.continues)}${many ? " for this player alone" : ""}.`;
    if (!many) rule += d < -0.05 ? (o.river ? " It folds more than the rule: the bettor's range here is strong enough that giving up is right more often." : " It folds more than the rule, as solves often do before the river: the bettor's range is the stronger one, and a bluff still has cards to come.")
      : d > 0.05 ? " It continues more than the rule: the bettor has many bluffs or thin bets here, and folding would give up too much." : " That is close to the rule.";
  }
  out.push(rule);
  return out;
}
const pcw = (x: number) => `${Math.round(x * 100)}%`;
