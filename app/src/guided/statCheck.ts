// The loaded hands' own player set beside a reference: for each figure in the session statistics, whether the count
// is clearly above or below it, in line, or too small to say. Heads-up, the reference is read off the solved preflop
// charts shipped with the app (both seats, averaged). At larger tables there is no solve to read, so the reference is
// a rule of thumb, and is labelled as one. Nothing here is a solve of the player's own hands.
import type { Preflop } from "./api3";
import { sessionStats, type Count, type PlayerStats } from "./handStats";
import { likelyRange } from "./pool";

export type TableKind = "hu" | "short" | "six" | "full";
export type CheckKey = "vpip" | "pfr" | "threeBet" | "foldTo3" | "sawFlop" | "cbet" | "foldToCbet" | "showdown";
export const CHECK_KEYS: CheckKey[] = ["vpip", "pfr", "threeBet", "foldTo3", "sawFlop", "cbet", "foldToCbet", "showdown"];
export interface Band { lo: number; hi: number }
export type Bands = Partial<Record<CheckKey, Band>>;

export const kindOf = (players: number): TableKind => (players <= 2 ? "hu" : players <= 4 ? "short" : players <= 6 ? "six" : "full");
export const KIND_LABEL: Record<TableKind, string> = { hu: "heads-up", short: "three- and four-handed", six: "five- and six-handed", full: "seven-handed and larger" };

/** Rules of thumb for larger tables: ranges widely quoted for players who win at raked cash games. Not from a solve,
 *  and a player outside one is not thereby wrong: table, stakes and rake all move them. */
export const THUMB: Record<"six" | "full", Bands> = {
  six: { vpip: { lo: 0.19, hi: 0.27 }, pfr: { lo: 0.15, hi: 0.23 }, threeBet: { lo: 0.06, hi: 0.11 }, foldTo3: { lo: 0.45, hi: 0.62 }, cbet: { lo: 0.5, hi: 0.72 }, foldToCbet: { lo: 0.35, hi: 0.52 }, showdown: { lo: 0.24, hi: 0.31 } },
  full: { vpip: { lo: 0.13, hi: 0.21 }, pfr: { lo: 0.1, hi: 0.17 }, threeBet: { lo: 0.04, hi: 0.08 }, foldTo3: { lo: 0.5, hi: 0.68 }, cbet: { lo: 0.5, hi: 0.72 }, foldToCbet: { lo: 0.38, hi: 0.55 }, showdown: { lo: 0.23, hi: 0.3 } },
};

/** What balanced heads-up play does before the flop, read off one solved chart and averaged over the two seats, in
 *  the same terms the session statistics count: a limp or a call is "played the hand", an all-in is a raise. */
export function chartFigures(chart: Preflop): Record<"vpip" | "pfr" | "threeBet" | "foldTo3" | "sawFlop", number> {
  const per = { vpip: [0, 0], pfr: [0, 0], saw: [0, 0] }; const three: Count = [0, 0], fold3: Count = [0, 0];
  const walk = (id: number, reach: number, raises: number, first: number, last: number, vp: [boolean, boolean], pf: [boolean, boolean]) => {
    const node = chart.nodes[id]; if (!node || reach <= 0) return;
    const seat = node.player === "Small blind" ? 0 : 1;
    const can3 = raises === 1 && seat !== first, canFold3 = raises === 2 && seat === first && last !== seat;
    if (can3) three[1] += reach; if (canFold3) fold3[1] += reach;
    node.actions.forEach((name, i) => {
      const r = reach * (node.freqs[i] ?? 0); if (r <= 0) return;
      const fold = name === "Fold", raise = /^(Raise|Re-raise) to|^All-in/.test(name), puts = raise || name === "Limp" || name === "Call";
      if (can3 && raise) three[0] += r; if (canFold3 && fold) fold3[0] += r;
      const v: [boolean, boolean] = [vp[0], vp[1]], p: [boolean, boolean] = [pf[0], pf[1]];
      if (puts) v[seat] = true; if (raise) p[seat] = true;
      const next = node.next[i];
      if (next >= 0) return walk(next, r, raises + (raise ? 1 : 0), raise && raises === 0 ? seat : first, raise ? seat : last, v, p);
      for (const s of [0, 1]) { if (v[s]) per.vpip[s] += r; if (p[s]) per.pfr[s] += r; if (!fold) per.saw[s] += r; }
    });
  };
  walk(0, 1, 0, -1, -1, [false, false], [false, false]);
  const both = (x: number[]) => (x[0] + x[1]) / 2;
  return { vpip: both(per.vpip), pfr: both(per.pfr), sawFlop: both(per.saw), threeBet: three[1] ? three[0] / three[1] : 0, foldTo3: fold3[1] ? fold3[0] / fold3[1] : 0 };
}

/** The lowest and highest of each figure over a set of charts (one chart gives a point). */
export function huBands(charts: Preflop[]): Bands {
  const out: Bands = {};
  for (const c of charts) {
    const f = chartFigures(c);
    for (const k of Object.keys(f) as (keyof typeof f)[]) { const b = out[k]; out[k] = b ? { lo: Math.min(b.lo, f[k]), hi: Math.max(b.hi, f[k]) } : { lo: f[k], hi: f[k] }; }
  }
  return out;
}

