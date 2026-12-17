// Hands typed by hand, for games with no hand history file (a live game, or a hand remembered afterwards).
// A short notation that can be written in any notes app and pasted in:
//
//   session: 1/2, 9 players, 300 effective        <- optional: holds for every hand under it
//
//   hero BTN AhQh                                 <- every hand starts with the hero's seat and cards
//   CO 10, BTN call, BB call                      <- before the flop; seats not written fold
//   flop Kh 7h 2c: BB check, CO 15, BTN call, BB fold
//   turn 4s: CO 40, BTN call
//   river 9h: CO check, BTN 90, CO call
//
// This file reads it into the same shape every site's layout is read into (handFormats.ts then writes it out in
// the PokerStars layout for handHistory.ts), and writes it from the "Write a hand" form.

type Kind = "fold" | "check" | "call" | "bet" | "raise" | "allin";
interface Act { name: string; kind: Kind; amt: number; mode: "add" | "to" }
interface Post { name: string; kind: "sb" | "bb" | "ante" | "straddle" | "dead"; amt: number; live: number }
export interface TypedHand {
  site: string; tourney: boolean; players: { name: string; stack: number }[]; button?: string; posts: Post[];
  hero?: string; heroCards?: string[]; streets: Act[][]; board: string[]; notes: string[];
}

export const TYPED_SITE = "Typed";
/** seats in the order they act before the flop, by table size, as the notation names them */
export const TYPED_SEATS: Record<number, string[]> = {
  9: ["UTG", "UTG+1", "MP", "LJ", "HJ", "CO", "BTN", "SB", "BB"],
  8: ["UTG", "UTG+1", "LJ", "HJ", "CO", "BTN", "SB", "BB"],
  6: ["UTG", "HJ", "CO", "BTN", "SB", "BB"],
  3: ["BTN", "SB", "BB"],
  2: ["BTN", "BB"],
};
const SIZES = [2, 3, 6, 8, 9];
// other spellings of a seat; some depend on the table (six-handed, "MP" is the hijack)
const ALIAS: Record<string, string> = {
  BU: "BTN", BUTTON: "BTN", DEALER: "BTN", CUTOFF: "CO", HIJACK: "HJ", LOJACK: "LJ", EP: "UTG", UTG1: "UTG+1", "UTG+2": "MP", UTG2: "MP",
  "SMALL BLIND": "SB", "BIG BLIND": "BB",
};
const BY_SIZE: Record<number, Record<string, string>> = { 6: { LJ: "UTG", MP: "HJ" }, 8: { MP: "LJ" }, 3: {}, 2: { SB: "BTN" }, 9: {} };
const SEAT_WORD = "(?:UTG\\s?\\+?\\s?[12]|UTG|EP|MP|LOJACK|LJ|HIJACK|HJ|CUTOFF|CO|BUTTON|BTN|BU|DEALER|SMALL BLIND|BIG BLIND|SB|BB)";
const CARD = "(?:10|[2-9TJQKA])\\s?[shdc♠♥♦♣]";
const HEADER = new RegExp(`(?:^|[\\s,;:])hero\\s+(?:is\\s+|in\\s+|on\\s+(?:the\\s+)?)?(${SEAT_WORD})\\s*(?:with\\s+|has\\s+|,\\s*)?(${CARD})\\s*(${CARD})`, "i");

const SUIT: Record<string, string> = { "♠": "s", "♥": "h", "♦": "d", "♣": "c" };
function cardsIn(text: string): string[] {
  return [...text.matchAll(/(10|[2-9TJQKA])\s?([shdc♠♥♦♣])/gi)].map((m) => (m[1] === "10" ? "T" : m[1].toUpperCase()) + (SUIT[m[2]] ?? m[2].toLowerCase()));
}
const seatKey = (raw: string) => raw.toUpperCase().replace(/\s+/g, " ").replace(/UTG ?\+? ?([12])/, "UTG+$1").trim();
/** The seat a word names at a table of this size, or "" */
function seatAt(raw: string, size: number): string {
  let k = seatKey(raw); k = ALIAS[k] ?? k; k = BY_SIZE[size]?.[k] ?? k;
  return TYPED_SEATS[size].includes(k) ? k : "";
}

