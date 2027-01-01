// A node lock typed in plain words: "always bet two pair", "never raise", "check top pair 70%", "bet big with sets
// and better half the time". Reads the hands (the kinds of hand the result page already sorts a range into), the play
// and how often, with a fixed list of words: no AI, and nothing it cannot read is guessed at. What it reads is shown
// before anything is locked.
import { DRAWS, MADE } from "./handClass";

export interface TypedLock {
  /** kinds of hand the lock covers (names from handClass); empty when it covers every hand */
  types: string[];
  /** which of the decision's plays the words name, as places in its list */
  plays: number[];
  /** how often those plays are made, 0 to 1 */
  share: number;
  /** what was read, in words, for showing back */
  says: string;
}
export type Read = { ok: true; lock: TypedLock } | { ok: false; problem: string };

const idx = (name: string) => (MADE as readonly string[]).indexOf(name);
const PAIRS = ["Overpair", "Top pair", "Middle pair", "Low pair"];
/** Words for kinds of hand, longest first so "top pair" is read before "pair". */
const HANDS: [RegExp, string[]][] = [
  [/\b(every ?thing|every hand|all hands|any hand|any two|the (whole )?range|whole range)\b/, []],
  [/\bstraight flush(es)?\b/, ["Straight flush"]],
  [/\b(flush draws?|fd)\b/, ["Flush draw"]],
  [/\b(open[- ]?end(ed|ers?)?( straight draws?)?|oesd|straight draws?)\b/, ["Open-ended straight draw"]],
  [/\b(gut ?shots?|gutters?|inside straight draws?)\b/, ["Gutshot"]],
  [/\bdraws?\b/, [...DRAWS]],
  [/\b(quads|four of a kind)\b/, ["Four of a kind"]],
  [/\b(full houses?|boats?)\b/, ["Full house"]],
  [/\bflush(es)?\b/, ["Flush"]],
  [/\bstraights?\b/, ["Straight"]],
  [/\b(sets?|trips|three of a kind)\b/, ["Three of a kind"]],
  [/\b(two pairs?|2 pairs?)\b/, ["Two pair"]],
  [/\bover ?pairs?\b/, ["Overpair"]],
  [/\b(top pairs?|tp)\b/, ["Top pair"]],
  [/\b(middle pairs?|second pairs?|mid pairs?)\b/, ["Middle pair"]],
  [/\b(low pairs?|bottom pairs?|weak pairs?|third pairs?|under ?pairs?)\b/, ["Low pair"]],
  [/\b(one pair|pairs?)\b/, PAIRS],
  [/\bace[- ]high\b/, ["Ace high"]],
  [/\b(air|nothing|no pair|junk|trash|busted hands?|missed hands?)\b/, ["No pair"]],
  [/\b(strong hands?|value hands?|big hands?)\b/, MADE.slice(0, idx("Two pair") + 1) as unknown as string[]],
  [/\b(weak hands?)\b/, ["Low pair", "Ace high", "No pair"]],
];
const NUMBER_WORDS: [RegExp, number][] = [[/\b(always|every time|all the time|only)\b/, 1], [/\b(never|not ever|stops?|doesn'?t|does not|won'?t|no longer)\b/, 0], [/\bhalf( the time| of the time)?\b/, 0.5],
  [/\b(a |one )?third( of the time)?\b/, 1 / 3], [/\btwo thirds( of the time)?\b/, 2 / 3], [/\b(a |one )?quarter( of the time)?\b/, 0.25], [/\bthree quarters( of the time)?\b/, 0.75]];

const kindOf = (a: string) => (/^fold/i.test(a) ? "fold" : /^check/i.test(a) ? "check" : /^call/i.test(a) ? "call" : /^all-?in/i.test(a) ? "allin" : /^raise/i.test(a) ? "raise" : /^bet/i.test(a) ? "bet" : "");

/** `actions`: the decision's plays as the solve names them ("Check", "Bet 12", "Raise 40", "All-in 185", "Fold",
 *  "Call"); `amounts` and `pot`: for telling a small bet from a big one. */
