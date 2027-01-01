// Thin wrapper over the Study backend. Inside the desktop app it uses Tauri's
// invoke; in a plain browser (development/testing) it talks to a local dev server.
import { tracked } from "./activity";
import { whileWorking } from "./working";
import { invoke } from "@tauri-apps/api";
import * as me from "./api";

const inTauri = () => typeof window !== "undefined" && "__TAURI_IPC__" in window;
const DEV_URL = "http://127.0.0.1:8765";

// Which result tab a call is for. Each tab holds its own solve in the backend; slot 0 is for work
// that is not shown in a tab. `apiFor` sets it around a call, and `call` reads it before its first
// wait, so calls from different tabs cannot get mixed up.
let slotNow = 0;
const call = <T>(cmd: string, args0: Record<string, unknown> = {}): Promise<T> => tracked(cmd, () => call0<T>(cmd, args0));
async function call0<T>(cmd: string, args0: Record<string, unknown> = {}): Promise<T> {
  const args = { slot: slotNow, ...args0 };
  if (inTauri()) return (await invoke(cmd, args)) as T;
  const res = await fetch(`${DEV_URL}/${cmd}`, { method: "POST", body: JSON.stringify(args) });
  const text = await res.text();
  if (!res.ok) throw new Error(text);
  return JSON.parse(text) as T;
}

export interface Leak { player: number; street: string; effect: string; strength: number }
/** Prize-money setup, in the same chip units as the spot's pot and stack. */
export interface IcmSpec { payouts: number[]; oop_stack: number; ip_stack: number; others: number[]; bounties?: number[]; bounty_paid_pct?: number; bounty_added_pct?: number }
export interface StudySpec {
  oop_range: string; ip_range: string; board: string; pot: number; stack: number;
  oop_flop_bet: string; ip_flop_bet: string; turn_bet: string; river_bet: string; raise: string; /** raises on the river when they differ ("a": all-in only) */ river_raise?: string;
  /** an early look: stop once within this percent of the pot (and `early_after_secs` have passed), to be taken on with studyContinue */ early_pct?: number; early_after_secs?: number;
  /** the smallest legal opening bet in chips (the big blind); 0 or absent = none */
  min_bet?: number;
  allin_threshold: number; accuracy_pct: number; max_iter: number; leaks: Leak[]; threads: number; low_memory: boolean; freeze_rest: boolean; confidence: number;
  /** sizes the first player may lead with after calling on the street before; empty: the ordinary bet sizes */
  turn_lead?: string; river_lead?: string;
  /** rake: percent of the pot, and the cap in chips */
  rake_pct?: number; rake_cap?: number;
  /** hand-made changes to the bet tree, in order: "-X-B13" takes a line out, "+X-B20" adds a bet */
  tree_edits?: string[];
  /** hands folded before the flop by players no longer in the hand (at most 4) */
  folded_ranges?: string[];
}
export interface TreeAction { code: string; kind: string; amount: number; ends: boolean }
export interface TreeLook { actions: TreeAction[]; over: boolean; street: string; player: number; pot: number; street_bets: [number, number]; bets: [number, number]; stack: number; lines: number }
export const studyTreeLook = (spec: StudySpec, line: string[]) => call<TreeLook>("study_tree_look", { spec, line });
export interface StudySummary {
  /** an early look: the solve stopped short of its accuracy on purpose and is to be taken on */
  early?: boolean;
  /** lock sets whose solves are put aside and can be shown again without solving */
  shelf?: number[];
  base_ev: [number, number]; base_expl_pct: number; base_secs: number;
  locked: boolean; locked_ev: [number, number]; locked_expl_pct: number; locked_secs: number;
  locked_nodes: number; memory_mb: number; swap_mode: boolean; error: string | null;
  /** iterations the normal solve has run; whether the user stopped it early; whether it can be taken further */
  base_iters?: number; stopped?: boolean; can_continue?: boolean;
  /** set when the solve played for prize money: shares of the prize pool in percent, [out of position, in position] */
  icm?: { base_share: [number, number]; locked_share: [number, number]; split: [number, number]; give_up: [number, number]; pct_per_chip?: number } | null;
  /** set when the locks sit on one turn of a library file: that turn's values (file chips, at the start of the turn) normally and with the locks */
  turn_lock?: { flop: number[]; card: string; pot: number; base_ev: [number, number]; locked_ev: [number, number]; secs: number; expl_pct: number; base_expl_pct: number } | null;
}
export interface Cell { full?: number; reach?: number; weight: number; freqs: number[]; equity: number; ev: number }
export interface Bucket { name: string; share: number; freqs: number[] }
export interface NodeView {
  kind: "player" | "chance" | "terminal"; player: number; board: string[]; pot: number;
  bets: [number, number]; stack: number; actions: string[]; action_amounts: number[];
  action_freqs: number[]; grid: Cell[]; buckets: Bucket[]; ev: [number, number];
  equity: [number, number]; cards: [string, number][]; locked: boolean; range_combos: [number, number];
  combos: Combo[]; curves: [number, number][][];
  /** the other player's range at a decision (no action mix) */
  other_grid?: Cell[];
}
export interface Combo { hand: string; cell: number; weight: number; freqs: number[]; equity: number; ev: number }

