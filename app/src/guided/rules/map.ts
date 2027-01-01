// The spot map: every base situation of a heads-up hand after the flop, in the order the hand is played. A spot is a
// street, how each earlier street ended, and the decision being made. Rules sit on spots; a rule that leaves questions
// open has narrower rules under it, each built on the one above. Nothing here ranks spots or locks any of them.
import type { Rule, Bubble, SpotAt } from "./rule";

export type Street = SpotAt["street"];
export const STREETS: { id: Street; label: string }[] = [{ id: "flop", label: "Flop" }, { id: "turn", label: "Turn" }, { id: "river", label: "River" }];
/** The six decisions of a street. Raises stop at one re-raise. */
export const DECISIONS: { id: string; label: string; short: string }[] = [
  { id: "oop_first", label: "Out of position, first to act", short: "out of position, first to act" },
  { id: "ip_checked_to", label: "In position, checked to", short: "in position, checked to" },
  { id: "ip_facing_bet", label: "In position, facing a bet", short: "in position, facing a bet" },
  { id: "oop_facing_bet", label: "Out of position, facing a bet after checking", short: "out of position, facing a bet after checking" },
  { id: "facing_raise", label: "Facing a raise", short: "facing a raise" },
  { id: "facing_reraise", label: "Facing a re-raise", short: "facing a re-raise" },
];
/** The four ways a street ends with both players still in, so the hand goes on. */
export const ENDS: { id: string; label: string; short: string }[] = [
  { id: "checked_through", label: "Checked through", short: "checked through" },
  { id: "oop_bet_called", label: "Out of position bet, called", short: "bet, call" },
  { id: "ip_bet_called", label: "Check, in position bet, called", short: "check, bet, call" },
  { id: "raise_called", label: "A raise and a call", short: "a raise and a call" },
];
/** Kinds of pot: a switch over the whole map, in the rule library's own terms. */
export const POTS: { id: string; label: string }[] = [{ id: "pot:raised", label: "Raised" }, { id: "pot:3bet", label: "Re-raised" }, { id: "pot:limped", label: "Limped" }];

const depth = (s: Street) => STREETS.findIndex((x) => x.id === s);
export const spotKey = (a: SpotAt) => `${a.street}|${a.before.join(">")}|${a.decision}`;
/** How many spots the map holds for one kind of pot. */
export function spotCount() { const per = (s: Street) => DECISIONS.length * ENDS.length ** depth(s); return { flop: per("flop"), turn: per("turn"), river: per("river"), all: per("flop") + per("turn") + per("river") }; }
/** "Flop: check, bet, call · Turn: checked through · River: in position, checked to" */
export function spotWords(a: SpotAt): string {
  const parts = a.before.map((e, i) => `${STREETS[i].label}: ${ENDS.find((x) => x.id === e)?.short ?? e}`);
  parts.push(`${STREETS[depth(a.street)].label}: ${DECISIONS.find((d) => d.id === a.decision)?.short ?? a.decision}`);
  return parts.join(" · ");
}
const inPot = (r: Rule, pot: string) => { const p = r.where.pot; return !p || !p.length || p.includes(pot); };
/** The rules that sit on a spot themselves (not the narrower rules under them), for one kind of pot. */
export function rulesAt(rules: Rule[], at: SpotAt, pot: string): Rule[] { const k = spotKey(at); return rules.filter((r) => r.at && !r.parent && spotKey(r.at) === k && inPot(r, pot)); }
/** Whether any rule lies on a later street down this way: the earlier streets ended as `before` says. */
export function ruleBeyond(rules: Rule[], before: string[], pot: string): boolean {
  return rules.some((r) => r.at && !r.parent && inPot(r, pot) && r.at.before.length >= before.length && before.every((e, i) => r.at!.before[i] === e));
}
/** Every base rule of a kind of pot, in the order the hand is played. */
export function rulesInOrder(rules: Rule[], pot: string): Rule[] {
  const rank = (r: Rule) => [depth(r.at!.street), ...r.at!.before.map((e) => ENDS.findIndex((x) => x.id === e)), DECISIONS.findIndex((d) => d.id === r.at!.decision)];
  const cmp = (a: number[], b: number[]) => { for (let i = 0; i < Math.max(a.length, b.length); i++) { const d = (a[i] ?? -1) - (b[i] ?? -1); if (d) return d; } return 0; };
  return rules.filter((r) => r.at && !r.parent && inPot(r, pot)).sort((a, b) => cmp(rank(a), rank(b)));
}

