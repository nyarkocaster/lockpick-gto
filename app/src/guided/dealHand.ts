// A hand played from the deal, heads-up: the play before the flop follows a solved preflop chart (the other player
// plays as the chart does), and a hand that reaches the flop goes on to a solved flop from a pack on this computer
// that was made for that very line of play. These are the pieces with no screen in them.
import type { FlopLine, Preflop, PreNode } from "./api3";

export type Seat = "SB" | "BB";
export const seatOf = (player: string): Seat => (player === "Small blind" ? "SB" : "BB");
export const seatName = (s: Seat) => (s === "SB" ? "Button (small blind)" : "Big blind");

/** A play as the chart writes it in a line: "Raise to 3" is "raise 3", "Re-raise to 5" is "raise 5". */
export function stepWord(action: string): string {
  const m = /^(?:Raise|Re-raise) to ([\d.]+)/.exec(action);
  return m ? `raise ${m[1]}` : action.toLowerCase();
}
/** The line of play once `action` is made at `node`, as the chart and the packs write it: "SB raise 2 > BB call". */
export const pathAfter = (node: PreNode, action: number) => `${node.path ? node.path + " > " : ""}${seatOf(node.player)} ${stepWord(node.actions[action])}`;

export type HandEnd =
  | { kind: "fold"; folder: Seat; path: string }
  /** all the chips went in before the flop: the cards decide it */
  | { kind: "allin"; path: string }
  /** the flop is dealt; `line` is the chart's entry for this line of play (pot, stacks, ranges), when it has one */
  | { kind: "flop"; path: string; line: FlopLine | null };
/** What a play at a decision leads to: the next decision's number, or how the play before the flop ended. */
export function afterPlay(chart: Preflop, node: PreNode, action: number): { next: number } | { end: HandEnd } {
  const next = node.next[action];
  if (next >= 0) return { next };
  const path = pathAfter(node, action); const name = node.actions[action];
  if (name === "Fold") return { end: { kind: "fold", folder: seatOf(node.player), path } };
  if (/all-in/.test(path)) return { end: { kind: "allin", path } };
  return { end: { kind: "flop", path, line: chart.lines.find((l) => l.path === path) ?? null } };
}

export interface PackLike { id: string; found: boolean; stack_bb?: number; ante_bb?: number; preflop_line?: string; flops: { flop: string; file: string }[] }
/** The pack on this computer made for a line of play of a chart, if there is one. */
export function packFor<P extends PackLike>(packs: P[], stack: number, ante: number, path: string): P | null {
  return packs.find((p) => p.found && p.flops.length > 0 && p.preflop_line === path && Math.abs((p.stack_bb ?? 0) - stack) < 1e-6 && Math.abs((p.ante_bb ?? 0) - ante) < 1e-6) ?? null;
}
/** The lines of a chart that reach a flop, the most common first, each with whether a pack covers it. */
export function coverage<P extends PackLike>(chart: Preflop, packs: P[], stack: number, ante: number): { path: string; freq: number; pack: P | null }[] {
  return [...chart.lines].sort((a, b) => b.freq - a.freq).map((l) => ({ path: l.path, freq: l.freq, pack: packFor(packs, stack, ante, l.path) }));
}
/** One of the pack's flops that does not use either of the cards held; `roll` is a number from 0 to 1. */
export function pickFlop<F extends { flop: string }>(flops: F[], held: string, roll: number): F | null {
  const mine = [held.slice(0, 2), held.slice(2, 4)];
  const ok = flops.filter((f) => !(f.flop.match(/.{2}/g) ?? []).some((c) => mine.includes(c)));
  return ok.length ? ok[Math.min(ok.length - 1, Math.floor(roll * ok.length))] : null;
}

const RANKS = "23456789TJQKA", SUITS = "shdc";
/** Two different cards, each as likely as any other: "AhKd". `roll` gives numbers from 0 to 1. */
export function dealCards(roll: () => number): string {
  const a = Math.min(51, Math.floor(roll() * 52)); let b = Math.min(50, Math.floor(roll() * 51)); if (b >= a) b++;
  const [hi, lo] = a >> 2 >= b >> 2 ? [a, b] : [b, a];
  return RANKS[hi >> 2] + SUITS[hi & 3] + RANKS[lo >> 2] + SUITS[lo & 3];
}
/** The kind of hand two cards are: "AhKd" is AKo, "9s8s" is 98s, "7c7d" is 77. */
export function handClass(cards: string): string {
  const [r1, s1, r2, s2] = [cards[0], cards[1], cards[2], cards[3]];
  const [hi, lo] = RANKS.indexOf(r1) >= RANKS.indexOf(r2) ? [r1, r2] : [r2, r1];
  return hi === lo ? hi + lo : hi + lo + (s1 === s2 ? "s" : "o");
}
/** The hand's place in the chart's list of 169 kinds of hand (-1 if the chart has no such hand). */
export const classOf = (chart: Preflop, cards: string) => chart.classes.indexOf(handClass(cards));
/** The other player's play at a decision: drawn from how often the chart makes each play with all the hands it has there. */
export function villainPlay(node: PreNode, roll: number): number {
  const total = node.freqs.reduce((a, x) => a + Math.max(0, x), 0); let at = roll * total;
  for (let i = 0; i < node.freqs.length; i++) { at -= Math.max(0, node.freqs[i]); if (at <= 0) return i; }
  return node.freqs.length - 1;
}
/** What a play is called in the story of the hand: "raises to 3", "goes all-in". */
export const playWords = (action: string) => (action === "All-in" ? "goes all-in" : /^(Raise|Re-raise) to/.test(action) ? action.replace(/^Raise to/, "raises to").replace(/^Re-raise to/, "re-raises to") : action.toLowerCase() + "s");
