// A record of every practice decision, kept on this computer, so that progress can be shown over days and weeks.
// One short entry a decision: when, which street, how it was graded, and what it gave up in big blinds.
import type { Grade } from "./practice";

export type DrillKind = "hand" | "kind" | "bluff" | "price" | "board" | "range";
/** what a play was: giving up, the passive play (check or call), or the aggressive one (bet or raise) */
export type Did = "fold" | "passive" | "aggressive";
export interface Entry { t: number; street: string; grade: Grade; bb: number; kind: DrillKind;
  /** hands played through a solve, from 17 Dec on: whether a bet was being faced, what was played, and what the solve's best play was */
  facing?: boolean; did?: Did; best?: Did }
const DID: Did[] = ["fold", "passive", "aggressive"];
export const didOf = (action: string): Did => (/^Fold/.test(action) ? "fold" : /^(Check|Call)/.test(action) ? "passive" : "aggressive");
const KEY = "lockpick-progress"; const CAP = 12000;
const STREETS = ["flop", "turn", "river", "preflop"]; const GRADE: Grade[] = ["best", "good", "slip", "mistake", "blunder"]; const KINDS: DrillKind[] = ["hand", "kind", "bluff", "price", "board", "range"];
type Packed = [number, number, number, number, number, number?, number?, number?];

function load(): Packed[] { try { const a = JSON.parse(localStorage.getItem(KEY) || "[]"); return Array.isArray(a) ? a : []; } catch { return []; } }
export function logDecision(e: Omit<Entry, "t"> & { t?: number }) {
  try {
    const all = load();
    all.push([Math.round((e.t ?? Date.now()) / 1000), Math.max(0, STREETS.indexOf(e.street)), GRADE.indexOf(e.grade), Math.round(Math.max(0, e.bb) * 100), KINDS.indexOf(e.kind), ...(e.did && e.best ? [e.facing ? 1 : 0, DID.indexOf(e.did), DID.indexOf(e.best)] : [])] as Packed);
    localStorage.setItem(KEY, JSON.stringify(all.length > CAP ? all.slice(all.length - CAP) : all));
  } catch { /* not kept */ }
}
export function readLog(): Entry[] {
  return load().filter((p) => Array.isArray(p) && p.length >= 5).map((p) => ({ t: p[0] * 1000, street: STREETS[p[1]] ?? "flop", grade: GRADE[p[2]] ?? "good", bb: p[3] / 100, kind: KINDS[p[4]] ?? "hand", ...(p.length >= 8 ? { facing: p[5] === 1, did: DID[p[6] as number], best: DID[p[7] as number] } : {}) }));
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

/** One habit that costs: a street, whether a bet was faced, what was played and what the solve plays instead. */
export interface Weak { key: string; street: string; facing: boolean; did: Did; best: Did; times: number; bb: number; /** decisions recorded in that situation, right or wrong */ of: number; says: string; habit: string }
const HABIT: Record<string, [string, string]> = {
  // [first to act, facing a bet]
  "fold>passive": ["", "folding where the solve calls"], "fold>aggressive": ["", "folding where the solve raises"],
  "passive>fold": ["", "calling where the solve folds"], "passive>aggressive": ["checking where the solve bets", "calling where the solve raises"],
  "aggressive>passive": ["betting where the solve checks", "raising where the solve calls"], "aggressive>fold": ["", "raising where the solve folds"],
  "aggressive>aggressive": ["betting a size the solve does not use", "raising a size the solve does not use"],
};
/** The habits that gave up most over the last `days` days, costliest first. A habit counts once it has happened three times. */
export function weakSpots(es: Entry[], days = 30, now = Date.now()): Weak[] {
  const recent = es.filter((e) => e.kind === "hand" && e.did && e.best && e.t >= now - days * 86400e3);
  const by = new Map<string, Weak>();
  for (const e of recent) {
    if (isRight(e.grade) || !e.did || !e.best) continue;
    const habit = HABIT[`${e.did}>${e.best}`]?.[e.facing ? 1 : 0]; if (!habit) continue;
    const key = `${e.street}|${e.facing ? 1 : 0}|${e.did}|${e.best}`;
    const w = by.get(key) ?? { key, street: e.street, facing: !!e.facing, did: e.did, best: e.best, times: 0, bb: 0, of: 0, says: "", habit };
    w.times += 1; w.bb += e.bb; by.set(key, w);
  }
  const out = [...by.values()].filter((w) => w.times >= 3).sort((x, y) => y.bb - x.bb);
  for (const w of out) {
    w.of = recent.filter((e) => e.street === w.street && !!e.facing === w.facing).length;
    w.says = `On the ${w.street}, ${w.facing ? "facing a bet" : "first to act or checked to"}: ${w.habit}.`;
  }
  return out;
}
/** What Practice is asked to deal: decisions on one street, facing a bet or not. Set from the Progress page. */
export interface Focus { street: string; facing: boolean }
export const focusName = (f: Focus) => `${f.street}, ${f.facing ? "facing a bet" : "no bet to face"}`;
