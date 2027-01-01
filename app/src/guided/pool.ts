// What the other players in a set of hands did after the flop, counted from the actions and the amounts:
// how often they folded, called or raised when first facing a bet, set beside the share of folds a bet of
// that size needs to pay for itself as a bluff; and how often they bet when they could. Only streets with
// two players left are counted, so that "a bluff needs" has one plain meaning. Reads every layout
// handFormats.ts reads. Nothing here is a solve: the figures are counts.
import { splitHands, toStarsLayout } from "./handFormats";

export type PoolStreet = "flop" | "turn" | "river";
export const POOL_STREETS: PoolStreet[] = ["flop", "turn", "river"];
export interface Faced {
  n: number; folds: number; calls: number; raises: number;
  /** sum over the bets faced of bet / (pot + bet): the share of folds a bluff of that size needs to break even */
  need: number;
  /** sum of bet / pot */
  size: number;
}
export interface Chance { n: number; bets: number }
export interface PoolRow {
  street: PoolStreet; faced: Faced;
  /** acting after the other player checked */
  checkedTo: Chance;
  /** first to act on the street */
  first: Chance;
}
export interface PoolPlayer { name: string; hands: number; decisions: number }
export interface PoolHabits {
  hands: number; unread: number; hero: string | null;
  /** whose play is counted: "others" is everyone but the player the hands were dealt to */
  who: string; rows: PoolRow[];
  /** everyone seen, most decisions after the flop first */
  players: PoolPlayer[];
}

const ACT = /^(.+?):?\s+(folds|checks|calls|raises|bets)\b(.*)$/i;
const POST = /^(.+?):?\s+posts\b.*?([\d][\d,.]*)\s*$/i;
const num = (s: string) => Number(s.replace(/[^\d.]/g, "").replace(/\.$/, "")) || 0;
const firstNum = (s: string) => { const m = s.match(/[\d][\d,]*(?:\.\d+)?/); return m ? num(m[0]) : 0; };
const blankRow = (street: PoolStreet): PoolRow => ({ street, faced: { n: 0, folds: 0, calls: 0, raises: 0, need: 0, size: 0 }, checkedTo: { n: 0, bets: 0 }, first: { n: 0, bets: 0 } });