export const studySolve = (spec: StudySpec) => call<StudySummary>("study_solve", { spec });
/** Bet sizes chosen by a first, rough solve with a wide menu. `used`: per player [first to act, other], [size in percent of pot, how often used]. */
export interface SizePick { street: string; overrides: Partial<StudySpec>; used: [number, number][][]; chosen: number[][]; secs: number; expl_pct: number; memory_mb: number }
export const studyPickSizes = (spec: StudySpec, offered: number[], keep: number, maxMemoryMb: number) => call<SizePick>("study_pick_sizes", { spec, offered, keep, maxMemoryMb });
export const studyContinue = (spec: StudySpec, accuracyPct: number, moreIters: number, keepViews = false) => call<StudySummary>("study_continue", { spec, accuracyPct, moreIters, keepViews });
/** what a request gets while an early look is being sharpened and it asks for more than the first street */
export const SHARPENING = "early look";
export const studyProgress = () => call<[number, number, number, number]>("study_progress");
export const studyCancel = () => call<void>("study_cancel");
export const studyMemory = (spec: StudySpec) => call<[number, number]>("study_memory_estimate", { spec });
/** the two ranges arriving at a point of the solve, as range text [first to act, last to act], to start a new spot from */
export const studyRanges = (which: "base" | "locked", history: number[]) => call<[string, string]>("study_ranges", { which, history });
export const studyNode = (which: "base" | "locked", history: number[]) =>
  call<NodeView>("study_node", { which, history });
export const cpuThreads = () => call<number>("cpu_threads");
export const systemMemory = () => call<[number, number]>("memory");

export interface HandView { player: number; acting: boolean; in_range: boolean; blocked: boolean; freqs: number[]; equity: number; ev: number }
export const studyHand = (which: "base" | "locked", history: number[], player: number, hand: string) =>
  call<HandView>("study_hand", { which, history, player, hand });
/** One thing that happened after the flop in a hand being reviewed. Amounts are in the solve's chips. */
export type ReviewStep = { kind: "action"; who: number; verb: "fold" | "check" | "call" | "bet" | "raise"; to: number } | { kind: "card"; card: string };
export interface ReviewRow { history: number[]; street: string; board: string[]; pot: number; hero: boolean; actions: string[]; amounts: number[]; chosen: number; played_as: string | null; freqs: number[]; evs: number[]; best: number; loss: number }
export interface Review { rows: ReviewRow[]; total_loss: number; stopped: string | null }
export const studyReview = (which: "base" | "locked", hero: number, hand: string, steps: ReviewStep[]) => call<Review>("study_review", { which, hero, hand, steps });
// ---- the trainer: hands dealt through the solve on screen
export interface DrillDeal { hero_hand: string; villain_hand: string }
export interface DrillEvent { kind: "action" | "card"; who: number; label: string; amount: number; card: string; index: number }
/** What each action is worth for one exact hand at one decision, in the solve's chips. */
export interface DrillPrice { actions: string[]; amounts: number[]; freqs: number[]; evs: number[]; best: number; hand_weight: number; /** the share of the whole range the solve brings here (studyDrillPrice only) */ reach: number }
export interface DrillStep {
  history: number[]; events: DrillEvent[]; board: string[]; street: string; pot: number; bets: [number, number]; stack: number;
  price: DrillPrice | null;
  /** "fold_hero" | "fold_villain" | "showdown" | "unsolved" when the hand is over */
  over: string | null; result: string; note: string;
  /** a library file: the line whose turn has to be solved (studyTurn) before the hand can go on */
  need_turn: number[] | null;
}
/** Deals both players a hand at the decision `start`, as often as the solve has each hand there. `seed`: a whole number under 2^53. */
/** `hand`: the player's hand when it is chosen ("AhKd") and not dealt. */
export const studyDrillDeal = (which: "base" | "locked", start: number[], hero: number, seed: number, hand = "") => call<DrillDeal>("study_drill_deal", { which, start, hero, seed, hand });
/** Plays the solve on from `history` until it is `hero`'s turn or the hand ends. The same seed and line give the same cards and actions. */
export const studyDrillStep = (which: "base" | "locked", history: number[], hero: number, heroHand: string, villainHand: string, seed: number) => call<DrillStep>("study_drill_step", { which, history, hero, heroHand, villainHand, seed });
export const studyDrillPrice = (which: "base" | "locked", history: number[], hand: string) => call<DrillPrice>("study_drill_price", { which, history, hand });
export const studyRangeGrid = (range: string) => call<number[]>("study_range_grid", { range });