export function readLock(text: string, actions: string[], amounts: number[] = [], pot = 0): Read {
  let t = " " + text.toLowerCase().replace(/[.,;!]+/g, " ").replace(/\s+/g, " ").trim() + " ";
  if (!t.trim()) return { ok: false, problem: "Type what the player does, such as “always bet two pair” or “never raise”." };
  // ---- how often
  let share: number | null = null;
  const pct = t.match(/(\d{1,3}(?:\.\d+)?)\s*(%|percent|per cent)(?! ?(of the )?pot| ?pot)/);
  if (pct) { share = Number(pct[1]) / 100; t = t.replace(pct[0], " "); }
  else for (const [re, v] of NUMBER_WORDS) { if (re.test(t)) { share = v; t = t.replace(re, " "); break; } }
  if (share !== null && (share < 0 || share > 1)) return { ok: false, problem: "A share has to be between 0% and 100%." };
  // ---- which hands ("or better" widens a made hand to everything above it)
  const types: string[] = []; let every = false, namedHands = false;
  for (const [re, names] of HANDS) {
    const m = t.match(re); if (!m) continue;
    namedHands = true;
    const after = t.slice((m.index ?? 0) + m[0].length);
    const better = /^\s*(or|and) (better|stronger|more|up)\b|^\s*\+/.test(after);
    if (!names.length) every = true;
    for (const n of names) {
      if (better && idx(n) >= 0) { for (let i = 0; i <= idx(n); i++) if (!types.includes(MADE[i])) types.push(MADE[i]); }
      else if (!types.includes(n)) types.push(n);
    }
    t = t.replace(re, " ").replace(/\s(or|and) (better|stronger|more|up)\b/, " ");
  }
  // "never bluffs": the word is both the play (a bet) and the hands (those with nothing)
  if (/\bbluffs?\b/.test(t) && !namedHands) { types.push("No pair"); namedHands = true; }
  // ---- which play
  const kinds: string[] = actions.map(kindOf);
  const has = (k: string) => kinds.includes(k);
  const bets = kinds.map((k, i) => (k === "bet" || k === "raise" ? i : -1)).filter((i) => i >= 0);
  const bySize = [...bets].sort((a, b) => (amounts[a] ?? 0) - (amounts[b] ?? 0));
  let plays: number[] = []; let playWord = "";
  const want = (re: RegExp) => re.test(t);
  if (want(/\b(all[- ]?in|jams?|shoves?|ships?)\b/)) { plays = kinds.map((k, i) => (k === "allin" ? i : -1)).filter((i) => i >= 0); playWord = "go all-in"; if (!plays.length) return { ok: false, problem: "There is no all-in at this decision." }; }
  else if (want(/\bfolds?\b/)) { plays = [kinds.indexOf("fold")]; playWord = "fold"; if (plays[0] < 0) return { ok: false, problem: "There is no fold at this decision: nobody has bet." }; }
  else if (want(/\b(calls?|pays? off|continues?)\b/) && !want(/\b(bets?|raises?)\b/)) { plays = [kinds.indexOf("call")]; playWord = "call"; if (plays[0] < 0) return { ok: false, problem: "There is no call at this decision: nobody has bet." }; }
  else if (want(/\bchecks?( back| behind)?\b/)) { plays = [kinds.indexOf("check")]; playWord = "check"; if (plays[0] < 0) return { ok: false, problem: "There is no check at this decision: a bet has to be answered." }; }
  else if (want(/\b(bets?|raises?|re-?raises?|leads?|donks?|fires?|barrels?|bluffs?|c-?bets?|stabs?|attacks?|three-?bets?|3-?bets?)\b/)) {
    const all = kinds.map((k, i) => (k === "bet" || k === "raise" || k === "allin" ? i : -1)).filter((i) => i >= 0);
    if (!all.length) return { ok: false, problem: "There is no bet or raise at this decision." };
    const verb = has("raise") || (has("fold") && !has("bet")) ? "raise" : "bet";
    const sized = t.match(/(\d{1,3})\s*(%|percent)?\s*(of the )?pot|\b(?:bets?|raises?) (\d{1,3})\b/);
    if (want(/\b(small|smaller|smallest|little)\b/) && bySize.length) { plays = [bySize[0]]; playWord = `${verb} the smallest size`; }
    else if (want(/\b(big|bigger|biggest|large|largest|overbets?)\b/) && bySize.length) { plays = [bySize[bySize.length - 1]]; playWord = `${verb} the largest size`; }
    else if (sized && bySize.length && pot > 0) {
      const ask = Number(sized[1] ?? sized[4]) / 100;
      const near = [...bySize].sort((a, b) => Math.abs((amounts[a] ?? 0) / pot - ask) - Math.abs((amounts[b] ?? 0) / pot - ask))[0];
      plays = [near]; playWord = `${verb} ${Math.round(((amounts[near] ?? 0) / pot) * 100)}% of the pot`;
    } else { plays = all; playWord = all.length > 1 ? `${verb} (any size)` : verb; }
  } else return { ok: false, problem: "No play was found in that. Use bet, raise, check, call, fold or all-in, such as “never raise” or “check top pair 70%”." };
  if (share === null) share = 1;
  if (!namedHands && !every) every = true;
  // "two pair or better" reads back as that, not as the seven kinds it covers
  const made = types.filter((x) => idx(x) >= 0).sort((x, y) => idx(x) - idx(y)); const rest = types.filter((x) => idx(x) < 0);
  const run = made.length > 1 && made.every((x, i) => idx(x) === i);
  const named = run ? [`${made[made.length - 1]} or better`, ...rest] : types;
  const handWords = every || !types.length ? "every hand" : named.map((x) => x.toLowerCase()).join(", ");
  const often = share >= 0.9995 ? "always" : share <= 0.0005 ? "never" : `${Math.round(share * 100)}% of the time`;
  return { ok: true, lock: { types: every ? [] : types, plays, share, says: `${handWords[0].toUpperCase() + handWords.slice(1)}: ${often} ${playWord}` } };
}

