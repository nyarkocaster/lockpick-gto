// Finding rules. Typed words are turned into the term ids of vocab.ts, then every rule is scored on how well where it
// applies fits what was asked. No model and no network: a phrase list, a tree of terms and arithmetic.
//
// The same scoring answers "related rules" on a solve: there the terms come from the spot itself (spot.ts), not from words.
import { TERMS, facetOf, kinship, labelOf, upFrom, type FacetId } from "./vocab";
import type { Rule } from "./rule";

export interface Asked {
  /** the terms understood, with the words that gave them */ terms: { id: string; from: string }[];
  /** words that matched nothing and are searched as plain text */ loose: string[];
}

const WORD = /[a-z0-9%/+']+/g;
const norm = (s: string) => s.toLowerCase().replace(/[’`]/g, "'").replace(/-/g, " ").replace(/[^a-z0-9%/+'| ]+/g, " ").replace(/\s+/g, " ").trim();
/** words that carry no meaning for search */
const EMPTY = new Set("a an the and or of for on in at to with by is are was be been it this that these those my i we you your our me do does did how what when where why should would could can will not no as so if then than there here from into after before during while again very really just also against vs versus them their they he she his her its card cards size sized more less too much often keep keeps who whom which some any all every thing things way one get gets got go goes going have has had am come comes came time times fall falls".split(" "));
/** words that say whose action comes next */
const THEM = new Set(["opponent", "opponents", "villain", "villains", "they", "he", "she", "pool", "population", "player", "players", "someone", "somebody", "guy", "guys", "people", "person", "someone", "fish", "rec", "reg", "station", "nit", "maniac"]);
const ME = new Set(["i", "we", "hero", "my", "me", "our"]);
/** a light stem, so "donking", "donks" and "donked" find "donk" when the phrase list has only one of them */
function stem(w: string): string {
  if (w.length <= 3) return w;
  let x = w.replace(/(ing|ed)$/, "");
  if (x !== w) { if (/([bdgmnprt])\1$/.test(x)) x = x.slice(0, -1); } // "betting" -> "bet"; "bluffing" keeps its ff
  else x = w.replace(/(es|s)$/, "");
  if (x.length < 3) return w;
  return x.replace(/e$/, "");
}
/** a play said of the other player is the thing you face */
const FACED: Record<string, string> = { "play:bet": "facing:bet", "play:cbet": "facing:cbet", "play:barrel": "facing:barrel", "play:lead": "facing:lead", "play:probe": "facing:probe", "play:raise": "facing:raise", "play:checkraise": "facing:checkraise", "play:bluffraise": "facing:raise", "play:shove": "facing:allin", "play:check": "facing:check", "play:overbet": "facing:bet" };
/** words after which the talk is no longer about the other player's action */
const TURNS_BACK = new Set(["should", "so", "then", "how", "what", "can", "do", "does", "when", "if"]);

interface Entry { words: string[]; id: string }
let table: Entry[] | null = null;
function phrases(): Entry[] {
  if (table) return table;
  const out: Entry[] = [];
  for (const t of TERMS) {
    const own = norm(t.label.replace(/\(.*?\)/g, ""));
    for (const p of new Set([own, ...(t.phrases ?? []).map(norm)])) { const words = p.split(" ").filter(Boolean); if (words.length) out.push({ words, id: t.id }); }
  }
  // longest phrases first, so "check raise" is found before "check" and "raise"
  out.sort((a, b) => b.words.length - a.words.length);
  return (table = out);
}

/** Turns typed words into terms. Reads left to right, longest phrase first. A play said of the other player ("opponent
 *  donked", "they check-raise") becomes what you face; said of yourself, or of nobody, it stays the play. */
export function understand(text: string): Asked {
  // a clause mark ends "they ..."; it is kept as a word of its own so the reader below can see it
  const words = norm(text.replace(/[,.;:?!]+/g, " | ")).replace(/ ?\| ?/g, " | ").match(/\||[a-z0-9%/+']+/g) ?? [];
  const terms: { id: string; from: string }[] = []; const loose: string[] = [];
  let actor: "them" | "me" | "" = "";
  const ph = phrases();
  for (let i = 0; i < words.length; ) {
    const w = words[i];
    if (w === "|") { actor = ""; i++; continue; }
    if (ME.has(w)) actor = "me"; else if (THEM.has(w)) actor = "them"; else if (TURNS_BACK.has(w)) actor = "";
    // every phrase that starts here, longest first; all terms of the longest length are kept (a word can mean two things)
    let took = 0; const found: string[] = [];
    for (const e of ph) {
      if (took && e.words.length < took) break;
      if (i + e.words.length > words.length) continue;
      let hit = true;
      for (let k = 0; k < e.words.length; k++) { const a = words[i + k], b = e.words[k]; if (a !== b && !(stem(a) === stem(b) && stem(a).length >= 3)) { hit = false; break; } }
      if (hit) { took = e.words.length; found.push(e.id); }
    }
    if (!took) { if (!EMPTY.has(w) && !THEM.has(w) && !ME.has(w) && w.length > 1) loose.push(w); i++; continue; }
    const from = words.slice(i, i + took).join(" ");
    // one word, two readings: keep the one that fits who is acting
    let keep = found;
    const has = (f: FacetId) => found.some((id) => facetOf(id) === f);
    if (has("facing") && has("play") && actor) keep = found.filter((id) => facetOf(id) !== (actor === "them" ? "play" : "facing"));
    if (has("tendency") && has("play") && actor === "them") keep = keep.filter((id) => facetOf(id) !== "play");
    // "they keep barrelling", "he jams": a play with no "facing" twin in the phrase list, said of the other player
    if (actor === "them" && !keep.some((id) => facetOf(id) === "facing")) keep = keep.map((id) => FACED[id] ?? id);
    if (actor === "them" && keep.some((id) => facetOf(id) === "size") && !keep.some((id) => facetOf(id) === "facing") && words.slice(i, i + took).some((x) => stem(x) === "bet")) keep = [...keep, "facing:bet"];
    // a phrase that names a street ("paired river") also says which street it is; how an earlier street went does not
    if (!keep.some((id) => facetOf(id) === "line" || facetOf(id) === "street")) for (const st of ["flop", "turn", "river"]) if (words.slice(i, i + took).some((x) => stem(x) === st)) keep = [...keep, `street:${st}`];
    for (const id of new Set(keep)) if (!terms.some((x) => x.id === id)) terms.push({ id, from });
    i += took;
  }
  return { terms, loose };
}

export interface Hit {
  rule: Rule; score: number;
  /** why it was found: the terms that fitted, in the rule's own words */ because: string[];
  /** terms asked for that the rule says nothing about */ silent: string[];
}

/** every term a rule is filed under, by facet: where it applies, what it is about, and its bubbles' opponents and habits */
function filed(r: Rule): Map<string, string[]> {
  const m = new Map<string, string[]>();
  const add = (id: string) => { const f = facetOf(id); m.set(f, [...(m.get(f) ?? []), id]); };
  for (const ids of Object.values(r.where)) for (const id of ids ?? []) add(id);
  for (const id of r.about) add(id);
  for (const b of r.chain) { if (b.opponent) add(b.opponent); if (b.tendency) add(b.tendency.term); }
  return m;
}
/** facets where a mismatch means the rule is about another situation altogether */
const HARD: FacetId[] = ["players", "street", "seat", "pot"];
/** how much a fitting facet counts */
const WEIGHT: Partial<Record<FacetId, number>> = { street: 3, facing: 3, play: 2.5, card: 2.5, tendency: 2.5, opponent: 1.5, size: 1.5, line: 2, seat: 2, role: 1.5, pot: 2, players: 2, depth: 1, flop: 1.5, suits: 1, hand: 1.5, idea: 1, game: 1 };

function textScore(r: Rule, loose: string[]): number {
  if (!loose.length) return 0;
  const hay = norm([r.title, ...r.aliases, r.family, ...r.chain.map((b) => b.title + " " + b.says)].join(" ")).split(" ").map(stem);
  const set = new Set(hay); let n = 0;
  for (const w of loose) if (set.has(stem(w))) n++;
  return n / loose.length;
}

/** Scores every rule against what was asked. `strict` drops rules that are about another street, seat, pot or number of players. */
export function rank(rules: Rule[], asked: Asked, opts: { strict?: boolean; limit?: number } = {}): Hit[] {
  const strict = opts.strict ?? true; const hits: Hit[] = [];
  const byFacet = new Map<string, string[]>();
  for (const t of asked.terms) { const f = facetOf(t.id); byFacet.set(f, [...(byFacet.get(f) ?? []), t.id]); }
  for (const r of rules) {
    const has = filed(r); let score = 0, most = 0, clash = false; const because: string[] = []; const silent: string[] = [];
    for (const [f, ids] of byFacet) {
      const w = WEIGHT[f as FacetId] ?? 1; most += w;
      const mine = has.get(f);
      if (!mine?.length) { score += w * 0.25; silent.push(...ids); continue; } // the rule is general on this point
      let best = 0, bestId = "";
      for (const a of ids) for (const m of mine) { const k = kinship(a, m); if (k > best) { best = k; bestId = m; } }
      if (best > 0) { score += w * best; because.push(labelOf(bestId)); }
      else if (HARD.includes(f as FacetId)) clash = true;
      else score -= w * 0.5;
    }
    const txt = textScore(r, asked.loose);
    const total = (most ? score / most : 0) * (asked.loose.length ? 0.75 : 1) + txt * (most ? 0.25 : 1);
    if ((clash && strict) || total <= 0.05 || (!because.length && txt === 0)) continue;
    hits.push({ rule: r, score: Math.round(total * 1000) / 1000, because, silent: silent.map(labelOf) });
  }
  // at the same score, the rule on the spot comes before the narrower rules built on it
  hits.sort((a, b) => b.score - a.score || (a.rule.parent ? 1 : 0) - (b.rule.parent ? 1 : 0) || gradeRank(b.rule) - gradeRank(a.rule) || a.rule.title.localeCompare(b.rule.title));
  return opts.limit ? hits.slice(0, opts.limit) : hits;
}
const gradeRank = (r: Rule) => ({ firm: 3, fair: 2, thin: 1 })[r.grade] ?? 0;

/** Search by typed words. */
export function search(rules: Rule[], text: string, opts: { strict?: boolean; limit?: number } = {}): { asked: Asked; hits: Hit[] } {
  const asked = understand(text);
  return { asked, hits: rank(rules, asked, opts) };
}
/** Rules that bear on a spot, given its terms (from spot.ts). Only rules that fit the street and what is faced are kept. */
export function related(rules: Rule[], terms: string[], limit = 5): Hit[] {
  return rank(rules, { terms: terms.map((id) => ({ id, from: "" })), loose: [] }, { strict: true }).filter((h) => h.because.length >= 2).slice(0, limit);
}
/** every broader term too, for showing a spot's terms as a short trail ("flush completes, a nut-changing card") */
export const withParents = (ids: string[]) => [...new Set(ids.flatMap(upFrom))];