/** The narrower rules under a rule, grouped by the question they answer, in the order the questions first appear. */
export function childrenOf(rules: Rule[], id: string): { ask: string; rules: Rule[] }[] {
  const out: { ask: string; rules: Rule[] }[] = [];
  for (const r of rules) if (r.parent === id) { const ask = r.asks ?? "Goes deeper"; let g = out.find((x) => x.ask === ask); if (!g) out.push((g = { ask, rules: [] })); g.rules.push(r); }
  return out;
}
/** The rules above a rule, from the one on the spot down to its parent. */
export function trail(rules: Rule[], r: Rule): Rule[] {
  const out: Rule[] = []; const seen = new Set([r.id]); let p = r.parent;
  while (p && !seen.has(p)) { seen.add(p); const x = rules.find((y) => y.id === p); if (!x) break; out.unshift(x); p = x.parent; }
  return out;
}
export interface ChainRow {
  bubble: Bubble;
  /** the bubble of the rule on the spot that this row stands in the place of; rows added lower down have their own id */ slot: string;
  /** "own": written by this rule. "same": carried down unchanged from a rule above. */ state: "own" | "same";
  /** for an own bubble that builds on one above: what stood there */ was?: Bubble;
}
/** A rule's chart as it is shown: for a narrower rule, the chart of the rule above with this rule's bubbles in place. */
export function viewChain(rules: Rule[], r: Rule): ChainRow[] {
  const parent = r.parent ? rules.find((x) => x.id === r.parent) : undefined;
  if (!parent) return r.chain.map((b) => ({ bubble: b, slot: b.id, state: "own" as const }));
  const rows: ChainRow[] = viewChain(rules, parent).map((x) => ({ bubble: x.bubble, slot: x.slot, state: "same" as const }));
  const byParentId = (id: string) => rows.findIndex((x) => x.bubble.id === id || x.slot === id);
  for (const b of r.chain) {
    const i = b.over ? byParentId(b.over) : -1;
    if (i >= 0) rows[i] = { bubble: b, slot: rows[i].slot, state: "own", was: rows[i].bubble };
    else rows.push({ bubble: b, slot: b.id, state: "own" });
  }
  return rows;
}
/** What is wrong with how the rules hang together, in words; empty when sound. Run with `problems` on every rule. */
export function libraryProblems(rules: Rule[]): string[] {
  const out: string[] = []; const ids = new Set<string>();
  for (const r of rules) { if (ids.has(r.id)) out.push(`rule id used twice: ${r.id}`); ids.add(r.id); }
  for (const r of rules) {
    if (r.at) {
      if (!DECISIONS.some((d) => d.id === r.at!.decision)) out.push(`${r.id}: unknown decision ${r.at.decision}`);
      if (r.at.before.length !== depth(r.at.street)) out.push(`${r.id}: ${r.at.street} needs ${depth(r.at.street)} earlier streets, has ${r.at.before.length}`);
      for (const e of r.at.before) if (!ENDS.some((x) => x.id === e)) out.push(`${r.id}: unknown way for a street to end: ${e}`);
    }
    if (!r.parent) { if (r.asks) out.push(`${r.id}: answers a question but is built on no rule`); continue; }
    const p = rules.find((x) => x.id === r.parent);
    if (!p) { out.push(`${r.id}: built on ${r.parent}, which is not there`); continue; }
    if (!r.asks) out.push(`${r.id}: does not say which question of ${p.id} it answers`);
    if (trail(rules, r)[0]?.parent) out.push(`${r.id}: the rules above it go round in a circle`);
    if (p.at && (!r.at || spotKey(r.at) !== spotKey(p.at))) out.push(`${r.id}: sits on another spot than the rule it is built on`);
    const above = viewChain(rules, p);
    for (const b of r.chain) if (b.over && !above.some((x) => x.bubble.id === b.over || x.slot === b.over)) out.push(`${r.id}: bubble ${b.id} builds on ${b.over}, which the rule above does not have`);
  }
  return out;
}
