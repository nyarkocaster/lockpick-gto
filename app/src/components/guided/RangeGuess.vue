<template>
  <!-- After the plays of a hand have run to one of your decisions: what does the other player hold here? Painted on
       the chart in three steps and set against what the solve has left of each hand. -->
  <div class="flex-1 min-h-0 grid gap-2" :class="narrow ? 'grid-cols-1 overflow-y-auto content-start' : 'grid-cols-[minmax(0,1fr)_19rem]'" data-rangeguess>
    <section class="min-h-0 min-w-0 border border-rule bg-surface p-4 overflow-y-auto flex flex-col">
      <div v-if="error" class="text-sm" role="alert"><b class="text-danger">{{ error }}</b> <button class="underline font-bold ml-2" @click="next">Try again</button></div>
      <div v-else-if="!q" class="h-full flex items-center justify-center text-sm text-muted" role="status">Playing out a hand…</div>
      <div v-else :key="`q${qid}`" class="rg-wrap">
        <div class="min-w-0">
          <p class="text-sm text-muted" data-rg-line>{{ q.line }}</p>
          <div class="mt-2 flex items-center gap-4 flex-wrap">
            <div class="flex gap-1.5"><PlayingCard v-for="i in 5" :key="i" look="table" size="lg" :card="showBoard(q.board)[i - 1] ?? ''" /></div>
            <div class="text-base"><div><b>{{ names[hero] }}</b> to act</div><div class="tabular-nums text-muted">Pot {{ fmt(q.pot) }}</div></div>
          </div>
          <h2 class="mt-4 font-display font-extrabold text-2xl leading-snug" data-rg-question>What does {{ names[q.villain] }} still hold here?</h2>
          <p class="text-sm text-muted">The chart starts as the range {{ names[q.villain] }} began the spot with. Repaint the hands that have left it: <b>has it</b> is two thirds of the hand or more still there, <b>sometimes</b> is a tenth to two thirds, <b>does not</b> is under a tenth.</p>
          <div class="mt-3 flex flex-wrap items-center gap-2" role="group" aria-label="What to paint with">
            <button v-for="l in LEVELS" :key="l" class="brush" :class="[brush === l ? 'brush-on' : '', `lv-${l}`]" :aria-pressed="brush === l" :disabled="!!score" :data-rg-brush="l" @click="brush = l"><span class="key">{{ 3 - l }}</span><i></i>{{ LEVEL_NAME[l] }}</button>
            <span class="flex-1"></span>
            <button v-if="!score" class="rg-btn" title="Back to the range the spot began with" @click="reset">Start again</button>
          </div>
          <div class="rg-grid mt-2" :class="score ? 'rg-done' : ''" role="grid" aria-label="The other player's range to paint" data-rg-grid @pointerleave="down = false">
            <button v-for="(c, i) in q.cells" :key="i" class="sq" role="gridcell" :disabled="!c.asked || !!score"
              :class="[c.asked ? `lv-${shownLevel(i)}` : 'sq-out', score ? `sq-${score.marks[i]}` : '']" :style="truthStyle(i)" :data-rg-sq="name(i)" :title="tip(i)"
              @pointerdown.prevent="down = true; put(i)" @pointerenter="down && put(i)" @pointerup="down = false">{{ name(i) }}</button>
          </div>
          <div class="mt-2 flex flex-wrap items-center gap-2 text-sm">
            <template v-if="!score">
              <span class="text-muted tabular-nums" data-rg-count>{{ changed }} square{{ changed === 1 ? "" : "s" }} changed from the starting range</span>
              <button class="rg-btn rg-go ml-auto" data-rg-check @click="check">Check it <span class="key">Enter</span></button>
            </template>
            <template v-else>
              <label class="flex items-center gap-1.5"><input v-model="truth" type="checkbox" class="accent-felt" data-rg-truth /> Show what the solve has left of each hand</label>
              <button v-if="canShow" class="rg-btn ml-auto" @click="$emit('show', q.history)">Open this decision in the result</button>
              <button class="rg-btn rg-go" :class="canShow ? '' : 'ml-auto'" data-rg-next @click="next">Next hand <span class="key">Enter</span></button>
            </template>
          </div>
        </div>
      </div>
    </section>

    <aside class="min-h-0 overflow-y-auto border border-rule bg-surface p-3 text-sm" data-rg-side>
      <template v-if="score && q">
        <h3 class="font-bold">How close</h3>
        <div class="mt-1 font-display font-extrabold text-3xl tabular-nums" data-rg-score>{{ Math.round(score.pct * 100) }}%</div>
        <div class="text-xs text-muted">of the range placed right, a near miss counting half</div>
        <div class="mt-2 grid grid-cols-2 gap-x-3 gap-y-0.5 tabular-nums">
          <span>Right</span><span class="text-right font-bold">{{ score.right }} of {{ score.squares }}</span>
          <span>One step out</span><span class="text-right font-bold">{{ score.near }}</span>
          <span>Has it against does not</span><span class="text-right font-bold">{{ score.wrong }}</span>
          <span title="The share of the starting range that has gone by this point">Range gone since the start</span><span class="text-right font-bold">{{ Math.round(q.moved * 100) }}%</span>
        </div>
        <p class="mt-2 text-xs text-muted">On the chart: a moss edge is right, a gold edge is one step out, a rust edge is the wrong way round. Hover a square for how much of the hand is left.</p>
        <template v-if="score.misses.length">
          <h3 class="mt-3 font-bold">The heaviest misses</h3>
          <ul class="mt-1 space-y-1" data-rg-misses>
            <li v-for="m in score.misses.slice(0, 8)" :key="m.cell" class="leading-snug"><b>{{ name(m.cell) }}</b>: painted “{{ LEVEL_NAME[m.painted].toLowerCase() }}”; {{ Math.round(m.now * 100) }}% of it is left.</li>
          </ul>
        </template>
        <p v-else class="mt-3 font-bold">Every square is right.</p>
      </template>
      <template v-else>
        <h3 class="font-bold">What the other player holds</h3>
        <p class="mt-1">A hand is played out the way the solve plays it, up to one of your decisions. Every play the other player made took hands out of their range. Paint what is left.</p>
        <p class="mt-2 text-muted">Hands they never held, or that the board rules out, are greyed and not part of the painting.{{ q?.relative ? " With three players the shares are set against the hand they hold most." : "" }}</p>
        <p class="mt-2 text-xs text-muted">Keys: 1 has it, 2 sometimes, 3 does not; Enter checks and goes on.</p>
      </template>
      <h3 class="mt-3 font-bold">This session</h3>
      <div class="mt-1 grid grid-cols-2 gap-x-3 gap-y-0.5 tabular-nums">
        <span>Ranges painted</span><span class="text-right font-bold" data-rg-asked>{{ asked }}</span>
        <span>Placed right, on average</span><span class="text-right font-bold">{{ asked ? Math.round((sumPct / asked) * 100) + "%" : "–" }}</span>
      </div>
    </aside>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import PlayingCard from "./PlayingCard.vue";
