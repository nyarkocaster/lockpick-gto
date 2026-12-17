// A record of every practice decision, kept on this computer, so that progress can be shown over days and weeks.
// One short entry a decision: when, which street, how it was graded, and what it gave up in big blinds.
import type { Grade } from "./practice";

export type DrillKind = "hand" | "kind" | "bluff" | "price";
export interface Entry { t: number; street: string; grade: Grade; bb: number; kind: DrillKind }
const KEY = "lockpick-progress"; const CAP = 12000;
const STREETS = ["flop", "turn", "river", "preflop"]; const GRADE: Grade[] = ["best", "good", "slip", "mistake", "blunder"]; const KINDS: DrillKind[] = ["hand", "kind", "bluff", "price"];
type Packed = [number, number, number, number, number];

function load(): Packed[] { try { const a = JSON.parse(localStorage.getItem(KEY) || "[]"); return Array.isArray(a) ? a : []; } catch { return []; } }
export function logDecision(e: Omit<Entry, "t"> & { t?: number }) {
  try {
    const all = load();
    all.push([Math.round((e.t ?? Date.now()) / 1000), Math.max(0, STREETS.indexOf(e.street)), GRADE.indexOf(e.grade), Math.round(Math.max(0, e.bb) * 100), KINDS.indexOf(e.kind)]);
    localStorage.setItem(KEY, JSON.stringify(all.length > CAP ? all.slice(all.length - CAP) : all));
  } catch { /* not kept */ }
}
export function readLog(): Entry[] {
  return load().filter((p) => Array.isArray(p) && p.length >= 5).map((p) => ({ t: p[0] * 1000, street: STREETS[p[1]] ?? "flop", grade: GRADE[p[2]] ?? "good", bb: p[3] / 100, kind: KINDS[p[4]] ?? "hand" }));
}
export function clearLog() { try { localStorage.removeItem(KEY); } catch { /* nothing to clear */ } }

export const isRight = (g: Grade) => g === "best" || g === "good";
export interface Sum { n: number; right: number; bb: number; /** big blinds given up for every hundred decisions */ per100: number }
export function sum(es: Entry[]): Sum { const n = es.length, right = es.filter((e) => isRight(e.grade)).length, bb = es.reduce((t, e) => t + (isRight(e.grade) ? 0 : e.bb), 0); return { n, right, bb, per100: n ? (bb / n) * 100 : 0 }; }
const dayOf = (t: number) => { const d = new Date(t); return new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime(); };
/** The last `days` days, oldest first, each with its decisions summed (a day without practice has n = 0). */
export function byDay(es: Entry[], days: number, now = Date.now()): { day: number; label: string; sum: Sum }[] {
  const today = dayOf(now); const out: { day: number; label: string; sum: Sum }[] = [];
  for (let k = days - 1; k >= 0; k--) {
    const d = new Date(today); d.setDate(d.getDate() - k); const from = d.getTime(); const to = new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1).getTime();
    out.push({ day: from, label: `${d.getDate()}/${d.getMonth() + 1}`, sum: sum(es.filter((e) => e.t >= from && e.t < to)) });
  }
  return out;
}