/** `who`: "others" (everyone but the player dealt in), "all", or one player's name. */
export function poolHabits(text: string, who = "others"): PoolHabits {
  const rows = POOL_STREETS.map(blankRow);
  const seen = new Map<string, PoolPlayer>(); const heroCount = new Map<string, number>();
  let hands = 0, unread = 0;
  // the player the hands were dealt to is needed before counting, so read the hands first
  const parsed: { names: string[]; lines: string[]; holeAt: number }[] = [];
  for (const part of splitHands(text)) {
    let lines: string[];
    try { lines = toStarsLayout(part).text.split("\n").map((l) => l.trim()).filter(Boolean); } catch { unread++; continue; }
    const holeAt = lines.findIndex((l) => /^\*+\s*HOLE CARDS/i.test(l) || /^Dealt to /i.test(l));
    if (holeAt < 0) { unread++; continue; }
    const names: string[] = [];
    for (const l of lines.slice(0, holeAt)) {
      const m = l.match(/^Seat\s+(\d+):\s+(.+?)\s+\(\s*[$€£]?([\d,.]+)(?:\s+in chips)?[^)]*\)(.*)$/i);
      if (m && !/sitting out|out of hand/i.test(m[4])) names.push(m[2]);
    }
    if (names.length < 2) { unread++; continue; }
    const nameOf = (raw: string) => names.find((n) => n === raw) ?? names.filter((n) => raw.startsWith(n)).sort((a, b) => b.length - a.length)[0];
    for (const l of lines.slice(holeAt)) { const d = l.match(/^Dealt to (.+?)\s*\[/i); if (d) { const h = nameOf(d[1]); if (h) heroCount.set(h, (heroCount.get(h) ?? 0) + 1); } }
    parsed.push({ names, lines, holeAt }); hands++;
  }
  const hero = [...heroCount].sort((a, b) => b[1] - a[1])[0]?.[0] ?? null;
  const counted = (n: string) => (who === "all" ? true : who === "others" ? n !== hero : n === who);

  for (const { names, lines, holeAt } of parsed) {
    const nameOf = (raw: string) => names.find((n) => n === raw) ?? names.filter((n) => raw.startsWith(n)).sort((a, b) => b.length - a.length)[0];
    for (const n of names) { const p = seen.get(n) ?? { name: n, hands: 0, decisions: 0 }; p.hands++; seen.set(n, p); }
    let pot = 0; const put = new Map<string, number>(); const folded = new Set<string>(); const allIn = new Set<string>();
    for (const l of lines.slice(0, holeAt)) { const m = l.match(POST); const n = m && nameOf(m[1]); if (m && n) { const a = num(m[2]); pot += a; if (!/ante/i.test(l)) put.set(n, (put.get(n) ?? 0) + a); } }
    let street = 0; let row: PoolRow | null = null;
    // on the street in hand: who bet first and into what pot, who has checked, who has acted
    let bettor = "", betPot = 0, betSize = 0, raised = false; let checked = new Set<string>(), acted = new Set<string>(); const answered = new Set<string>();
    for (const l of lines.slice(holeAt)) {
      if (/^\*+\s*(SHOW ?DOWN|SUMMARY)/i.test(l)) break;
      const sm = l.match(/^\*+\s*(FLOP|TURN|RIVER)/i);
      if (sm) {
        street = { FLOP: 1, TURN: 2, RIVER: 3 }[sm[1].toUpperCase() as "FLOP" | "TURN" | "RIVER"];
        row = rows[street - 1]; put.clear(); bettor = ""; betPot = 0; betSize = 0; raised = false; checked = new Set(); acted = new Set(); answered.clear();
        continue;
      }
      const m = l.match(ACT); if (!m) continue;
      const name = nameOf(m[1]); if (!name) continue;
      const verb = m[2].toLowerCase(), rest = m[3];
      const live = names.filter((n) => !folded.has(n));
      // two players left, and both still have chips to act with
      const headsUp = live.length === 2 && live.every((n) => !allIn.has(n) || n === bettor);
      if (row && headsUp) {
        const p = seen.get(name)!;
        if (!bettor) {
          // nobody has bet yet: a chance to bet
          if (verb === "bets" || verb === "checks") {
            const slot = checked.size ? row.checkedTo : !acted.size ? row.first : null;
            if (slot && counted(name)) { slot.n++; if (verb === "bets") slot.bets++; }
            if (slot) p.decisions++;
          }
        } else if (!raised && name !== bettor && !answered.has(name) && (verb === "folds" || verb === "calls" || verb === "raises")) {
          answered.add(name); p.decisions++;
          if (counted(name) && betPot > 0 && betSize > 0) {
            const f = row.faced; f.n++; f.need += betSize / (betPot + betSize); f.size += betSize / betPot;
            if (verb === "folds") f.folds++; else if (verb === "calls") f.calls++; else f.raises++;
          }
        }
      }
      const cur = put.get(name) ?? 0;
      if (verb === "folds") folded.add(name);
      else if (verb === "checks") checked.add(name);
      else if (verb === "calls") { const a = firstNum(rest); pot += a; put.set(name, cur + a); }
      else if (verb === "bets") { const a = firstNum(rest); if (street > 0 && !bettor) { bettor = name; betPot = pot; betSize = a; } pot += a; put.set(name, cur + a); }
      else if (verb === "raises") { const to = rest.match(/\bto\s+[$€£]?([\d][\d,]*(?:\.\d+)?)/i); const total = to ? num(to[1]) : cur + firstNum(rest); pot += Math.max(0, total - cur); put.set(name, total); if (street > 0) raised = true; }
      if (/all-?in/i.test(rest)) allIn.add(name);
      acted.add(name);
    }
  }
  const players = [...seen.values()].sort((a, b) => b.decisions - a.decisions || b.hands - a.hands || a.name.localeCompare(b.name));
  return { hands, unread, hero, who, rows, players };
}

/** The range a share is likely to lie in given how few times it was seen (Wilson, about 95 in 100). */
export function likelyRange(made: number, chances: number): [number, number] {
  if (!chances) return [0, 1];
  const z = 1.96, p = made / chances, d = 1 + (z * z) / chances;
  const mid = (p + (z * z) / (2 * chances)) / d, half = (z * Math.sqrt((p * (1 - p)) / chances + (z * z) / (4 * chances * chances))) / d;
  return [Math.max(0, mid - half), Math.min(1, mid + half)];
}