/** True when a paste is in the typed notation and not a site's hand history. */
export function looksTyped(text: string): boolean {
  if (/^Seat\s+#?\d+\s*[:(]/im.test(text) || /Hand #|HandId|starting hand #|<game\b|Game ID:|Hand History for|\*\*\* ?HOLE/i.test(text)) return false;
  return text.split("\n").some((l) => HEADER.test(l));
}
const isSession = (l: string) => /^\s*(session|game)\s*:/i.test(l);
const isNote = (l: string) => /^\s*(#|\/\/|note\b|notes\b|result\b)/i.test(l);
/** Cuts typed notes into one text per hand. A "session:" line is carried into every hand under it. */
export function splitTyped(raw: string): string[] {
  const out: string[][] = []; let session = "";
  for (const l0 of raw.replace(/\r/g, "").split("\n")) {
    const l = l0.trim(); if (!l) continue;
    if (isSession(l)) { session = l; continue; }
    if (HEADER.test(l)) out.push(session ? [session, l] : [l]);
    else if (out.length) out[out.length - 1].push(l);
  }
  return out.map((h) => h.join("\n"));
}

class Bad extends Error {}
const round = (x: number) => Math.round(x * 100) / 100;
const fmt = (x: number) => String(round(x));

/** Reads one typed hand. Throws with a message that names the line and what to write instead. */
export function readTyped(raw: string): TypedHand {
  const lines = raw.replace(/\r/g, "").split("\n").map((l) => l.trim()).filter((l) => l && !isNote(l));
  const at = lines.findIndex((l) => HEADER.test(l));
  if (at < 0) throw new Error("A typed hand starts with the hero's seat and cards, for example \"hero BTN AhQh\".");
  const notes: string[] = [];
  // ---- the first line (and the session line above it): blinds, table size, stacks, the hero
  const head = [...lines.slice(0, at).filter(isSession).map((l) => l.replace(/^\s*(session|game)\s*:/i, "")), lines[at].replace(/^\s*hand\s*#?\d*\s*[:.)]\s*/i, "")].join(", ");
  const hm = head.match(HEADER)!;
  const heroCards = cardsIn(hm[2] + hm[3]);
  if (heroCards[0] === heroCards[1]) throw new Error(`The hero's two cards are the same card (${heroCards[0]}).`);
  let sb = 0, bb = 0, third = 0, size = 0, eff = 0, effBb = false, ante = 0, bbAnte = 0, tourney = false; const straddles: { seat: string; amt: number }[] = []; const stackOf: { seat: string; amt: number; bb: boolean }[] = [];
  const money = (s: string) => { const m = s.match(/([\d,]*\.?\d+)\s*(k)?/i); return m ? Number(m[1].replace(/,/g, "")) * (m[2] ? 1000 : 1) : NaN; };
  for (const part0 of head.split(/[,;]/)) {
    const p = part0.trim().replace(HEADER, " ").trim(); if (!p) continue;
    let m: RegExpMatchArray | null;
    if ((m = p.match(/^[$€£]?([\d.]+)\s*\/\s*[$€£]?([\d.]+)(?:\s*\/\s*[$€£]?([\d.]+))?(?:\s+(?:nl|nlh|no.?limit|live|cash|hold'?em))*$/i))) { sb = Number(m[1]); bb = Number(m[2]); third = m[3] ? Number(m[3]) : 0; if (/live|cash/i.test(p)) tourney = false; }
    else if ((m = p.match(/^(\d)\s*(?:players?|handed|-?max|seats?)$/i))) size = Number(m[1]);
    else if (/^(heads?.?up|hu)$/i.test(p)) size = 2;
    else if (/^(tournament|tourney|mtt|sng|sit.?(and|&|n).?go)$/i.test(p)) tourney = true;
    else if (/^(cash|live|live cash|cash game)$/i.test(p)) tourney = false;
    else if ((m = p.match(/^(?:bb|big blind)\s+ante\s+[$€£]?([\d.,]+k?)$/i))) { bbAnte = money(m[1]); tourney = true; }
    else if ((m = p.match(/^antes?\s+[$€£]?([\d.,]+k?)$/i))) ante = money(m[1]);
    else if ((m = p.match(new RegExp(`^(?:(${SEAT_WORD})\\s+)?straddles?\\s+(?:to\\s+)?[$€£]?([\\d.,]+k?)$`, "i")))) straddles.push({ seat: m[1] ?? "", amt: money(m[2]) });
    else if ((m = p.match(/^(?:stacks?\s+|eff(?:ective)?\s+)?[$€£]?([\d.,]+k?)\s*(bb)?\s*(?:eff(?:ective)?|deep|stacks?|each)?$/i))) { eff = money(m[1]); effBb = !!m[2]; }
    else if ((m = p.match(new RegExp(`^(hero|${SEAT_WORD})\\s+(?:has\\s+|stack\\s+)?[$€£]?([\\d.,]+k?)\\s*(bb)?$`, "i")))) stackOf.push({ seat: m[1], amt: money(m[2]), bb: !!m[3] });
    else throw new Error(`The first line has a part that was not understood: "${p}". It can hold the blinds ("1/2"), the table ("9 players"), the stacks ("300 effective", "CO 450"), "ante 1", "straddle 5", "tournament", and the hero ("hero BTN AhQh").`);
  }
  if (!bb) { sb = 0.5; bb = 1; if (!effBb && eff) notes.push("No blinds were written, so every amount is read in big blinds. Add the blinds to the first line, for example \"1/2\"."); }
  // ---- the table: the size written, or the smallest that has every seat used
  const body = lines.slice(at + 1);
  const used = [...(lines.join("\n") + "\n").matchAll(new RegExp(`(?:^|[\\s,;:])(${SEAT_WORD})(?=[\\s,;:]|$)`, "gim"))].map((m) => seatKey(m[1]));
  if (!size) {
    const has = (...k: string[]) => k.some((x) => used.includes(x));
    size = has("UTG+1", "UTG1", "UTG+2", "UTG2") || (has("UTG", "EP") && has("LJ", "LOJACK")) || (has("MP") && has("HJ", "HIJACK")) ? 9 : 6;
    notes.push(`Read as a ${size}-player table. Write the table on the first line to change it, for example "${size === 6 ? 9 : 6} players".`);
  } else if (!SIZES.includes(size)) {
    if (size < 2 || size > 9) throw new Error(`A table of ${size} players cannot be set up. Tables of 2 to 9 are read.`);
    const real = size; size = SIZES.find((s) => s >= real)!;
    notes.push(`A ${real}-player table is read as a ${size}-player one whose first seat${size - real > 1 ? "s" : ""} folded: the seats near the button are the same.`);
  }
  const order = TYPED_SEATS[size];
  const seat = (raw: string, where: string): string => {
    if (/^hero$/i.test(raw.trim())) return hero;
    const s = seatAt(raw, size);
    if (!s) throw new Bad(`${where}: there is no seat "${raw.trim()}" at a ${size}-player table. Its seats are ${order.join(", ")}.`);
    return s;
  };
  let hero = ""; hero = seat(hm[1], "The first line");
  // ---- stacks and posts
  if (!eff && !stackOf.length) { eff = 100 * bb; notes.push("No stacks were written, so 100 big blinds each is used. Add them to the first line, for example \"300 effective\"."); }
  const stack = new Map(order.map((s) => [s, (effBb ? eff * bb : eff) || 0]));
  for (const s of stackOf) stack.set(seat(s.seat, "The first line"), s.bb ? s.amt * bb : s.amt);
  if (!eff) { const known = stackOf.map((s) => (s.bb ? s.amt * bb : s.amt)); const fill = Math.max(...known); order.forEach((s) => { if (!stackOf.some((x) => seat(x.seat, "The first line") === s)) stack.set(s, fill); }); }
  const posts: Post[] = [];
  if (ante > 0) order.forEach((s) => posts.push({ name: s, kind: "ante", amt: ante, live: 0 }));
  if (bbAnte > 0) posts.push({ name: "BB", kind: "ante", amt: bbAnte, live: 0 });
  const sbSeat = size === 2 ? "BTN" : "SB";
  posts.push({ name: sbSeat, kind: "sb", amt: sb, live: sb }, { name: "BB", kind: "bb", amt: bb, live: bb });
  if (third > bb) straddles.unshift({ seat: "", amt: third });
  if (straddles.length && size < 3) throw new Error("A straddle needs three or more players.");
  let nextStraddle = 0;
  for (const s of straddles) { const who = s.seat ? seat(s.seat, "The first line") : order[nextStraddle++ % order.length]; posts.push({ name: who, kind: "straddle", amt: s.amt, live: s.amt }); }

  // ---- the action, street by street
  const left = new Map(stack); const inHand = new Set(order); const streets: Act[][] = [[], [], [], []]; const board: string[] = [];
  let put = new Map<string, number>(); let pot = 0;
  for (const p of posts) { left.set(p.name, (left.get(p.name) ?? 0) - p.amt); pot += p.amt; if (p.live) put.set(p.name, Math.max(put.get(p.name) ?? 0, p.live)); }
  const foldedAt = new Map<string, string>();
  const postOrder = size === 2 ? ["BB", "BTN"] : [...order.slice(-2), ...order.slice(0, -2)];
  let street = 0, acted = new Set<string>(), ring = order, next = 0, lastRaise = bb;
  // before the flop the first to act is the seat after the last straddle (the first seat when there is none)
  const lastPost = posts.filter((p) => p.kind === "straddle").map((p) => p.name).pop();
  if (lastPost && order.indexOf(lastPost) < order.length - 2) next = (order.indexOf(lastPost) + 1) % order.length;
  const top = () => Math.max(0, ...put.values());
  const live = (s: string) => inHand.has(s) && (left.get(s) ?? 0) > 0.005;
  const open = () => [...inHand].filter(live).some((s) => (put.get(s) ?? 0) < top() - 1e-9 || !acted.has(s)) && ([...inHand].filter(live).length > 1 || [...inHand].filter(live).some((s) => (put.get(s) ?? 0) < top() - 1e-9));
  const doAct = (s: string, kind: Kind, to: number, where: string) => {
    const cur = put.get(s) ?? 0, max = top(), all = cur + (left.get(s) ?? 0);
    if (kind === "fold") { inHand.delete(s); foldedAt.set(s, where); streets[street].push({ name: s, kind: "fold", amt: 0, mode: "to" }); acted.add(s); return; }
    if (kind === "check") {
      if (max > cur + 1e-9) throw new Bad(`${where}: ${s} cannot check, there is a bet of ${fmt(max)} to call. Write "${s} call" or "${s} fold".`);
      streets[street].push({ name: s, kind: "check", amt: 0, mode: "to" }); acted.add(s); return;
    }
    if (kind === "call") {
      if (max <= cur + 1e-9) throw new Bad(`${where}: ${s} has nothing to call. Write "${s} check", or "${s} ${street ? "bet" : "raise"}" and an amount.`);
      to = Math.min(max, all);
    } else {
      if (kind === "allin") to = all;
      to = Math.min(to, all);
      if (to <= max + 1e-9 && to < all - 1e-9) throw new Bad(`${where}: ${s} ${max > 0 ? "raises" : "bets"} to ${fmt(to)}, but ${fmt(max)} is already in front of another player. Amounts are a player's total on the street: a raise of a ${fmt(max)} bet is written as what it is raised to.`);
      if (to > max) { lastRaise = to - max; acted = new Set(); }
    }
    const add = to - cur; left.set(s, (left.get(s) ?? 0) - add); pot += add; put.set(s, to);
    streets[street].push({ name: s, kind: to <= max + 1e-9 ? "call" : max > 1e-9 || street === 0 ? "raise" : "bet", amt: round(to), mode: "to" }); acted.add(s);
  };
  // seats passed over: they fold when there is a bet to call, and check when there is none
  const passTo = (target: string | null, where: string) => {
    for (let guard = 0; guard < 4 * ring.length; guard++) {
      const s = ring[next % ring.length];
      if (target === null && !open()) return;
      if (s === target) return;
      next++;
      if (!live(s)) continue;
      if (target !== null && acted.has(s) && (put.get(s) ?? 0) >= top() - 1e-9) continue;
      doAct(s, (put.get(s) ?? 0) < top() - 1e-9 ? "fold" : "check", 0, where);
    }
  };
  const endStreet = (where: string) => { passTo(null, where); };
  const actionsOn = (text: string, where: string) => {
    for (const tok0 of text.split(/[,;]|\bthen\b/i)) {
      const tok = tok0.trim().replace(/\.$/, ""); if (!tok) continue;
      const m = tok.match(new RegExp(`^(hero|${SEAT_WORD})\\s*:?\\s*(.*)$`, "i"));
      if (!m) throw new Bad(`${where}: "${tok}" does not start with a seat. Each action is a seat and what it did, for example "CO 10" or "BB call".`);
      const s = seat(m[1], where); const what = m[2].trim().toLowerCase().replace(/[$€£]/g, "");
      if (/^(shows?|showed|had|has|mucks?|wins?|won)\b/.test(what)) continue;
      if (!inHand.has(s)) throw new Bad(`${where}: ${s} acts here but folded earlier (${foldedAt.get(s) ?? "before"}). Seats that are not written are taken to fold when there is a bet to call, so add what ${s} did on that line, for example "${s} call".`);
      if ((left.get(s) ?? 0) <= 0.005) throw new Bad(`${where}: ${s} is already all-in and cannot act.`);
      if (streets[street].length && !open()) throw new Bad(`${where}: ${s} acts here, but the betting on ${street ? "this street" : "this round"} was over before it: every bet had been called${street < 3 ? `. What comes next goes on the ${["flop", "turn", "river"][street]} line` : ""}.`);
      passTo(s, where); next++;
      const cur = put.get(s) ?? 0, max = top();
      const num = (t: string): number => {
        let mm: RegExpMatchArray | null;
        if ((mm = t.match(/^(\d+)\s*\/\s*(\d+)\s*(?:of\s+)?(?:the\s+)?pot$/))) return round((pot * Number(mm[1])) / Number(mm[2]));
        if (/^half(?:\s+(?:the\s+)?pot)?$/.test(t)) return round(pot / 2);
        if (/^(?:full\s+)?pot$/.test(t)) return round(pot);
        if ((mm = t.match(/^([\d.]+)\s*%(?:\s*(?:of\s+)?(?:the\s+)?pot)?$/))) return round((pot * Number(mm[1])) / 100);
        if ((mm = t.match(/^([\d,]*\.?\d+)\s*(k|bb)?$/))) return Number(mm[1].replace(/,/g, "")) * (mm[2] === "k" ? 1000 : mm[2] === "bb" ? bb : 1);
        throw new Bad(`${where}: the amount "${t}" in "${tok}" was not understood. Write a number ("40"), or a share of the pot ("2/3 pot", "75%", "pot").`);
      };
      const share = (t: string) => /pot|%/.test(t);
      let mm: RegExpMatchArray | null;
      if (/^(f|fold|folds|folded|muck)$/.test(what)) doAct(s, "fold", 0, where);
      else if (/^(x|check|checks|checked|ch|k)$/.test(what)) doAct(s, "check", 0, where);
      else if (/^(c|call|calls|called|flat|flats|limp|limps|limped|complete|completes|overcall|overcalls)(\s+[\d.,]+k?)?$/.test(what)) doAct(s, "call", 0, where);
      else if (/^(all.?in|allin|jam|jams|jammed|shove|shoves|shoved|ai|push|pushes)(\s+(?:for\s+)?[\d.,]+k?)?$/.test(what)) doAct(s, "allin", 0, where);
      else if ((mm = what.match(/^(?:(?:b|bet|bets|lead|leads|donk|donks|cbet|c-bet|r|raise|raises|raised|reraise|re-raise|[345]-?bet|[345]-?bets|open|opens|opened|iso|isolates?|squeeze|squeezes|makes it|make it)\b)?\s*(?:to\s+)?(.+?)(\s+all.?in)?$/)) && mm[1]) {
        if (mm[2]) { doAct(s, "allin", 0, where); continue; }
        if (share(mm[1]) && max > cur + 1e-9) throw new Bad(`${where}: "${tok}" is a raise written as a share of the pot. Write a raise as the amount it is raised to.`);
        const to = num(mm[1].trim());
        if (!(to > 0)) throw new Bad(`${where}: "${tok}" has no amount.`);
        doAct(s, "raise", to, where);
      } else throw new Bad(`${where}: what ${s} did was not understood in "${tok}". Use fold, check, call, a number for a bet or a raise ("CO 10"), or all-in.`);
    }
  };
  void lastRaise;
  let sawStreet = false;
  body.forEach((l, i) => {
    const where = `Line ${at + 2 + i} ("${l.length > 46 ? l.slice(0, 44) + "…" : l}")`;
    const m = l.match(/^(pre-?flop|pre|pf|flop|turn|river|f|t|r)\b\s*[:.\-]?\s*(.*)$/i);
    const name = m ? m[1].toLowerCase() : ""; const want = !m ? 0 : /^p/.test(name) ? 0 : /^f/.test(name) ? 1 : /^t/.test(name) ? 2 : 3;
    // a line that starts with a seat is more action on the street already open ("f" could be neither a street nor a seat)
    if (!m || (name.length === 1 && !cardsIn(m[2]).length)) { if (new RegExp(`^(hero|${SEAT_WORD})\\b`, "i").test(l)) return actionsOn(l, where); if (/^(showdown|shows?|result|pot)\b/i.test(l)) return; throw new Bad(`${where}: this line was not understood. A line is the action before the flop ("CO 10, BTN call"), or starts with flop, turn or river and its cards ("flop Kh 7h 2c: BB check, CO 15").`); }
    if (want === 0) { if (street > 0) throw new Bad(`${where}: action before the flop comes before the flop line.`); return actionsOn(m[2], where); }
    if (want !== street + 1) throw new Bad(`${where}: the ${["", "flop", "turn", "river"][want]} comes after the ${["action before the flop", "flop", "turn"][want - 1]}${want > street + 1 ? `, and there is no ${["", "flop", "turn"][street + 1]} line yet` : ""}.`);
    endStreet(where.replace(/^Line \d+/, (x) => x) + ", closing the street before it");
    if (inHand.size < 2) throw new Bad(`${where}: the hand was over before the ${["", "flop", "turn", "river"][want]}: everyone but ${[...inHand][0]} had folded. Seats that are not written fold, so write each caller, for example "BB call".`);
    // the cards come first, up to the colon; the rest is action
    const cut = m[2].search(/[:]/); const cardText = cut >= 0 ? m[2].slice(0, cut) : m[2].replace(new RegExp(`[\\s,]+(hero|${SEAT_WORD})\\b.*$`, "i"), ""); const rest = cut >= 0 ? m[2].slice(cut + 1) : m[2].slice(cardText.length);
    const cs = cardsIn(cardText); const need = want === 1 ? 3 : 1;
    if (cs.length !== need) throw new Bad(`${where}: the ${["", "flop", "turn", "river"][want]} needs ${need === 3 ? "three cards" : "one card"} after the word, for example "${want === 1 ? "flop Kh 7h 2c" : want === 2 ? "turn 4s" : "river 9h"}". ${cs.length ? `${cs.length} ${cs.length === 1 ? "was" : "were"} read.` : "None was read."}`);
    for (const c of cs) { if ([...board, ...heroCards].includes(c)) throw new Bad(`${where}: the ${c} is in the hand twice.`); board.push(c); }
    street = want; sawStreet = true; put = new Map(); acted = new Set(); ring = postOrder; next = 0;
    actionsOn(rest.replace(/^[\s,]+/, ""), where);
  });
  endStreet("The end of the hand");
  void sawStreet;
  return {
    site: TYPED_SITE, tourney, players: (size === 2 ? ["BTN", "BB"] : [...order.slice(-2), ...order.slice(0, -2)]).map((s) => ({ name: s, stack: stack.get(s) ?? 0 })), button: "BTN", posts,
    hero, heroCards, streets, board, notes,
  };
}

// ---------------------------------------------------------------------------------------------------------------
// writing the notation from the "Write a hand" form

export interface TypedAction { seat: string; what: "fold" | "check" | "call" | "bet" | "allin"; amount?: number }
export interface TypedDraft {
  sb: number; bb: number; size: number; stack: number; tourney?: boolean; ante?: number; straddle?: number;
  /** an ante the big blind pays for the table; and the seat that straddles, when it is not the one after the big blind */
  bbAnte?: number; straddleSeat?: string;
  hero: string; heroCards: string;
  pre: TypedAction[]; flop: string; flopActs: TypedAction[]; turn: string; turnActs: TypedAction[]; river: string; riverActs: TypedAction[];
}
const say = (a: TypedAction) => `${a.seat} ${a.what === "bet" ? fmt(a.amount ?? 0) : a.what === "allin" ? "all-in" : a.what}`;
/** The form's hand in the typed notation. */
export function writeTyped(d: TypedDraft): string {
  const head = [`${fmt(d.sb)}/${fmt(d.bb)}`, `${d.size} players`, `${fmt(d.stack)} effective`];
  if (d.tourney) head.push("tournament"); if (d.bbAnte) head.push(`bb ante ${fmt(d.bbAnte)}`); else if (d.ante) head.push(`ante ${fmt(d.ante)}`); if (d.straddle && d.size >= 3) head.push(`${d.straddleSeat ? d.straddleSeat + " " : ""}straddle ${fmt(d.straddle)}`);
  head.push(`hero ${d.hero} ${d.heroCards.replace(/\s+/g, "")}`);
  const out = [head.join(", ")];
  if (d.pre.length) out.push(d.pre.map(say).join(", "));
  const streetLine = (word: string, cards: string, acts: TypedAction[]) => { if (cardsIn(cards).length) out.push(`${word} ${cardsIn(cards).join(" ")}${acts.length ? ": " + acts.map(say).join(", ") : ""}`); };
  streetLine("flop", d.flop, d.flopActs); if (cardsIn(d.flop).length === 3) { streetLine("turn", d.turn, d.turnActs); if (cardsIn(d.turn).length === 1) streetLine("river", d.river, d.riverActs); }
  return out.join("\n");
}