import type * as Api from "../../guided/api";
import type { PEngine } from "../../guided/practice";
import { asYou, showBoard, SUIT_SYMBOL } from "../../guided/data";
import { cellName } from "../../guided/chartPaint";
import { logDecision } from "../../guided/progress";
import { guessCells, levelOf, moved, scoreGuess, sharesOf, LEVEL_NAME, type CellLike, type GuessCell, type GuessScore, type Level } from "../../guided/rangeGuess";

const props = defineProps<{ engine: PEngine; which: "base" | "locked"; hero: number; names: string[]; fmt: (chips: number) => string; narrow?: boolean; canShow?: boolean; active?: boolean }>();
defineEmits<{ (e: "show", history: number[]): void }>();

type View = Api.NodeView & { other_grids?: { player: number; grid: CellLike[] }[]; folded?: boolean[]; invested?: number[] };
interface Question { history: number[]; line: string; board: string[]; pot: number; villain: number; cells: GuessCell[]; moved: number; relative: boolean }
const LEVELS: Level[] = [2, 1, 0];
const q = ref<Question | null>(null); const error = ref(""); const qid = ref(0);
const painted = ref<number[]>([]); const brush = ref<Level>(0); const down = ref(false);
const score = ref<GuessScore | null>(null); const truth = ref(false);
const asked = ref(0); const sumPct = ref(0);
const STREET = ["flop", "turn", "river"];
const card = (c: string) => (c[0] === "T" ? "10" : c[0]) + (SUIT_SYMBOL[c[1]] ?? c[1]);
const name = (i: number) => cellName(Math.floor(i / 13), i % 13);

/** a player's squares at a point of the solve: their own when they are the one deciding, otherwise the "other player" ones */
const gridOf = (v: View, player: number): CellLike[] | null => (v.player === player ? v.grid : v.other_grids ? v.other_grids.find((g) => g.player === player)?.grid ?? null : v.other_grid ?? null);

