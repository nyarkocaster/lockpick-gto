// A rule of the library: one chain of bubbles from a balanced rule of thumb, through the reason it holds and what a
// kind of opponent does differently, to the play that follows. Every bubble makes one claim, carries the figures that
// back it, and points at solves that show it. Rules are data (JSON); nothing here solves anything.
//
// Kept sound for a library of hundreds:
//   - `v` is the layout's version. A reader skips fields it does not know and loads older versions.
//   - `id` is fixed for ever; `revision` counts rewrites of the same rule; `replaces` names rules it took the place of.
//   - where a rule applies is said in term ids of vocab.ts, never in words, so rewording a rule never breaks search.
//   - figures say what they were measured on (`sample`), so a rule made from 50 flops is told from one made from 1,755.

export const RULE_VERSION = 1;

/** Where a rule applies: per facet, the terms it covers (any one of them). A facet left out means "any". */
export type Where = Partial<Record<string, string[]>>;

export interface Figure {
  /** what is measured, in plain words: "Weak hands that bet" */ label: string;
  value: number;
  /** "pct" 0 to 100, "bb" big blinds, "bb100" big blinds per 100 hands, "pot" share of the pot in percent, "x" a plain number */ unit: "pct" | "bb" | "bb100" | "pot" | "x";
  /** the same measure in balanced play, when this figure is a departure from it */ balanced?: number;
  /** spread over the sample: the value in the lowest and highest tenth of spots */ low?: number; high?: number;
  /** share of the sample's spots in which the figure points the same way as the average, 0 to 1 */ holds?: number;
}

export interface Showing {
  /** a solve that shows the bubble's claim. `pack` and `file` name a library file; `board` the cards; `path` the decision. */
  pack?: string; file?: string; board: string; path: string;
  /** the habit to solve it with, as in data.ts LEAKS, and its strength; left out for a balanced solve */ habit?: { id: string; strength: number; street: string };
  /** one line on what to look at there */ look: string;
}

export type BubbleKind = "balanced" | "reason" | "tendency" | "exploit" | "risk";

export interface Source {
  /** "measured": from the library's own solves. "assumed": a what-if. "cited": a public source, linked and not copied.
   *  "your_hands": counted from the user's own hand histories on this computer. */
  kind: "measured" | "assumed" | "cited" | "your_hands";
  note?: string; link?: string; title?: string;
}

export interface Bubble {
  /** unique inside the rule */ id: string;
  kind: BubbleKind;
  /** a few words for the bubble itself */ title: string;
  /** one or two plain sentences: the claim */ says: string;
  /** the bubbles this one follows from (the arrows of the chart) */ from: string[];
  figures: Figure[];
  /** for a tendency or an exploit: who it is about (an "opponent:" term) */ opponent?: string;
  /** for a tendency: which habit (a "tendency:" term) and how strong it was taken to be */ tendency?: { term: string; strength: number; street: string };
  source: Source;
  showings: Showing[];
  /** in a narrower rule: the bubble of the rule above that this one builds on (its id there). Shown in its place. */ over?: string;
}

/** Where a rule sits on the spot map (map.ts): the street, how each earlier street ended, and the decision. */
export interface SpotAt { street: "flop" | "turn" | "river"; before: string[]; decision: string }
/** A question a rule leaves open that has no narrower rule yet, and why: not solved, or too few flops to say. */
export interface OpenQuestion { ask: string; note: string; state: "not_solved" | "thin" }

export interface Sample {
  /** what was solved: "20 bb heads-up, small blind raises, big blind calls" */ spot: string;
  flops: number; decisions: number;
  /** percent of the pot the solves were taken to */ accuracy: number;
  /** what was left out, in plain words; shown with the rule */ limits: string[];
  made: string; engine: string;
}

export interface Rule {
  v: number; id: string; revision: number; replaces?: string[];
  /** the rule in a line, as a heading */ title: string;
  /** other ways to say it; searched, never shown as the title */ aliases: string[];
  /** rules that belong together share a family ("river bluffing in position") */ family: string;
  where: Where;
  /** what it is about beyond where it applies: plays, hands, ideas, tendencies, opponents */ about: string[];
  chain: Bubble[];
  links: { to: string; kind: "broader" | "narrower" | "same_spot" | "opposite" | "see_also" }[];
  sample: Sample;
  /** how far to trust it: "firm" (large sample, holds in nine spots of ten), "fair", "thin" */ grade: "firm" | "fair" | "thin";
  /** its place on the spot map. A narrower rule carries the place of the rule it is built on. */ at?: SpotAt;
  /** a narrower rule: the rule it is built on, and the question of that rule it answers ("What size?") */ parent?: string; asks?: string;
  /** questions it leaves open that no narrower rule answers yet */ open?: OpenQuestion[];
  /** splits of the solves that were tried and changed too little to earn a rule of their own, in words */ tried?: string[];
}

/** What is wrong with a rule's data, in words; empty when it is sound. Run on every rule before it ships. */
export function problems(r: Rule, knownTerm: (id: string) => boolean): string[] {
  const out: string[] = [];
  if (!r.id || /\s/.test(r.id)) out.push("id is missing or has spaces");
  if (!r.title.trim()) out.push("no title");
  if (!r.chain.length) out.push("no bubbles");
  const ids = new Set<string>();
  for (const b of r.chain) {
    if (ids.has(b.id)) out.push(`bubble id used twice: ${b.id}`);
    ids.add(b.id);
    if (!b.says.trim()) out.push(`bubble ${b.id} makes no claim`);
    if (b.kind !== "tendency" && b.source.kind !== "measured" && !b.figures.length) out.push(`bubble ${b.id} has neither figures nor a measured source`);
    if (b.kind === "tendency" && !b.tendency) out.push(`tendency bubble ${b.id} names no habit`);
    if ((b.kind === "exploit" || b.kind === "balanced") && !b.showings.length) out.push(`bubble ${b.id} points at no solve`);
    for (const f of b.figures) if (!Number.isFinite(f.value)) out.push(`bubble ${b.id}: "${f.label}" is not a number`);
  }
  for (const b of r.chain) for (const f of b.from) if (!ids.has(f)) out.push(`bubble ${b.id} follows from ${f}, which is not there`);
  if (!r.chain.some((b) => b.kind === "balanced")) out.push("no balanced bubble to start from");
  for (const b of r.chain) if (b.kind !== "balanced" && !b.from.length) out.push(`bubble ${b.id} hangs loose (follows from nothing)`);
  const all = [...Object.values(r.where).flatMap((x) => x ?? []), ...r.about, ...r.chain.flatMap((b) => [b.opponent, b.tendency?.term].filter((x): x is string => !!x))];
  for (const id of all) if (!knownTerm(id)) out.push(`unknown term: ${id}`);
  for (const [fac, terms] of Object.entries(r.where)) for (const id of terms ?? []) if (!id.startsWith(fac + ":")) out.push(`term ${id} filed under ${fac}`);
  return out;
}
