// A spot for each day, picked from the packs installed on this computer. Nothing is fetched: the date picks the flop,
// so the same day gives the same spot until the packs change, and two people with the same packs get the same one.
export interface DayPick { pack: string; file: string }
/** The local date as 2027-01-01. */
export const dayKey = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
/** A steady number from text (FNV-1a), so a date always lands on the same flop. */
export function hashText(s: string): number { let h = 0x811c9dc5; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return h >>> 0; }
/** The flop for a day. `extra` counts the "another one" presses, each giving a further flop for the same day. */
export function pickOfDay<P extends { id: string; found: boolean; flops: { file: string }[] }>(packs: P[], day: string, extra = 0): { pack: P; flop: P["flops"][number]; of: number } | null {
  const all = packs.filter((p) => p.found).sort((a, b) => a.id.localeCompare(b.id)).flatMap((p) => [...p.flops].sort((a, b) => a.file.localeCompare(b.file)).map((f) => ({ pack: p, flop: f })));
  if (!all.length) return null;
  const at = hashText(`${day}#${extra}`) % all.length;
  return { ...all[at], of: all.length };
}
const KEY = "lockpick.spotOfDay";
/** The days a spot of the day was opened, newest last (kept on this computer, at most a year). */
export function daysDone(): string[] { try { const v = JSON.parse(localStorage.getItem(KEY) ?? "[]"); return Array.isArray(v) ? v.filter((x) => typeof x === "string") : []; } catch { return []; } }
export function markDone(day = dayKey()) { try { const d = daysDone(); if (!d.includes(day)) localStorage.setItem(KEY, JSON.stringify([...d, day].slice(-366))); } catch { /* the record is a convenience */ } }
/** Days in a row up to and including `day` (or up to yesterday, when today is not done yet). */
export function streak(done: string[], day = dayKey()): number {
  const set = new Set(done); const d = new Date(`${day}T12:00:00`); let n = 0;
  if (!set.has(day)) d.setDate(d.getDate() - 1);
  while (set.has(dayKey(d))) { n++; d.setDate(d.getDate() - 1); }
  return n;
}