export type Verdict = "none" | "few" | "folds_more" | "folds_less" | "close";
export interface PoolReading {
  street: PoolStreet; verdict: Verdict; n: number;
  folds: number; need: number; low: number; high: number;
  /** average bet faced, as a share of the pot */
  size: number;
  /** the habit in the setup this is closest to, when the count is clear enough to name one */
  habit: string | null; text: string;
}
/** Fewer bets faced than this and no reading is given. */
export const POOL_FEW = 20;
const pc = (x: number) => Math.round(x * 100) + "%";

export function poolReadings(p: PoolHabits): PoolReading[] {
  return p.rows.map((r) => {
    const f = r.faced; const n = f.n;
    if (!n) return { street: r.street, verdict: "none" as Verdict, n, folds: 0, need: 0, low: 0, high: 1, size: 0, habit: null, text: `No ${r.street} bets were faced with two players left.` };
    const folds = f.folds / n, need = f.need / n, size = f.size / n; const [low, high] = likelyRange(f.folds, n);
    const base = { street: r.street, n, folds, need, low, high, size };
    if (n < POOL_FEW) return { ...base, verdict: "few" as Verdict, habit: null, text: `Only ${n} ${r.street} bet${n === 1 ? "" : "s"} faced: too few to read. With this few, the true share of folds could be anywhere from ${pc(low)} to ${pc(high)}.` };
    const later = r.street === "river" ? "" : " Before the river a balanced player also folds more than this figure on many boards, because the bettor's weak hands can still improve, so this is weaker evidence of a habit than the same gap on the river.";
    if (low > need) return { ...base, verdict: "folds_more" as Verdict, habit: "folds_too_much", text: `Folded ${pc(folds)} of the time (${f.folds} of ${n}); bets of these sizes pay for themselves as bluffs at ${pc(need)}. Even at the low end of what this sample allows (${pc(low)}), a bet with nothing shows a profit at once.${later}` };
    if (high < need) return { ...base, verdict: "folds_less" as Verdict, habit: r.street === "river" ? "calls_river" : "calls_too_much", text: `Folded ${pc(folds)} of the time (${f.folds} of ${n}); bets of these sizes need ${pc(need)} folds to pay for themselves as bluffs. Even at the high end of what this sample allows (${pc(high)}), a bet with nothing loses money here, and hands worth a bet get called more often.` };
    return { ...base, verdict: "close" as Verdict, habit: null, text: `Folded ${pc(folds)} of the time (${f.folds} of ${n}), against ${pc(need)} for a bluff to break even. With this many bets the true share could be anywhere from ${pc(low)} to ${pc(high)}, which includes the break-even figure, so nothing clear to act on.` };
  });
}


/** A habit read off a count, ready to solve against: one effect on one street, with a strength taken from the count. */
export interface MeasuredHabit {
  /** shown wherever the habit is named, e.g. "Folds too easily, river"; kept short for the result page's tab */
  label: string;
  street: PoolStreet; effect: "fold_more" | "fold_less" | "bet_more" | "bet_less" | "raise_less"; strength: number;
  /** where it came from, in words: whose play, how many bets, the two figures */
  source: string;
}
/** The weakest and strongest habit a count is turned into. */
export const MEASURED_MIN = 0.05, MEASURED_MAX = 0.9;

/** The habit a clear reading stands for. Balanced play is taken to fold about as often as makes a bluff break even
 *  (true on the river for bets of one size; rougher earlier). "Folds too much" turns a share of the calls and raises
 *  into folds, so the share that takes folding from `need` to `folds` is (folds - need) / (1 - need). "Calls too much"
 *  turns a share of the folds into calls: 1 - folds / need. `whose` names the players counted. */
export function habitFromReading(rd: PoolReading, whose: string): MeasuredHabit | null {
  if (rd.verdict !== "folds_more" && rd.verdict !== "folds_less") return null;
  const more = rd.verdict === "folds_more";
  const raw = more ? (rd.folds - rd.need) / Math.max(1e-9, 1 - rd.need) : 1 - rd.folds / Math.max(1e-9, rd.need);
  const strength = Math.round(Math.min(MEASURED_MAX, Math.max(MEASURED_MIN, raw)) * 100) / 100;
  const made = Math.round(rd.folds * rd.n);
  return {
    label: `${more ? "Folds too easily" : "Calls too much"}, ${rd.street}`,
    street: rd.street, effect: more ? "fold_more" : "fold_less", strength,
    source: `${whose} folded ${pc(rd.folds)} of the time facing a ${rd.street} bet (${made} of ${rd.n}), where a bluff breaks even at ${pc(rd.need)}. Solved as: ${pc(strength)} of their ${more ? "calls and raises on the " + rd.street + " become folds" : "folds on the " + rd.street + " become calls"}.`,
  };
}