/** The lock's percentages, from what the hands do now: the named plays get `share` between them (in the proportions
 *  they have now, or evenly when they are not made at all), and the rest keep their proportions in what is left.
 *  When nothing else is made now, what is left goes to the check or the call, or failing those the fold. Whole
 *  numbers that add up to 100. */
export function lockPercents(now: number[], lock: TypedLock, actions: string[]): number[] {
  const n = now.length; const named = new Set(lock.plays.filter((i) => i >= 0 && i < n));
  const inSum = [...named].reduce((t, i) => t + Math.max(0, now[i]), 0);
  const outIdx = now.map((_x, i) => i).filter((i) => !named.has(i));
  const outSum = outIdx.reduce((t, i) => t + Math.max(0, now[i]), 0);
  const raw = new Array(n).fill(0);
  for (const i of named) raw[i] = lock.share * (inSum > 1e-9 ? Math.max(0, now[i]) / inSum : 1 / named.size);
  const rest = 1 - lock.share;
  if (outIdx.length) {
    if (outSum > 1e-9) for (const i of outIdx) raw[i] = rest * (Math.max(0, now[i]) / outSum);
    else {
      const kinds = actions.map(kindOf);
      const to = outIdx.find((i) => kinds[i] === "check") ?? outIdx.find((i) => kinds[i] === "call") ?? outIdx.find((i) => kinds[i] === "fold") ?? outIdx[0];
      raw[to] = rest;
    }
  } else if (rest > 1e-9) { for (const i of named) raw[i] /= lock.share || 1; }
  // whole numbers: the named plays first, so the share asked for is the share given; then the rest by largest remainder
  const out = new Array(n).fill(0);
  const whole = (ids: number[], total: number) => {
    const sum = ids.reduce((t, i) => t + raw[i], 0); if (!ids.length) return;
    if (sum <= 1e-12) { return; }
    const exact = ids.map((i) => (raw[i] / sum) * total); const fl = exact.map(Math.floor); let left = total - fl.reduce((a, x) => a + x, 0);
    const order = exact.map((x, k) => [x - fl[k], k] as [number, number]).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
    for (const [, k] of order) { if (left <= 0) break; fl[k]++; left--; }
    ids.forEach((i, k) => { out[i] = fl[k]; });
  };
  const namedTotal = outIdx.length ? Math.round(lock.share * 100) : 100;
  whole([...named].sort((a, b) => a - b), namedTotal);
  whole(outIdx, 100 - namedTotal);
  // nothing to carry a remainder (a share of nought with no other play made): give it to the first play
  const off = 100 - out.reduce((a, x) => a + x, 0);
  if (off && n) out[raw.indexOf(Math.max(...raw))] += off;
  return out;
}