export type CheckVerdict = "none" | "few" | "below" | "above" | "in" | "unclear" | "noref";
export interface CheckRow {
  key: CheckKey; name: string; short: string;
  made: number; chances: number; share: number; low: number; high: number;
  band: Band | null; verdict: CheckVerdict; text: string;
}
export interface StatCheck {
  /** nobody was dealt cards face up in these hands, so there is no player to check */
  hero: string | null;
  kind: TableKind;
  /** hands at tables of that kind, out of all hands read */
  hands: number; allHands: number;
  rows: CheckRow[];
}
/** Fewer chances than this and no verdict is given. */
export const CHECK_FEW = 20;

const NAMES: Record<CheckKey, [string, string]> = {
  vpip: ["Played the hand", "VPIP"], pfr: ["Raised before the flop", "PFR"], threeBet: ["Re-raised a raise", "3-bet"], foldTo3: ["Folded to a re-raise", "fold to 3-bet"],
  sawFlop: ["Saw the flop", ""], cbet: ["Bet the flop after raising", "c-bet"], foldToCbet: ["Folded to that bet", "fold to c-bet"], showdown: ["Went to showdown", "WTSD"],
};
/** What a clear gap usually means: [above the reference, below it]. */
const MEANS: Record<CheckKey, [string, string]> = {
  vpip: ["More hands are played than the reference plays. The extra ones are the weakest hands in the range, and those lose the most after the flop.", "Fewer hands are played than the reference plays: hands that show a profit are being folded."],
  pfr: ["More hands are raised than the reference raises.", "Fewer hands are raised than the reference raises. If “Played the hand” is in line, the gap is hands called or limped where the reference raises."],
  threeBet: ["Raises are re-raised more often than the reference does.", "Raises are re-raised less often than the reference does, which lets opponents open more hands cheaply."],
  foldTo3: ["Re-raises are folded to more often than the reference folds. An opponent who notices can re-raise with weak hands and profit.", "Re-raises are folded to less often than the reference folds: weak opens are being carried into large pots."],
  sawFlop: ["More flops are seen than the reference sees.", "Fewer flops are seen than the reference sees."],
  cbet: ["The flop is bet after raising more often than the reference bets. Bets made with everything are easy to raise or call light.", "The flop is bet after raising less often than the reference bets: pots that a bet would win are being given up."],
  foldToCbet: ["Flop bets from the raiser are folded to more often than the reference folds. That makes any bet against this player profitable.", "Flop bets from the raiser are folded to less often than the reference folds: weak hands are being carried to later streets."],
  showdown: ["Showdown is reached more often than the reference: likely too many calls on the turn and river.", "Showdown is reached less often than the reference: likely too many folds on the turn and river."],
};
const pc = (x: number) => Math.round(x * 100) + "%";
export const bandText = (b: Band) => (Math.round(b.lo * 100) === Math.round(b.hi * 100) ? `about ${pc(b.lo)}` : `${pc(b.lo)} to ${pc(b.hi)}`);

/** The check for the player the hands were dealt to, on the hands at the kind of table most of them were played at.
 *  `hu`: the heads-up reference read off the charts (left out until they are loaded). */
export function statCheck(text: string, hu?: Bands): StatCheck {
  const all = sessionStats(text);
  const byKind: Record<TableKind, number> = { hu: 0, short: 0, six: 0, full: 0 };
  for (const [n, count] of Object.entries(all.tables)) byKind[kindOf(Number(n))] += count;
  const kind = (Object.keys(byKind) as TableKind[]).sort((a, b) => byKind[b] - byKind[a])[0];
  const st = sessionStats(text, (n) => kindOf(n) === kind);
  const me: PlayerStats | undefined = st.players.find((p) => p.hero);
  const bands: Bands = kind === "hu" ? hu ?? {} : kind === "short" ? {} : THUMB[kind];
  const rows = !me ? [] : CHECK_KEYS.map((key): CheckRow => {
    const [made, chances] = me[key]; const [name, short] = NAMES[key];
    const band = bands[key] ?? null; const share = chances ? made / chances : 0; const [low, high] = likelyRange(made, chances);
    const base = { key, name, short, made, chances, share, low, high, band };
    if (!chances) return { ...base, verdict: "none", text: "No chances in these hands." };
    if (!band) return { ...base, verdict: "noref", text: kind === "hu" && hu ? "No reference for this figure heads-up yet: it is decided after the flop, and the charts cover the play before it." : "No reference for this figure at this table size." };
    if (chances < CHECK_FEW) return { ...base, verdict: "few", text: `Only ${chances} chance${chances === 1 ? "" : "s"}: too few to say. The true figure could be anywhere from ${pc(low)} to ${pc(high)}.` };
    if (low > band.hi) return { ...base, verdict: "above", text: `${pc(share)} against ${bandText(band)}: above it even at the low end of what this sample allows (${pc(low)}). ${MEANS[key][0]}` };
    if (high < band.lo) return { ...base, verdict: "below", text: `${pc(share)} against ${bandText(band)}: below it even at the high end of what this sample allows (${pc(high)}). ${MEANS[key][1]}` };
    if (share >= band.lo && share <= band.hi) return { ...base, verdict: "in", text: `${pc(share)} against ${bandText(band)}: in line.` };
    return { ...base, verdict: "unclear", text: `${pc(share)} against ${bandText(band)}: outside it, but with ${chances} chances the true figure could be anywhere from ${pc(low)} to ${pc(high)}, which reaches the reference. Nothing clear yet.` };
  });
  return { hero: me?.name ?? null, kind, hands: st.hands, allHands: all.hands, rows };
}
