// Reading a spot into the term ids of vocab.ts: the same words rules are filed under, taken from a line of play and a
// board with no judgement involved. "Related rules" on a solve is a search on these.
import { RANK_CHARS } from "../data";

export interface SpotAction { /** true for the player the rules are read for */ me: boolean; verb: "check" | "bet" | "call" | "fold" | "raise" | "allin"; /** bet or raise size as a share of the pot before it, 0 to n */ ofPot?: number }
export interface SpotView {
  players: number; tournament: boolean; stackBb: number;
  /** "limped" | "raised" | "3bet" | "4bet" */ pot: string;
  /** I act last after the flop */ inPosition: boolean;
  /** I put in the last raise before the flop */ raiser: boolean;
  /** board cards as dealt: "Kc", "9d", ... three to five */ board: string[];
  /** the betting per street so far, the street of the decision last and unfinished */ streets: SpotAction[][];
}

const rk = (c: string) => RANK_CHARS.indexOf(c[0]);
export const sizeTerm = (ofPot: number) => (ofPot <= 0.4 ? "size:small" : ofPot <= 0.8 ? "size:medium" : ofPot <= 1.2 ? "size:large" : "size:over");

/** how many different two-card holdings make a straight with these board cards (0 when none can) */
function straightsWith(board: string[]): number {
  const have = new Set(board.map(rk)); if (have.has(12)) have.add(-1); // the ace also plays low
  let n = 0;
  for (let lo = -1; lo <= 8; lo++) { let on = 0; for (let k = 0; k < 5; k++) if (have.has(lo + k)) on++; if (on >= 3) n++; }
  return n;
}
/** a straight is possible using exactly one or two hole cards and the newest card matters to it */
function straightArrives(before: string[], card: string): boolean {
  if (before.some((c) => c[0] === card[0])) return false;
  return straightsWith([...before, card]) > straightsWith(before);
}

/** What the newest card changed, as "card:" terms. `before` is the board without it. */
export function cardTerms(before: string[], card: string): string[] {
  const out: string[] = []; const suit = (s: string) => before.filter((c) => c[1] === s).length;
  const top = Math.max(...before.map(rk)); const r = rk(card);
  if (suit(card[1]) === 2) out.push("card:flush_completes");
  else if (suit(card[1]) >= 3) out.push("card:four_flush");
  else if (suit(card[1]) === 1 && before.length === 3) out.push("card:flush_draw");
  if (before.some((c) => c[0] === card[0])) out.push(r === top ? "card:pairs_top" : "card:pairs_board");
  else if (r > top) out.push(r === 12 ? "card:ace" : "card:overcard");
  if (straightArrives(before, card)) out.push("card:straight_completes");
  if (!out.some((t) => t !== "card:flush_draw")) out.push("card:blank");
  return out;
}

/** The flop, as "flop:" and "suits:" terms. */
export function flopTerms(flop: string[]): string[] {
  const out: string[] = []; const ranks = flop.map(rk).sort((a, b) => b - a); const suits = new Set(flop.map((c) => c[1])).size;
  out.push(ranks[0] === 12 ? "flop:ace_high" : ranks[0] === 11 ? "flop:king_high" : ranks[0] === 10 ? "flop:queen_high" : ranks[0] >= 8 ? "flop:mid_high" : "flop:low");
  if (ranks.filter((r) => r >= 8).length >= 2) out.push("flop:broadway");
  const distinct = new Set(ranks).size;
  out.push(distinct === 1 ? "flop:trips" : distinct === 2 ? "flop:paired" : "flop:unpaired");
  if (distinct === 3) out.push(ranks[0] - ranks[2] <= 4 ? "flop:connected" : "flop:dry");
  out.push(suits === 3 ? "suits:rainbow" : suits === 2 ? "suits:two_tone" : "suits:monotone");
  return out;
}

/** Every term that describes the decision this view stands at. */
export function spotTerms(v: SpotView): string[] {
  const out: string[] = [];
  out.push(v.players <= 2 ? "players:2" : v.players === 3 ? "players:3" : "players:4+", v.tournament ? "game:tournament" : "game:cash");
  out.push(v.stackBb <= 15 ? "depth:short" : v.stackBb <= 40 ? "depth:mid" : v.stackBb < 100 ? "depth:deep" : "depth:100+");
  out.push(`pot:${v.pot}`, v.inPosition ? "seat:ip" : "seat:oop", v.raiser ? "role:raiser" : "role:caller");
  const street = (["flop", "turn", "river"] as const)[Math.min(2, Math.max(0, v.board.length - 3))];
  out.push(`street:${street}`, ...flopTerms(v.board.slice(0, 3)));
  if (v.board.length > 3) out.push(...cardTerms(v.board.slice(0, -1), v.board[v.board.length - 1]));
  // how the streets before went
  const done = v.streets.slice(0, -1);
  const last = done[done.length - 1];
  if (last) {
    const bets = last.filter((a) => a.verb === "bet" || a.verb === "raise" || a.verb === "allin");
    if (!bets.length) out.push("line:checked_through");
    else if (last.some((a) => a.verb === "raise")) out.push("line:raised");
    else out.push("line:bet_called");
  }
  if (done[0] && done[0].some((a) => a.verb === "bet") && !done[0].some((a) => a.verb === "raise")) out.push("line:flop_bet_called");
  if (done.length === 2 && done.every((s) => s.some((a) => a.verb === "bet") && !s.some((a) => a.verb === "raise"))) out.push("line:two_bets_called");
  // what I face now
  const now = v.streets[v.streets.length - 1] ?? []; const theirs = [...now].reverse().find((a) => !a.me);
  const iBetBefore = (s: SpotAction[] | undefined) => !!s?.some((a) => a.me && (a.verb === "bet" || a.verb === "raise"));
  const theyBetBefore = (s: SpotAction[] | undefined) => !!s?.some((a) => !a.me && (a.verb === "bet" || a.verb === "raise"));
  if (!theirs) out.push("facing:nothing");
  else if (theirs.verb === "check") out.push("facing:check");
  else if (theirs.verb === "allin") out.push("facing:allin");
  else if (theirs.verb === "raise") out.push(now.some((a) => !a.me && a.verb === "check") ? "facing:checkraise" : "facing:raise");
  else if (theirs.verb === "bet") {
    const first = v.streets.length === 1;
    const opens = !now.some((a) => a.me) && now.filter((a) => !a.me).length === 1; // their bet is the first move of the street
    // a lead: they act first and bet into the player who had the betting lead (the raiser on the flop, the last bettor later)
    const iHadLead = first ? v.raiser : iBetBefore(last);
    const quiet = !!last && !last.some((a) => a.verb === "bet" || a.verb === "raise" || a.verb === "allin");
    if (iHadLead && v.inPosition && opens) out.push("facing:lead");
    else if (!first && quiet && v.inPosition && opens) out.push("facing:probe"); // I checked back, they bet the next street
    else if (first && !v.raiser) out.push("facing:cbet");
    else if (!first && theyBetBefore(last)) out.push("facing:barrel");
    else out.push("facing:bet");
  }
  if (theirs?.ofPot !== undefined && (theirs.verb === "bet" || theirs.verb === "raise")) out.push(sizeTerm(theirs.ofPot));
  return [...new Set(out)];
}