async function find(): Promise<Question | null> {
  const node = props.engine.node; if (!node) throw new Error("This result cannot be read for the drill.");
  const root = (await node(props.which, [])) as View;
  let fallback: Question | null = null;
  for (let tries = 0; tries < 16; tries++) {
    const history: number[] = []; const said: string[] = []; let start = ""; let lastOpp = -1;
    for (let depth = 0; depth < 10; depth++) {
      const v = (await node(props.which, history)) as View;
      if (!start) start = `${STREET[Math.max(0, v.board.length - 3)][0].toUpperCase() + STREET[Math.max(0, v.board.length - 3)].slice(1)} ${showBoard(v.board).map(card).join(" ")}`;
      if (v.kind === "chance") { if (!v.cards.length) break; const c = v.cards[Math.floor(Math.random() * v.cards.length)]; history.push(c[1]); said.push(`${STREET[Math.min(2, v.board.length - 2)]} ${/^[2-9TJQKA][shdc]$/.test(c[0]) ? card(c[0]) : c[0]}`); continue; }
      if (v.kind !== "player") break;
      if (v.player === props.hero && lastOpp >= 0 && !v.folded?.[lastOpp] && v.actions.length > 1) {
        const a = gridOf(root, lastOpp), b = gridOf(v, lastOpp);
        if (a && b) {
          const s0 = sharesOf(a), s1 = sharesOf(b);
          const cells = guessCells(s0.shares, s1.shares, v.grid.map((c) => c.full ?? 0)); const gone = moved(cells);
          // worth painting once a fair part of the range has left; deeper points are asked too
          if (gone >= 0.12 && cells.filter((c) => c.asked).length >= 12) {
            const cand: Question = { history: [...history], line: asYou(`${start}${said.length ? " · " + said.join(", ") : ""}`), board: v.board, pot: v.invested ? v.pot : v.pot + Math.abs(v.bets[0] - v.bets[1]), villain: lastOpp, cells, moved: gone, relative: s0.relative || s1.relative };
            fallback ??= cand;
            if (Math.random() < 0.6) return cand;
          }
        }
      }
      let r = Math.random(), i = 0; for (; i < v.actions.length - 1; i++) { r -= v.action_freqs[i]; if (r <= 0) break; }
      const w = v.actions[i];
      said.push(`${props.names[v.player]} ${/^Check/.test(w) ? "checks" : /^Call/.test(w) ? "calls" : /^Fold/.test(w) ? "folds" : /^All-in/.test(w) ? "goes all-in" : /^Raise/.test(w) ? `raises to ${props.fmt(v.action_amounts[i])}` : `bets ${props.fmt(v.action_amounts[i])}`}`);
      if (v.player !== props.hero && !/^Fold/.test(w)) lastOpp = v.player;
      history.push(i);
    }
    if (fallback && tries >= 6) return fallback;
  }
  return fallback;
}
const startPaint = (cells: GuessCell[]) => cells.map((c) => (c.asked ? levelOf(c.start) : -1));
let run = 0;
async function next() {
  const mine = ++run; q.value = null; error.value = ""; score.value = null; truth.value = false;
  try {
    const found = await find(); if (mine !== run) return;
    if (!found) { error.value = `No point was found in this solve where ${props.names[props.hero]} decides after the other player's range has changed enough to be worth painting. Try the other seat under “Play as”.`; return; }
    q.value = found; painted.value = startPaint(found.cells); brush.value = 0; qid.value += 1;
  } catch (e) { if (mine === run) error.value = String((e as Error).message ?? e).replace(/^Error: /, ""); }
}
function put(i: number) { const c = q.value?.cells[i]; if (!c?.asked || score.value) return; const n = [...painted.value]; n[i] = brush.value; painted.value = n; }
function reset() { if (q.value && !score.value) painted.value = startPaint(q.value.cells); }
const changed = computed(() => { const c = q.value?.cells ?? []; const s = startPaint(c); return painted.value.reduce((t, p, i) => t + (c[i]?.asked && p !== s[i] ? 1 : 0), 0); });
function check() {
  const x = q.value; if (!x || score.value) return;
  const s = scoreGuess(x.cells, painted.value); score.value = s; asked.value += 1; sumPct.value += s.pct;
  logDecision({ street: STREET[Math.max(0, x.board.length - 3)], grade: s.pct >= 0.8 ? "best" : "mistake", bb: 0, kind: "range" });
}
const shownLevel = (i: number) => Math.max(0, painted.value[i] ?? 0);
/** with the answer asked for: each square filled by how much of the hand the solve has left */
function truthStyle(i: number) { const c = q.value?.cells[i]; if (!c?.asked || !score.value || !truth.value) return {}; return { "--h": `${Math.round(c.now * 100)}%` }; }
function tip(i: number) { const c = q.value?.cells[i]; if (!c) return ""; if (!c.asked) return `${name(i)}: ${c.combos > 0 ? "not in the range the spot began with" : "ruled out by the board"}`; return score.value ? `${name(i)}: ${Math.round(c.now * 100)}% of it is left (${Math.round(c.start * 100)}% at the start)` : name(i); }

