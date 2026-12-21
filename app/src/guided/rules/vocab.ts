// The words rules are filed under. A rule never stores a phrase such as "donked big on a flush card": it stores term
// ids from this file ("facing:lead", "size:large", "card:flush_completes"), and so does a spot read off a solve. Search
// turns typed words into the same ids. Three things keep this sound as the library grows to hundreds of rules:
//   - ids never change and are never reused; labels and phrases can be reworded freely;
//   - terms form a tree inside a facet ("card:nut_change" is the parent of "card:flush_completes"), so a broad rule is
//     found from a narrow question and the other way round;
//   - an id this file does not know is kept and ignored, never an error, so rules written for a later version still load.

export type FacetId =
  | "players" | "game" | "depth" | "pot" | "seat" | "role" | "street" | "facing" | "play" | "size" | "line"
  | "flop" | "suits" | "card" | "hand" | "tendency" | "opponent" | "idea";

export interface Facet { id: FacetId; label: string; /** one of these at a time describes a spot (a street), or several can hold together (ideas) */ many: boolean; help: string }

export const FACETS: Facet[] = [
  { id: "players", label: "Players in the hand", many: false, help: "Heads-up, three-handed or more." },
  { id: "game", label: "Game", many: false, help: "Cash or tournament." },
  { id: "depth", label: "Stack depth", many: false, help: "Stacks at the start of the hand, in big blinds." },
  { id: "pot", label: "Kind of pot", many: false, help: "How the betting went before the flop." },
  { id: "seat", label: "Your seat", many: false, help: "Acting last (in position) or first (out of position) after the flop." },
  { id: "role", label: "Your part before the flop", many: false, help: "The player who put in the last raise, or the one who called it." },
  { id: "street", label: "Street", many: false, help: "Flop, turn or river." },
  { id: "facing", label: "What you face", many: false, help: "What the other player just did at this decision." },
  { id: "play", label: "The play in question", many: true, help: "What the rule is about doing." },
  { id: "size", label: "Bet size", many: false, help: "The size of the bet in question, against the pot." },
  { id: "line", label: "How earlier streets went", many: true, help: "The betting on the streets before this one." },
  { id: "flop", label: "Kind of flop", many: true, help: "High card, pairing and how connected the flop is." },
  { id: "suits", label: "Suits on the flop", many: false, help: "Three suits, two of one suit, or all one suit." },
  { id: "card", label: "The newest card", many: true, help: "What the turn or river card changed." },
  { id: "hand", label: "Kind of hand", many: true, help: "The hands the rule speaks about." },
  { id: "tendency", label: "What the other player does wrong", many: true, help: "A habit that departs from balanced play." },
  { id: "opponent", label: "Kind of opponent", many: false, help: "A player type, or the pool as a whole." },
  { id: "idea", label: "Idea", many: true, help: "The reasoning a rule rests on." },
];

export interface Term {
  /** "<facet>:<name>", fixed for ever */ id: string;
  label: string;
  /** a broader term of the same facet */ parent?: string;
  /** ways people type it; lower case, whole words. The label's own words always count too. */ phrases?: string[];
  /** the habit of data.ts LEAKS this tendency is solved with, or the profile of PROFILES for an opponent */ solveAs?: string;
}

const t = (id: string, label: string, phrases: string[] = [], extra: Partial<Term> = {}): Term => ({ id, label, phrases, ...extra });

