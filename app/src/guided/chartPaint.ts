// Paint a chart from memory: one decision of a solved heads-up preflop chart, painted hand by hand with the play each
// kind of hand makes, then set against the chart. A painted play counts as right when the chart makes it with that
// hand at least 5% of the time, or when it gives up no more than the chart's own accuracy: the same rule as the
// hand-by-hand practice on the same charts.
import type { Preflop, PreNode } from "./api3";

export const R13 = "AKQJT98765432";
/** The name of the hand in a square of the 13 by 13 chart: pairs on the diagonal, suited above it, offsuit below. */
export const cellName = (row: number, col: number) => (row === col ? R13[row] + R13[col] : row < col ? R13[row] + R13[col] + "s" : R13[col] + R13[row] + "o");
export const combosOf = (name: string) => (name.length === 2 ? 6 : name[2] === "s" ? 4 : 12);

export interface PaintCell {
  name: string;
  /** the hand's place in the chart's list; -1 when the chart has no such hand */
  cls: number;
  /** how much of this hand the player still holds at this decision, 0 to 1 */
  held: number;
  /** how often the chart makes each play with it, and what each is worth in big blinds */
  freqs: number[]; values: number[];
  /** the play the chart makes most, and the one worth most */
  most: number; best: number;
}
/** Hands held less than this often at the decision are left out of the painting: there is too little of them to matter. */
export const HELD_MIN = 0.02;

/** The 169 squares of one decision, in chart order (row by row). */
export function paintCells(chart: Preflop, node: PreNode): PaintCell[] {
  const out: PaintCell[] = [];
  for (let row = 0; row < 13; row++) for (let col = 0; col < 13; col++) {
    const name = cellName(row, col); const cls = chart.classes.indexOf(name);
    const range = node.range as unknown as number[];
    const held = cls >= 0 ? Number(range?.[cls] ?? 0) : 0;
    const freqs = node.actions.map((_a, i) => (cls >= 0 ? Number(node.strategy[i]?.[cls] ?? 0) : 0));
    const vals = (node as unknown as { values?: number[][] }).values;
    const values = node.actions.map((_a, i) => (cls >= 0 && vals ? Number(vals[i]?.[cls] ?? 0) : 0));
    const most = freqs.indexOf(Math.max(...freqs)); const best = vals ? values.indexOf(Math.max(...values)) : most;
    out.push({ name, cls, held, freqs, values, most, best });
  }
  return out;
}
export const paintable = (c: PaintCell) => c.cls >= 0 && c.held >= HELD_MIN;

export interface PaintMiss { name: string; painted: number; should: number; loss: number; combos: number }
export interface PaintScore {
  /** squares to paint, squares painted, and squares right */
  squares: number; painted: number; right: number;
  /** squares painted with the very play the chart makes most with that hand (a stricter count than `right`) */
  main: number;
  /** the same counted in hands dealt: each square by its number of card combinations and how often it is held here */
  handsRight: number; hands: number;
  /** big blinds given up for every hundred hands dealt that reach this decision */
  per100: number;
  /** each square: "right", "wrong", "blank" (not painted) or "" (not part of the painting) */
  marks: ("right" | "wrong" | "blank" | "")[];
  /** the costliest wrong squares, the worst first */
  misses: PaintMiss[];
}
/** `painted`: the play painted on each of the 169 squares, -1 for none. `noise`: the chart's own accuracy in big blinds. */
export function scorePaint(cells: PaintCell[], painted: number[], noise: number): PaintScore {
  const s: PaintScore = { squares: 0, painted: 0, right: 0, main: 0, handsRight: 0, hands: 0, per100: 0, marks: [], misses: [] };
  let lost = 0;
  cells.forEach((c, i) => {
    if (!paintable(c)) { s.marks.push(""); return; }
    const w = combosOf(c.name) * c.held; s.squares++; s.hands += w;
    const p = painted[i] ?? -1;
    if (p < 0 || p >= c.freqs.length) {
      // a square left blank is counted as wrong, at the cost of the chart's least likely play being no better than a guess
      s.marks.push("blank"); return;
    }
    s.painted++; if (p === c.most) s.main++;
    const loss = Math.max(0, c.values[c.best] - c.values[p]);
    if (c.freqs[p] >= 0.05 || loss <= noise) { s.right++; s.handsRight += w; s.marks.push("right"); return; }
    s.marks.push("wrong"); lost += loss * w;
    s.misses.push({ name: c.name, painted: p, should: c.most, loss, combos: combosOf(c.name) });
  });
  s.per100 = s.hands > 0 ? (lost / s.hands) * 100 : 0;
  s.misses.sort((a, b) => b.loss * b.combos - a.loss * a.combos);
  return s;
}
/** The decisions of a chart worth painting: those reached at least one hand in fifty, the most common first. */
export function paintNodes(chart: Preflop): PreNode[] {
  return chart.nodes.filter((n) => n.reach >= 0.02 && n.actions.length > 1).sort((a, b) => b.reach - a.reach);
}
