// What each result tab was solved from, kept so that two results can be compared by their setup: "Why they differ"
// says which things were set up differently. Held in memory only; a result opened from a library file has none.
const kept = new Map<number, Record<string, unknown>>();
export function noteSpec(slot: number, spec: object) { kept.set(slot, JSON.parse(JSON.stringify(spec))); }
export const specOf = (slot: number) => kept.get(slot) ?? null;

/** A part of a setup that can differ between two solves, as the explanation names it. */
export interface SetupPart { id: "board" | "ranges" | "money" | "sizes" | "rake" | "prize" | "dead" | "lock" | "start"; word: string }
export const PART_WORD: Record<SetupPart["id"], string> = {
  board: "the board", ranges: "the starting ranges", money: "the money (pot and stacks)", sizes: "the bet sizes on offer", rake: "the rake",
  prize: "the prize money", dead: "the hands folded before the flop", lock: "a lock on how a player plays",
  start: "the street the solve starts on (the play before this point is in only one of them)",
};
const GROUPS: [SetupPart["id"], string[]][] = [
  ["ranges", ["oop_range", "ip_range", "ranges"]],
  ["money", ["pot", "stack", "stacks"]],
  ["sizes", ["oop_flop_bet", "ip_flop_bet", "turn_bet", "river_bet", "raise", "turn_lead", "river_lead", "allin_threshold", "min_bet", "tree_edits",
    "flop_bet_sizes", "flop_max_raises", "turn_bet_sizes", "turn_max_raises", "bet_sizes", "raise_sizes", "max_raises", "allin_spr", "removed_lines", "added_sizes"]],
  ["rake", ["rake_pct", "rake_cap", "rake_rate"]],
  ["prize", ["icm", "icm_payouts", "icm_others", "icm_bounties", "icm_bounty_paid_pct", "icm_bounty_added_pct"]],
  ["dead", ["folded_ranges"]],
];
// nothing, an empty list, an empty text and zero all mean "not set"; texts are compared without their spaces
const norm = (x: unknown): string => {
  if (x === null || x === undefined || x === "" || x === 0 || x === false) return "";
  if (typeof x === "string") return x.replace(/\s+/g, "");
  if (Array.isArray(x)) return x.length ? "[" + x.map(norm).join("|") + "]" : "";
  if (typeof x === "object") return "{" + Object.keys(x as object).sort().map((k) => k + ":" + norm((x as Record<string, unknown>)[k])).join(",") + "}";
  return typeof x === "number" ? String(Math.round(x * 1e6) / 1e6) : String(x);
};
/** The settings that make up one part of a setup. */
export const partKeys = (id: string): string[] => (id === "board" ? ["board"] : GROUPS.find(([g]) => g === id)?.[1] ?? []);
/** Whether two setups start from different boards. */
export const boardsDiffer = (a: Record<string, unknown>, b: Record<string, unknown>) => norm(a.board) !== norm(b.board);
/** One setup with one part of it taken from another: the spot to solve to see what that part does alone. */
export function withPart(mine: Record<string, unknown>, other: Record<string, unknown>, id: string): Record<string, unknown> {
  const out: Record<string, unknown> = { ...mine };
  for (const k of partKeys(id)) { if (k in other) out[k] = other[k]; else delete out[k]; }
  return out;
}
/** The parts of two setups that differ, the board left out (the decision's own board says that better). */
export function setupParts(a: Record<string, unknown>, b: Record<string, unknown>): SetupPart[] {
  return GROUPS.filter(([, keys]) => keys.some((k) => norm(a[k]) !== norm(b[k]))).map(([id]) => ({ id, word: PART_WORD[id] }));
}