// hand-made locks and the saved-solve library
export interface ManualLock { history: number[]; cells: number[]; /** exact hands ("AhKd"): a selection that can split a chart square; used in place of `cells` when given */ hands?: string[]; freqs: number[]; label?: string; /** kept in the list but left out of the next solve */ off?: boolean }
export interface LibraryEntry { id: string; name: string; saved_at: number; kind: "two" | "three" | "flop"; bytes: number; summary: StudySummary | null; confidence: number; meta: Record<string, unknown> }
export const studyRelock = (spec: StudySpec, locks: ManualLock[]) => call<StudySummary>("study_relock", { spec, locks: locks.map((l) => ({ history: l.history, cells: l.cells, hands: l.hands ?? [], freqs: l.freqs })) });
/** Puts the locked solve on screen aside under a lock set's number, so another set can be solved or shown. */
export const studyShelve = (id: number) => call<StudySummary>("study_shelve", { id });
/** Shows a lock set's solve that was put aside; `keep` puts the one on screen aside first. */
export const studyUnshelve = (id: number, keep?: number) => call<StudySummary>("study_unshelve", { id, ...(keep ? { keep } : {}) });
/** Drops a lock set's solve that was put aside. */
export const studyUnshelf = (id: number) => call<StudySummary>("study_unshelf", { id });
export const libraryEntries = () => call<LibraryEntry[]>("library_entries");
export const libraryRemove = (id: string) => call<void>("library_remove", { id });
export const librarySaveTwo = (name: string, meta: Record<string, unknown>) => call<LibraryEntry>("library_save_two", { name, meta });
export const librarySaveThree = (name: string, meta: Record<string, unknown>) => call<LibraryEntry>("library_save_three", { name, meta });
export const libraryOpenTwo = (id: string) => call<LibraryEntry>("library_open_two", { id });
/** Puts a stored three-player solve on the three-player screen; answers with its summary (see api3 Summary3). */
export const libraryOpenThree = <T>(id: string) => call<T>("library_open_three", { id });

// library files: a flop solve small enough to share; turns are solved when a card is picked
/** How a turn solved from a library file went. Chips are the file's own. `stored_*`: what the whole solve said about the same card. */
export interface TurnSolve { card: string; secs: number; iterations: number; expl_pct: number; pot: number; ev: [number, number]; stored_ev: [number, number]; bet: number; stored_bet: number }
export interface CardNote { id: number; ev: [number, number]; equity: [number, number]; bet: number }
/** `studyNode` and `studyHand` fail with this when a library file's turn card has not been solved yet. */
export const TURN_NOT_SOLVED = "TURN_NOT_SOLVED";
export const libraryShare = (name: string, meta: Record<string, unknown>) => call<LibraryEntry>("library_share", { name, meta });
export const libraryExportFile = (id: string) => call<number[]>("library_export_file", { id });
/** One flop of a pack: a folder of library files made by a sweep (one spot over many flops). */
export interface PackFlop { /** each play's share at the first decision and at the one after a check: ["check", 0.4], ["bet0.33", 0.6] */ first_plays?: [string, number][]; second_plays?: [string, number][]; flop: string; file: string; bytes: number; accuracy_pct: number; weight: number; height: string; pairing: string; suits: string; connected: string; first_bets: number; second_bets: number; first_player: string; second_player: string; equity: [number, number]; ev_bb: [number, number]; present: boolean }
export interface Pack { id: string; path: string; name: string; title: string; detail: string; players: string[]; flops: PackFlop[]; found: boolean;
  /** for a pack made from a preflop chart: the chart's stack and ante, and the play before the flop as the chart writes it ("SB raise 2 > BB call") */
  stack_bb?: number; ante_bb?: number; preflop_line?: string }
