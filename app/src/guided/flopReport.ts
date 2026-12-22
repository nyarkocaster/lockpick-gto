// A report over one pack: the same spot on many flops, averaged by kind of flop. Everything is read from what the pack
// already says about each flop (how often each player bets and with which size, each range's share of the pot and its
// worth), so nothing is solved and nothing is opened. Flops count by their weight in the pack.
import type { PackFlop } from "./api";

export type GroupBy = "height" | "pairing" | "suits" | "connected";
export const GROUPS: { id: GroupBy; word: string }[] = [
  { id: "height", word: "High card" }, { id: "pairing", word: "Pairing" }, { id: "suits", word: "Suits" }, { id: "connected", word: "Connectedness" },
];
/** the kinds inside each grouping, in the order they are shown, with the words the packs use for them */
const KINDS: Record<GroupBy, { key: string; label: string; also: string[] }[]> = {
  height: [{ key: "ace", label: "Ace high", also: ["ace high"] }, { key: "kj", label: "King to jack high", also: ["king to jack high"] }, { key: "t8", label: "Ten to eight high", also: ["ten to eight high"] }, { key: "low", label: "Seven high or lower", also: ["seven high or lower", "low"] }],
  pairing: [{ key: "unpaired", label: "Unpaired", also: ["unpaired"] }, { key: "paired", label: "Paired", also: ["paired"] }, { key: "trips", label: "Three of a rank", also: ["trips", "three of a kind"] }],
  suits: [{ key: "rainbow", label: "Three suits", also: ["rainbow"] }, { key: "two", label: "Two of one suit", also: ["two-tone", "two tone"] }, { key: "one", label: "All one suit", also: ["one suit", "monotone"] }],
  connected: [{ key: "none", label: "Disconnected", also: ["disconnected"] }, { key: "some", label: "Some straight draws", also: ["some straight draws"] }, { key: "yes", label: "Connected", also: ["connected"] }, { key: "very", label: "Very connected", also: ["very connected"] }],
};
/** Which kind a flop is under one grouping; "other" when the pack used a word this program does not know. */
export function kindOf(f: PackFlop, by: GroupBy): string {
  const word = (f[by] ?? "").toLowerCase();
  return KINDS[by].find((k) => k.also.includes(word))?.key ?? "other";
}
export const kindLabel = (by: GroupBy, key: string) => KINDS[by].find((k) => k.key === key)?.label ?? "Other";

export interface Play { /** "check", "bet0.33", "allin" as the pack names it */ name: string; label: string; share: number; bet: boolean }
export interface ReportRow {
  key: string; label: string;
  /** flops in the group, and their share of the pack by weight */ flops: number; share: number;
  /** how often the first player to act bets, and the other after a check */ firstBets: number; secondBets: number;
  /** the lowest and highest of those on single flops of the group */ secondLow: number; secondHigh: number;
  firstPlays: Play[]; secondPlays: Play[];
  /** each range's share of the pot and its worth in big blinds, in the pack's seat order */ equity: [number, number]; ev: [number, number];
  /** too few flops to lean on */ thin: boolean;
}
/** "bet0.33" -> "Bet 33%", "check" -> "Check", "allin" -> "All-in" */
export function playLabel(name: string): string {
  if (name === "check") return "Check";
  if (name === "allin") return "All-in";
  const m = /^bet([\d.]+)$/.exec(name);
  return m ? `Bet ${Math.round(parseFloat(m[1]) * 100)}%` : name;
}
const sizeOf = (name: string) => (name === "check" ? -1 : name === "allin" ? 99 : parseFloat(name.replace(/^bet/, "")) || 0);

function fold(list: PackFlop[], key: string, label: string, total: number): ReportRow {
  const w = (f: PackFlop) => (f.weight > 0 ? f.weight : 1);
  const sum = list.reduce((t, f) => t + w(f), 0) || 1;
  const avg = (get: (f: PackFlop) => number) => list.reduce((t, f) => t + w(f) * get(f), 0) / sum;
  const plays = (get: (f: PackFlop) => [string, number][] | undefined): Play[] => {
    const tot = new Map<string, number>();
    for (const f of list) for (const [name, share] of get(f) ?? []) tot.set(name, (tot.get(name) ?? 0) + w(f) * share);
    return [...tot.entries()].map(([name, t]) => ({ name, label: playLabel(name), share: t / sum, bet: name !== "check" })).sort((a, b) => sizeOf(a.name) - sizeOf(b.name));
  };
  const seconds = list.map((f) => f.second_bets);
  return {
    key, label, flops: list.length, share: total ? sum / total : 0,
    firstBets: avg((f) => f.first_bets), secondBets: avg((f) => f.second_bets),
    secondLow: seconds.length ? Math.min(...seconds) : 0, secondHigh: seconds.length ? Math.max(...seconds) : 0,
    firstPlays: plays((f) => f.first_plays), secondPlays: plays((f) => f.second_plays),
    equity: [avg((f) => f.equity[0]), avg((f) => f.equity[1])], ev: [avg((f) => f.ev_bb[0]), avg((f) => f.ev_bb[1])],
    thin: list.length < THIN,
  };
}
/** a group with fewer flops than this is marked as thin */
export const THIN = 5;

/** The whole pack as one row, then one row per kind of flop that the pack holds. Only flops whose files are there count. */
export function flopReport(flops: PackFlop[], by: GroupBy): { all: ReportRow; rows: ReportRow[] } {
  const have = flops.filter((f) => f.present);
  const total = have.reduce((t, f) => t + (f.weight > 0 ? f.weight : 1), 0);
  const rows: ReportRow[] = [];
  for (const k of [...KINDS[by], { key: "other", label: "Other", also: [] }]) {
    const list = have.filter((f) => kindOf(f, by) === k.key);
    if (list.length) rows.push(fold(list, k.key, k.label, total));
  }
  return { all: fold(have, "all", "All flops", total), rows };
}

const pc = (x: number) => `${Math.round(x * 100)}%`;
/** What stands out in a report, in one or two plain sentences; empty when the groups barely differ or are all thin. */
export function reportSummary(r: { all: ReportRow; rows: ReportRow[] }, who: string, by: GroupBy): string {
  const firm = r.rows.filter((x) => !x.thin);
  if (firm.length < 2) return "";
  const hi = firm.reduce((a, b) => (b.secondBets > a.secondBets ? b : a)), lo = firm.reduce((a, b) => (b.secondBets < a.secondBets ? b : a));
  if (hi.secondBets - lo.secondBets < 0.08) return `After a check, ${who} bets about as often on every kind of flop here (${pc(lo.secondBets)} to ${pc(hi.secondBets)}): ${GROUPS.find((g) => g.id === by)!.word.toLowerCase()} does not decide it.`;
  const big = (x: ReportRow) => { const bets = x.secondPlays.filter((p) => p.bet && p.share > 0); return bets.length ? bets.reduce((a, b) => (b.share > a.share ? b : a)) : null; };
  const hb = big(hi), lb = big(lo);
  const size = hb && lb && hb.name !== lb.name ? ` The usual size also changes: ${hb.label.toLowerCase().replace("bet ", "")} of the pot on the first, ${lb.label.toLowerCase().replace("bet ", "")} on the second.` : "";
  return `After a check, ${who} bets most on ${hi.label.toLowerCase()} flops (${pc(hi.secondBets)}) and least on ${lo.label.toLowerCase()} flops (${pc(lo.secondBets)}).${size}`;
}