function onKey(ev: KeyboardEvent) {
  if (props.active === false) return;
  const el = ev.target as HTMLElement | null; if (el && (el.isContentEditable || ["TEXTAREA", "SELECT"].includes(el.tagName) || (el.tagName === "INPUT" && (el as HTMLInputElement).type !== "checkbox"))) return;
  const root = document.querySelector("[data-rangeguess]") as HTMLElement | null; if (!root || root.offsetParent === null) return;
  if (ev.key === "Enter") { ev.preventDefault(); if (score.value || error.value) void next(); else check(); return; }
  if (!score.value && ["1", "2", "3"].includes(ev.key)) brush.value = (3 - Number(ev.key)) as Level;
}
const stop = () => { down.value = false; };
onMounted(() => { window.addEventListener("keydown", onKey); window.addEventListener("pointerup", stop); void next(); });
onBeforeUnmount(() => { window.removeEventListener("keydown", onKey); window.removeEventListener("pointerup", stop); });
watch(() => [props.hero, props.which], () => { asked.value = 0; sumPct.value = 0; void next(); });
</script>

<style scoped>
.rg-wrap { @apply w-full max-w-[52rem] mx-auto; --sq-base: 232 229 220; --sq-fill: 154 149 138; }
[data-rangeguess] { --sq-base: 232 229 220; --sq-fill: 154 149 138; }
.rg-btn { @apply px-3 py-1.5 border border-rule bg-surface text-sm font-bold hover:border-felt disabled:opacity-50; }
.rg-go { @apply bg-felt text-onfelt border-felt; }
.key { @apply inline-block mr-1.5 px-1 border border-rule text-[10px] font-normal text-muted align-middle; }
.rg-go .key { @apply ml-1.5 mr-0 text-onfelt border-onfelt/50; }
.brush { @apply inline-flex items-center px-2.5 py-1 border-2 border-rule bg-surface text-sm font-bold disabled:opacity-60; }
.brush-on { @apply border-ink; }
.brush i { @apply inline-block w-4 h-4 mr-1.5 border border-rule; }
.brush i { background: linear-gradient(to top, rgb(var(--sq-fill)) var(--h), rgb(var(--sq-base)) var(--h)); }
.brush.lv-2 i { --h: 100%; } .brush.lv-1 i { --h: 50%; } .brush.lv-0 i { --h: 0%; }
.rg-grid { display: grid; grid-template-columns: repeat(13, minmax(0, 1fr)); gap: 2px; max-width: 38rem; user-select: none; touch-action: none; }
.sq { @apply aspect-[4/3] border border-rule text-[11px] font-bold leading-none flex items-center justify-center; }
.sq:not(:disabled):hover { @apply border-ink; }
/* every square that is asked reads the same: dark letters on a pale square, and how much of the hand is held is the
   height of the fill, as on the result page's charts */
.sq.lv-2, .sq.lv-1, .sq.lv-0 { color: rgb(var(--g-ink)); background: linear-gradient(to top, rgb(var(--sq-fill)) var(--h), rgb(var(--sq-base)) var(--h)); }
.sq.lv-2 { --h: 100%; } .sq.lv-1 { --h: 50%; } .sq.lv-0 { --h: 0%; }
.sq-out { @apply bg-transparent font-normal text-muted opacity-40; }
.rg-done .sq { cursor: default; }
.sq-right { box-shadow: inset 0 0 0 2px rgb(var(--g-best)); }
.sq-near { box-shadow: inset 0 0 0 2px rgb(var(--g-slip)); }
.sq-wrong { box-shadow: inset 0 0 0 3px rgb(var(--g-mistake)); }
</style>