// ---- betting when checked to, and raising. There is no break-even figure to set these against, as there is for
// folding, so the reference is a rule of thumb and is said to be one: across ordinary spots balanced play bets
// somewhere between a third and two thirds of the time when checked to, and raises a bet somewhere between one time
// in twenty and one in seven. A reading is given only when the whole range the count allows is outside that.
export const THUMB_BET: [number, number] = [0.35, 0.65];
export const THUMB_RAISE: [number, number] = [0.05, 0.15];
export type OtherKind = "bets_checked_to" | "raises";
export interface OtherReading {
  street: PoolStreet; kind: OtherKind; n: number; made: number; share: number; low: number; high: number;
  verdict: "more" | "less"; text: string; habit: MeasuredHabit | null;
}
/** The clear readings only (nothing is returned for a count that is small or inside the rule of thumb). */
export function otherReadings(p: PoolHabits, whose: string): OtherReading[] {
  const out: OtherReading[] = [];
  const clamp = (x: number) => Math.round(Math.min(MEASURED_MAX, Math.max(MEASURED_MIN, x)) * 100) / 100;
  for (const r of p.rows) {
    const bet = r.checkedTo, faced = r.faced;
    if (bet.n >= POOL_FEW) {
      const share = bet.bets / bet.n; const [low, high] = likelyRange(bet.bets, bet.n); const mid = 0.5;
      const base = { street: r.street, kind: "bets_checked_to" as OtherKind, n: bet.n, made: bet.bets, share, low, high };
      const ref = `a rule of thumb for balanced play is ${pc(THUMB_BET[0])} to ${pc(THUMB_BET[1])}, depending on the spot`;
      if (low > THUMB_BET[1]) {
        const strength = clamp((share - mid) / (1 - mid));
        out.push({ ...base, verdict: "more", text: `Bet ${pc(share)} of the time when checked to on the ${r.street} (${bet.bets} of ${bet.n}); ${ref}. Even the low end of what this sample allows (${pc(low)}) is above that: many of these bets are weak, so calling and raising lighter gains.`,
          habit: { label: `Bets too often when checked to, ${r.street}`, street: r.street, effect: "bet_more", strength, source: `${whose} bet ${pc(share)} of the time when checked to on the ${r.street} (${bet.bets} of ${bet.n}); ${ref}. Solved as: ${pc(strength)} of their checks on the ${r.street} become bets.` } });
      } else if (high < THUMB_BET[0]) {
        const strength = clamp(1 - share / mid);
        out.push({ ...base, verdict: "less", text: `Bet ${pc(share)} of the time when checked to on the ${r.street} (${bet.bets} of ${bet.n}); ${ref}. Even the high end of what this sample allows (${pc(high)}) is below that: their checks hide good hands, and their bets mean more than usual.`,
          habit: { label: `Rarely bets when checked to, ${r.street}`, street: r.street, effect: "bet_less", strength, source: `${whose} bet ${pc(share)} of the time when checked to on the ${r.street} (${bet.bets} of ${bet.n}); ${ref}. Solved as: ${pc(strength)} of their bets on the ${r.street} become checks.` } });
      }
    }
    if (faced.n >= POOL_FEW) {
      const share = faced.raises / faced.n; const [low, high] = likelyRange(faced.raises, faced.n);
      if (high < THUMB_RAISE[0]) {
        const strength = clamp(1 - share / 0.1);
        const ref = `a rule of thumb for balanced play is ${pc(THUMB_RAISE[0])} to ${pc(THUMB_RAISE[1])}`;
        out.push({ street: r.street, kind: "raises", n: faced.n, made: faced.raises, share, low, high, verdict: "less",
          text: `Raised ${pc(share)} of the ${r.street} bets faced (${faced.raises} of ${faced.n}); ${ref}. Even the high end of what this sample allows (${pc(high)}) is below that: thin bets for value are safer against them, and a raise when it comes is a strong hand.`,
          habit: { label: `Rarely raises, ${r.street}`, street: r.street, effect: "raise_less", strength, source: `${whose} raised ${pc(share)} of the ${r.street} bets faced (${faced.raises} of ${faced.n}); ${ref}. Solved as: ${pc(strength)} of their raises on the ${r.street} become calls.` } });
      }
    }
  }
  return out;
}