export const TERMS: Term[] = [
  // ---- who is in the hand
  t("players:2", "Heads-up", ["heads up", "hu", "two players", "two handed", "1v1"]),
  t("players:3", "Three players", ["three way", "3 way", "threeway", "three handed", "3 handed", "multiway", "multi way"]),
  t("players:4+", "Four or more players", ["four way", "4 way", "family pot"]),
  t("game:cash", "Cash game", ["cash", "ring game"]),
  t("game:tournament", "Tournament", ["tournaments", "mtt", "sng", "sit and go", "icm"]),
  t("depth:short", "Short stacks (up to 15 bb)", ["short stack", "short stacked", "short", "shallow", "push fold"]),
  t("depth:mid", "Medium stacks (16 to 40 bb)", ["medium stack", "mid stack", "20bb", "25bb", "30bb", "40bb", "20 bb", "25 bb", "30 bb", "40 bb"]),
  t("depth:deep", "Deep stacks (41 to 99 bb)", ["50bb", "60bb", "75bb", "50 bb", "60 bb", "75 bb"]),
  t("depth:100+", "100 bb and deeper", ["100bb", "100 bb", "deep", "deep stacked", "200bb", "200 bb"]),
  t("pot:limped", "Limped pot", ["limp", "limped", "limps", "limper"]),
  t("pot:raised", "Single-raised pot", ["single raised", "srp", "raised pot", "open and call"]),
  t("pot:3bet", "Three-bet pot", ["3bet", "3 bet", "three bet", "3bp", "3bet pot", "reraised pot", "re-raised pot"]),
  t("pot:4bet", "Four-bet pot", ["4bet", "4 bet", "four bet", "4bp"]),
  t("seat:ip", "In position", ["ip", "position", "in position", "button", "btn", "acting last", "last to act"]),
  t("seat:oop", "Out of position", ["oop", "out of position", "first to act", "acting first", "from the blinds", "big blind", "bb"]),
  t("role:raiser", "You raised before the flop", ["preflop raiser", "pfr", "aggressor", "raiser", "opener", "as the raiser"]),
  t("role:caller", "You called before the flop", ["caller", "defender", "preflop caller", "cold caller", "as the caller", "defending"]),
  t("street:flop", "Flop", ["flops"]),
  t("street:turn", "Turn", ["turns", "fourth street"]),
  t("street:river", "River", ["rivers", "fifth street"]),

  // ---- what the other player just did (the decision the rule is about)
  t("facing:nothing", "First to act", ["first in", "opening the action"]),
  t("facing:check", "Checked to you", ["checked to", "checks to", "after a check"]),
  t("facing:bet", "Facing a bet", ["facing a bet", "bets into"]),
  t("facing:cbet", "Facing a continuation bet", ["facing a cbet", "facing c bet", "facing cbet"], { parent: "facing:bet" }),
  t("facing:barrel", "Facing a second or third bet", ["facing a barrel", "double barrel", "triple barrel", "second barrel", "third barrel", "fires again", "keeps betting"], { parent: "facing:bet" }),
  t("facing:lead", "Facing a lead (a bet from the caller, out of turn of the betting)", ["donk", "donks", "donked", "donking", "donk bet", "lead", "leads", "led", "leading", "leads into", "bets into the raiser"], { parent: "facing:bet" }),
  t("facing:probe", "Facing a bet after you checked back", ["probe", "probes", "probed", "probe bet", "stab", "stabs", "stabbed"], { parent: "facing:bet" }),
  t("facing:raise", "Facing a raise", ["facing a raise", "raised", "raises me", "gets raised"]),
  t("facing:checkraise", "Facing a check-raise", ["check raise", "check-raise", "checkraise", "check raised", "check-raised", "xr", "x/r"], { parent: "facing:raise" }),
  t("facing:allin", "Facing an all-in", ["facing a shove", "facing all in", "facing a jam"], { parent: "facing:bet" }),

  // ---- the play a rule is about
  t("play:bet", "Betting", ["bet", "bets", "betting"]),
  t("play:cbet", "Continuation bet", ["cbet", "c bet", "c-bet", "continuation bet", "cbetting"], { parent: "play:bet" }),
  t("play:delayed_cbet", "Betting the turn after checking the flop", ["delayed cbet", "delayed c bet", "delayed continuation bet"], { parent: "play:bet" }),
  t("play:barrel", "Betting again on a later street", ["barrel", "barrels", "barreling", "barrelling", "double barrel", "triple barrel", "fire again"], { parent: "play:bet" }),
  t("play:lead", "Leading into the raiser", ["donk", "donking", "lead", "leading"], { parent: "play:bet" }),
  t("play:probe", "Betting after the raiser checked back", ["probe", "probing", "probe bet", "stab", "stabbing"], { parent: "play:bet" }),
  t("play:bluff", "Bluffing", ["bluff", "bluffs", "bluffing", "bluffed"], { parent: "play:bet" }),
  t("play:value", "Betting for value", ["value bet", "value bets", "value betting", "thin value", "for value", "value"], { parent: "play:bet" }),
  t("play:overbet", "Betting more than the pot", ["overbet", "overbets", "overbetting", "over bet"], { parent: "play:bet" }),
  t("play:check", "Checking", ["check", "checks", "checking", "check back", "checking back", "check behind"]),
  t("play:trap", "Checking a strong hand", ["trap", "trapping", "slowplay", "slow play", "slowplaying"], { parent: "play:check" }),
  t("play:call", "Calling", ["call", "calls", "calling", "defend", "defending", "continue", "continuing"]),
  t("play:bluffcatch", "Calling with a hand that only beats bluffs", ["bluff catch", "bluffcatch", "bluff catching", "bluff catcher", "hero call"], { parent: "play:call" }),
  t("play:float", "Calling to take the pot away later", ["float", "floats", "floating"], { parent: "play:call" }),
  t("play:fold", "Folding", ["fold", "folds", "folding", "give up", "overfold", "over fold"]),
  t("play:raise", "Raising", ["raise", "raises", "raising"]),
  t("play:checkraise", "Check-raising", ["check raise", "check-raise", "checkraise", "check raising", "xr"], { parent: "play:raise" }),
  t("play:bluffraise", "Raising as a bluff", ["bluff raise", "bluff raising", "raise as a bluff"], { parent: "play:raise" }),
  t("play:shove", "Moving all-in", ["shove", "shoving", "jam", "jamming", "all in", "all-in", "push"]),

  // ---- sizes, against the pot
  t("size:small", "Small (up to 40% of the pot)", ["small", "small bet", "small size", "tiny", "quarter pot", "third pot", "1/3", "33%", "25%", "block bet", "blocker bet"]),
  t("size:medium", "Medium (41 to 80%)", ["medium", "half pot", "1/2", "50%", "60%", "2/3", "66%", "75%", "two thirds", "three quarters"]),
  t("size:large", "Large (81 to 120%)", ["large", "big", "big bet", "large size", "pot size", "pot sized", "pot sized bet", "pot bet", "bets pot", "bet pot", "full pot", "pots it", "100%"]),
  t("size:over", "More than the pot", ["overbet", "over bet", "huge", "150%", "200%", "2x pot", "twice the pot"]),
  t("size:allin", "All-in", ["all in", "all-in", "shove", "jam"]),

  // ---- how earlier streets went
  t("line:checked_through", "The street before was checked through", ["checked through", "check check", "checks through", "went check check", "x/x", "check back the turn", "checked back the turn", "check back the flop", "checked back the flop", "checks back flop", "checks back turn", "checks back the flop", "checks back the turn", "check back turn", "check back flop"]),
  t("line:bet_called", "The street before went bet and call", ["bet call", "bet and call", "bet called", "b/c"]),
  t("line:flop_bet_called", "The flop went bet and call", ["cbet called", "flop bet called"], { parent: "line:bet_called" }),
  t("line:two_bets_called", "Flop and turn were both bet and called", ["double barrel called", "two streets", "bet bet"], { parent: "line:bet_called" }),
  t("line:raised", "There was a raise on an earlier street", ["raised earlier", "flop raise", "turn raise"]),

  // ---- the flop
  t("flop:ace_high", "Ace-high flop", ["ace high", "ace-high", "axx"]),
  t("flop:king_high", "King-high flop", ["king high", "king-high", "kxx"]),
  t("flop:queen_high", "Queen-high flop", ["queen high", "queen-high", "qxx"]),
  t("flop:mid_high", "Jack- or ten-high flop", ["jack high", "ten high", "jack-high", "ten-high"]),
  t("flop:low", "Low flop (nine-high or lower)", ["low board", "low flop", "nine high", "eight high", "seven high", "small cards"]),
  t("flop:broadway", "Two or three cards ten or higher", ["broadway", "high cards"]),
  t("flop:paired", "Paired flop", ["paired", "paired board", "pair on board"]),
  t("flop:trips", "Three of a rank on the flop", ["trips on board"], { parent: "flop:paired" }),
  t("flop:unpaired", "Unpaired flop", ["unpaired"]),
  t("flop:connected", "Connected flop", ["connected", "wet", "coordinated", "dynamic", "drawy", "draw heavy"]),
  t("flop:dry", "Disconnected flop", ["dry", "disconnected", "static", "ragged"]),
  t("suits:rainbow", "Three suits", ["rainbow"]),
  t("suits:two_tone", "Two of one suit", ["two tone", "two-tone", "flush draw board", "two suited"]),
  t("suits:monotone", "All one suit", ["monotone", "three suited", "three of a suit", "all one suit"]),

  // ---- what the newest card changed
  t("card:blank", "A card that changes little", ["blank", "brick", "bricks", "bricked", "low card"]),
  t("card:overcard", "A card above everything on the board", ["overcard", "over card", "overcards", "high card comes"]),
  t("card:ace", "An ace", ["ace", "ace comes", "ace falls"], { parent: "card:overcard" }),
  t("card:nut_change", "A card that changes which hands are best", ["nut changing", "nut-changing", "nuts change", "scare card", "scary card", "bad card", "action card", "completes draws", "draw completes", "draws complete"]),
  t("card:flush_completes", "The third card of a suit", ["flush completes", "flush comes in", "flush card", "third of a suit", "completes the flush", "flush gets there", "third spade", "third heart", "third diamond", "third club"], { parent: "card:nut_change" }),
  t("card:four_flush", "The fourth card of a suit", ["four flush", "fourth of a suit", "four to a flush"], { parent: "card:nut_change" }),
  t("card:straight_completes", "A card that completes a straight", ["straight completes", "straight comes in", "straight card", "completes the straight", "four to a straight"], { parent: "card:nut_change" }),
  t("card:pairs_top", "The top card pairs", ["top card pairs", "pairs the top card", "top pair pairs"], { parent: "card:pairs_board" }),
  t("card:pairs_board", "The board pairs", ["board pairs", "pairs the board", "paired turn", "paired river", "pairing card"], { parent: "card:nut_change" }),
  t("card:flush_draw", "The second card of a suit", ["brings a flush draw", "flush draw comes", "second of a suit", "backdoor comes in"]),

  // ---- hands
  t("hand:nuts", "The best hands", ["nuts", "nutted", "monsters", "very strong"]),
  t("hand:strong", "Strong made hands (two pair or better)", ["strong hand", "strong hands", "two pair", "set", "sets", "trips", "straight", "flush", "full house"]),
  t("hand:top_pair", "Top pair", ["top pair", "tp", "tptk", "overpair", "overpairs"]),
  t("hand:medium", "Middling made hands", ["middle pair", "second pair", "medium strength", "marginal", "showdown value", "weak pair", "low pair", "underpair", "pocket pair"]),
  t("hand:ace_high", "Ace high with no pair", ["ace high hand", "a high"]),
  t("hand:draw", "Draws", ["draw", "draws", "flush draw", "straight draw", "open ender", "gutshot", "combo draw"]),
  t("hand:missed_draw", "Draws that missed", ["missed draw", "missed draws", "busted draw", "busted draws"], { parent: "hand:air" }),
  t("hand:air", "Hands with nothing", ["air", "nothing", "no pair", "trash", "weak hands", "junk"]),
  t("hand:blocker", "Hands that hold a key card", ["blocker", "blockers", "blocks the nuts", "nut blocker"]),

  // ---- what the other player does wrong
  t("tendency:folds_too_much", "Folds too often", ["overfold", "overfolds", "over folds", "folds too much", "folds too often", "fit or fold", "gives up", "too tight", "underdefends", "under defends"], { solveAs: "folds_too_much" }),
  t("tendency:calls_too_much", "Calls too often", ["calls too much", "calls too often", "calling station", "station", "sticky", "never folds", "does not fold", "doesn't fold", "pays off", "underfolds", "under folds"], { solveAs: "calls_too_much" }),
  t("tendency:rarely_raises", "Raises too rarely", ["never raises", "rarely raises", "does not raise", "doesn't raise", "passive facing bets", "under raises", "underbluffs raises"], { solveAs: "never_raises" }),
  t("tendency:no_bluffs", "Bets are too value-heavy", ["underbluff", "underbluffs", "under bluffs", "underbluffed", "does not bluff", "doesn't bluff", "never bluffs", "value heavy", "value oriented", "too value oriented", "always has it", "honest"], { solveAs: "no_bluffs" }),
  t("tendency:bluffs_too_much", "Bluffs too often", ["overbluff", "overbluffs", "over bluffs", "overbluffed", "bluffs too much", "bluffy", "too many bluffs", "spewy"]),
  t("tendency:bets_too_much", "Bets too often when checked to", ["bets too much", "stabs too much", "bets whenever checked to", "bets when checked to", "bets every time", "always stabs", "too aggressive", "overly aggressive", "always bets"], { solveAs: "bets_too_much" }),
  t("tendency:passive", "Bets too rarely", ["passive", "too passive", "checks too much", "rarely bets", "misses value", "does not bet"], { solveAs: "passive" }),

  // ---- who
  t("opponent:pool", "The pool as a whole", ["pool", "population", "the field", "most players", "typical player", "average player", "unknown player"]),
  t("opponent:loose_rec", "Recreational player", ["rec", "recreational", "fish", "whale", "fun player", "weak player"], { solveAs: "loose_rec" }),
  t("opponent:station", "Calling station", ["calling station", "station"], { solveAs: "station" }),
  t("opponent:nit", "Nit", ["nit", "nitty", "rock", "tight passive", "tight player"], { solveAs: "nit" }),
  t("opponent:maniac", "Maniac", ["maniac", "lag", "loose aggressive", "aggro", "wild"], { solveAs: "maniac" }),
  t("opponent:regular", "Solid regular", ["reg", "regular", "tag", "good player", "solid player", "strong player"]),

  // ---- the reasoning
  t("idea:price", "The price of a bet and how often it must work", ["pot odds", "price", "break even", "breakeven", "mdf", "minimum defence", "minimum defense", "alpha", "fold equity"]),
  t("idea:showdown_value", "What a hand wins by checking", ["showdown value", "sdv"]),
  t("idea:range_advantage", "Who has the better range overall", ["range advantage", "equity advantage"]),
  t("idea:nut_advantage", "Who has more of the best hands", ["nut advantage", "nuts advantage", "capped", "uncapped", "capped range"]),
  t("idea:polar", "Betting only the best hands and bluffs", ["polar", "polarised", "polarized", "polarity"]),
  t("idea:merged", "Betting a wide run of good hands", ["merged", "linear", "merge"]),
  t("idea:protection", "Betting so worse hands cannot see cards cheaply", ["protection", "equity denial", "deny equity", "charging draws"]),
  t("idea:blockers", "Holding cards the other player needs", ["blocker effects", "card removal"]),
  t("idea:plan_ahead", "A play made for the sake of a later street", ["planning", "set up", "sets up", "later streets", "future streets", "implied odds"]),
];

const BY_ID = new Map(TERMS.map((x) => [x.id, x]));
export const term = (id: string): Term | undefined => BY_ID.get(id);
export const facetOf = (id: string): FacetId => id.slice(0, id.indexOf(":")) as FacetId;
export const facet = (id: FacetId): Facet | undefined => FACETS.find((f) => f.id === id);
export const labelOf = (id: string): string => term(id)?.label ?? id.slice(id.indexOf(":") + 1).replace(/_/g, " ");

/** A term and every broader term above it, nearest first. */
export function upFrom(id: string): string[] {
  const out: string[] = []; let at: string | undefined = id; const seen = new Set<string>();
  while (at && !seen.has(at)) { out.push(at); seen.add(at); at = term(at)?.parent; }
  return out;
}
/** How one term bears on another of the same facet: 1 the same, 0.85 when the rule's term is broader than what was
 *  asked (the rule covers it), 0.6 when the rule's term is narrower (it is one case of what was asked), 0 otherwise. */
export function kinship(asked: string, ruleHas: string): number {
  if (asked === ruleHas) return 1;
  if (upFrom(asked).includes(ruleHas)) return 0.85;
  if (upFrom(ruleHas).includes(asked)) return 0.6;
  return 0;
}