export const libraryPacks = () => call<Pack[]>("library_packs");
export const libraryPackAdd = (path: string) => call<Pack[]>("library_pack_add", { path });
/** A ready-made pack the program can fetch from the project's pages when asked. */
export interface PackOffer { file: string; title: string; megabytes: number; flops: number; installed: boolean }
export const libraryPackOffers = () => call<PackOffer[]>("library_pack_offers");
export const libraryPackFetch = (file: string) => call<Pack[]>("library_pack_fetch", { file });
/** [bytes so far, bytes in all] for the pack being fetched */
export const libraryPackFetchProgress = () => call<[number, number]>("library_pack_fetch_progress");
export const libraryPackFetchCancel = () => call<void>("library_pack_fetch_cancel");
export const libraryPackRemove = (id: string) => call<Pack[]>("library_pack_remove", { id });
export const libraryPackEntry = (id: string, file: string) => call<LibraryEntry>("library_pack_entry", { id, file });
export const libraryImportFile = (bytes: number[], fileName: string) => call<LibraryEntry>("library_import_file", { bytes, fileName });
export const studyTurn = (history: number[], accuracyPct: number, maxSeconds: number, threads: number) => call<TurnSolve | null>("study_turn", { history, accuracyPct, maxSeconds, threads });
export const studyCards = (history: number[]) => call<CardNote[]>("study_cards", { history });
export const studyTurnNote = (history: number[]) => call<TurnSolve | null>("study_turn_note", { history });

// ---- simpler strategies
export interface RareLine { edit: string; label: string; player: number; street: string; used: number; reached: number }
/** The bets and raises the solve on screen takes less than `threshold` (0 to 1) of the time at their decision. */
export const studyRareLines = (threshold: number) => call<RareLine[]>("study_rare_lines", { threshold });

// ---- range against range, no solving
export interface EquitySide { equity: number; combos: number; hands: Combo[]; curve: [number, number][] }
export const equityCount = (rangeA: string, rangeB: string, board: string) => call<[EquitySide, EquitySide]>("equity_count", { rangeA, rangeB, board });

// ---- result tabs
// An early look being sharpened: which tabs have one under way. Anything that starts another solve stops it first.
const sharpRunning = new Map<number, { work: Promise<unknown>; stop: () => Promise<unknown> }>();
/** Notes a sharpening under way on one result tab, and how to stop it (two- and three-player solves stop differently). */
export function noteSharpening(slot: number, work: Promise<unknown>, stop: () => Promise<unknown> = studyCancel) {
  sharpRunning.set(slot, { work, stop });
  const done = () => { if (sharpRunning.get(slot)?.work === work) sharpRunning.delete(slot); };
  work.then(done, done);
}
export const sharpeningNow = (slot?: number) => (slot === undefined ? sharpRunning.size > 0 : sharpRunning.has(slot));
/** Stops every sharpening under way and waits until each has put its solve back. What it had reached is kept. */
export async function stopSharpening() {
  if (!sharpRunning.size) return;
  const all = [...sharpRunning.values()];
  for (const x of all) { try { await x.stop(); } catch { /* it will finish by itself */ } }
  await Promise.allSettled(all.map((x) => x.work));
}
type Fns = typeof import("./api");
/** The same functions as this module, each addressed to one result tab's solve. */
// the calls that replace or extend a tab's solve, and how a page that has to wait for one says it
const WORK: Record<string, string> = { studyPickSizes: "having its bet sizes picked by a rough solve", studySolve: "being solved again", studyContinue: "being solved further", studyRelock: "being solved again with a lock", studyTurn: "having a card solved exactly" };
export function apiFor(slot: number): Fns {
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(me)) {
    out[k] = typeof v !== "function" ? v : (...a: unknown[]) => {
      const run = () => { const before = slotNow; slotNow = slot; try { return (v as (...x: unknown[]) => unknown)(...a); } finally { slotNow = before; } };
      if (!WORK[k]) return run();
      // one solve at a time: an early look being sharpened (in this tab or another) keeps what it has reached and makes way
      const itself = k === "studyContinue" && a[3] === true;
      return whileWorking(slot, WORK[k], itself || !sharpeningNow() ? run() : stopSharpening().then(run));
    };
  }
  return out as Fns;
}
/** Puts a tab's solve aside on disk to free its memory; it comes back by itself when read. */
export const slotPark = (slot: number) => call<void>("slot_park", { slot });
/** Frees a tab's solve and deletes its files. */
export const slotDrop = (slot: number) => call<void>("slot_drop", { slot });
