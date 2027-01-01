// "What does the other player hold here?": after the plays of a hand have run to a decision, the other player's range
// at that point is painted from memory on the 13 by 13 chart, in three steps (has it, sometimes, does not), and set
// against what the solve says is left of each hand. These are the parts with no screen in them.

/** How much of a hand is left, as the drill asks for it. */
export type Level = 0 | 1 | 2;
export const LEVEL_NAME = ["Does not have it", "Sometimes", "Has it"] as const;
/** under a tenth of the hand left is "does not"; two thirds or more is "has it" */
export const SOME_FROM = 0.1, HAS_FROM = 2 / 3;
export const levelOf = (share: number): Level => (share >= HAS_FROM ? 2 : share >= SOME_FROM ? 1 : 0);

export interface CellLike { full?: number; reach?: number; weight: number }
/** How much of each of the 169 kinds of hand a player still holds, 0 to 1. Two players: the combinations still in
 *  the range out of those the board leaves possible. Where only a weight is known (three players), each hand is set
 *  against the most-held hand, so the picture is right and the scale is "as much as their likeliest hand". */
export function sharesOf(grid: CellLike[]): { shares: number[]; relative: boolean } {
  const exact = grid.some((c) => (c.reach ?? 0) > 0);
  if (exact) return { shares: grid.map((c) => ((c.full ?? 0) > 0 ? Math.min(1, Math.max(0, (c.reach ?? 0) / (c.full as number))) : 0)), relative: false };
  const per = grid.map((c) => ((c.full ?? 0) > 0 ? Math.max(0, c.weight) / (c.full as number) : 0)); const top = Math.max(0, ...per);
  return { shares: per.map((x) => (top > 0 ? x / top : 0)), relative: true };
}

export interface GuessCell {
  /** part of the painting: a hand the player started the spot with and the board still allows */
  asked: boolean;
  /** how much of it was held when the spot began, and how much is held now (0 to 1) */
  start: number; now: number;
  /** card combinations the board leaves possible */
  combos: number;
}
/** The squares to paint: those the player started with at least a twentieth of. `full`: combinations possible per square. */
export function guessCells(start: number[], now: number[], full: number[]): GuessCell[] {
  return start.map((s, i) => ({ asked: (full[i] ?? 0) > 0 && s >= 0.05, start: s, now: now[i] ?? 0, combos: full[i] ?? 0 }));
}
/** How much the range has changed since the spot began, 0 to 1: the share of the starting combinations that have
 *  gone. A range that has hardly moved is not worth painting. */
export function moved(cells: GuessCell[]): number {
  let before = 0, gone = 0;
  for (const c of cells) if (c.asked) { before += c.start * c.combos; gone += Math.max(0, c.start - c.now) * c.combos; }
  return before > 0 ? gone / before : 0;
}

export interface GuessMiss { cell: number; painted: Level; is: Level; now: number; weight: number }
export interface GuessScore {
  squares: number; right: number; near: number; wrong: number;
  /** the share of the starting range placed right, a near miss counting half (each square by its combinations) */
  pct: number;
  /** each square: "right", "near" (one step out), "wrong" (has it painted for does not, or the reverse) or "" */
  marks: ("right" | "near" | "wrong" | "")[];
  /** the squares that are out, the heaviest first */
  misses: GuessMiss[];
}
/** `painted`: a level for each of the 169 squares (-1: left blank, which counts as "does not"). */
export function scoreGuess(cells: GuessCell[], painted: number[]): GuessScore {
  const s: GuessScore = { squares: 0, right: 0, near: 0, wrong: 0, pct: 0, marks: [], misses: [] };
  let total = 0, got = 0;
  cells.forEach((c, i) => {
    if (!c.asked) { s.marks.push(""); return; }
    const w = c.combos * c.start; total += w; s.squares++;
    const p = (painted[i] >= 0 ? painted[i] : 0) as Level; const is = levelOf(c.now); const d = Math.abs(p - is);
    if (d === 0) { s.right++; got += w; s.marks.push("right"); return; }
    if (d === 1) { s.near++; got += w / 2; s.marks.push("near"); } else { s.wrong++; s.marks.push("wrong"); }
    s.misses.push({ cell: i, painted: p, is, now: c.now, weight: w * d });
  });
  s.pct = total > 0 ? got / total : 0;
  s.misses.sort((a, b) => b.weight - a.weight);
  return s;
}
