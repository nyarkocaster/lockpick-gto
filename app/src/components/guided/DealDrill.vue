<template>
  <!-- A hand from the deal, heads-up: the play before the flop against a solved preflop chart, then on to a solved
       flop of a pack made for that line of play, with the same cards. -->
  <div class="h-full min-h-0 grid gap-3 grid-cols-[minmax(0,1fr)_22rem]" data-dealdrill>
    <div class="min-h-0 rounded-xl border border-rule bg-surface flex flex-col overflow-hidden">
      <div class="shrink-0 px-4 pt-3 pb-2 border-b border-rule">
        <div class="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
          <div class="flex flex-wrap gap-1.5" role="group" aria-label="Which game to play">
            <button v-for="(c, k) in charts" :key="k" class="pill !px-2.5" :class="[k === pick ? 'pill-on' : '', covered[k] ? '' : 'opacity-60']" :title="`${chartName(c)}${covered[k] ? `: ${covered[k]} of its lines go on after the flop` : ': no pack for it on this computer, so hands end at the flop'}`" :data-deal-chart="`${c.stack}:${c.ante ? 'ante' : 'noante'}`" @click="pick = k">{{ c.stack }} bb{{ sameStack(c) ? `, ${chartName(c)}` : "" }}</button>
          </div>
          <label class="flex items-center gap-1">Play as
            <select v-model="seatPick" class="cd-input" aria-label="Which seat to play" :disabled="mid">
              <option value="both">either seat, in turn</option>
              <option value="SB">the button (small blind)</option>
              <option value="BB">the big blind</option>
            </select>
          </label>
        </div>
        <p class="mt-1.5 text-xs text-muted" data-deal-cover>{{ coverText }}</p>
      </div>
      <div v-if="!chart || !node" class="flex-1 flex items-center justify-center text-sm text-muted" role="status">Loading the chart…</div>
      <template v-else>
        <div class="cd-stage flex-1 min-h-0 overflow-y-auto">
          <div class="min-h-full flex flex-col items-center justify-center px-3 py-4">
            <div class="cd-table">
              <div class="cd-row cd-top">
                <div class="flex gap-1"><PlayingCard look="table" size="lg" back /><PlayingCard look="table" size="lg" back /></div>
                <div class="cd-plate"><b>{{ seatName(other) }}</b><span class="tabular-nums">{{ stackNow }} bb</span></div>
              </div>
              <div class="cd-felt ink-table">
                <div class="text-white/75 text-sm">You are the {{ seat === "SB" ? "button (small blind)" : "big blind" }} · hand {{ handNo }}</div>
                <div class="font-display font-extrabold text-2xl text-white mt-1" data-deal-situation>{{ end ? endTitle : node.situation }}</div>
                <ol class="mt-1 text-white/90 text-sm space-y-0.5" data-deal-story><li v-for="(l, i) in story" :key="i">{{ l }}</li></ol>
              </div>
              <div class="cd-row cd-bottom">
                <div class="flex gap-1.5"><PlayingCard look="table" size="xl" :card="cards.slice(0, 2)" /><PlayingCard look="table" size="xl" :card="cards.slice(2)" /></div>
                <div class="cd-plate cd-plate-on seat-on"><b>You: {{ handName }}</b><span class="tabular-nums">{{ stackNow }} bb</span></div>
              </div>
            </div>
          </div>
        </div>
        <div class="cd-dock shrink-0">
          <div v-if="!end && mine" class="flex flex-col items-center gap-2">
            <span class="text-sm font-bold">Your play</span>
            <div class="flex flex-wrap justify-center gap-2.5">
              <button v-for="(a, i) in node.actions" :key="i" class="cd-act" :style="{ '--act': colors[i] }" :data-act="i" @click="choose(i)">
                <span class="cd-key">{{ i + 1 }}</span><span class="font-bold text-base">{{ a }}</span>
              </button>
            </div>
          </div>
          <ul v-if="rows.length" class="space-y-1 text-sm" :class="!end && mine ? 'mt-2' : ''" data-deal-rows>
            <li v-for="(r, i) in rows" :key="i"><span class="cd-badge" :class="`b-${r.g.grade}`">{{ GRADE_WORD[r.g.grade] }}</span> <b>{{ r.action }}</b> at “{{ r.situation }}”. {{ r.g.why }}</li>
          </ul>
          <div v-if="end" class="mt-2 rounded-lg border border-rule px-3 py-2 text-sm" data-deal-end>
            <div class="flex items-center gap-3 flex-wrap">
              <span class="flex-1 min-w-[14rem]">{{ endText }}</span>
              <button v-if="flop" class="cd-btn cd-go" data-deal-flop :disabled="going" @click="toFlop">{{ going ? "Opening the flop…" : `Play the flop: ${flopText}` }} <span class="cd-key">Enter</span></button>
              <button class="cd-btn" :class="flop ? '' : 'cd-go'" data-deal-next @click="deal">{{ flop ? "Skip it: next hand" : "Next hand" }} <span v-if="!flop" class="cd-key">Enter</span></button>
            </div>
          </div>
        </div>
      </template>
    </div>

    <aside class="min-h-0 overflow-y-auto rounded-xl border border-rule bg-surface p-3 text-sm" data-deal-side>
      <h3 class="font-bold">Before the flop, this session</h3>
      <div class="mt-1 grid grid-cols-2 gap-x-3 gap-y-0.5 tabular-nums">
        <span>Hands dealt</span><span class="text-right font-bold" data-deal-hands>{{ hands }}</span>
        <span>Decisions</span><span class="text-right font-bold">{{ tally.decisions }}</span>
        <span>Right</span><span class="text-right font-bold">{{ tally.decisions ? Math.round(((tally.counts.best + tally.counts.good) / tally.decisions) * 100) + "%" : "–" }}</span>
        <span>Given up a decision</span><span class="text-right font-bold">{{ tally.decisions ? cost(tally.loss / tally.decisions) : "–" }}</span>
        <span>Hands that went on to a flop</span><span class="text-right font-bold" data-deal-flops>{{ flopsPlayed }}</span>
      </div>
      <h3 class="mt-3 font-bold">How it works</h3>
      <p class="mt-1">A hand is dealt and played from the first decision. Before the flop the other player plays as the solved chart does, and each of your plays is graded by what the chart says it is worth.</p>
      <p class="mt-2">When the hand reaches a flop, it goes on with the same cards on one of the flops of a pack made for that exact line of play, so the ranges, pot and stacks are the ones the chart arrives with. The play after the flop is graded in Practice, and the end of the hand comes back here.</p>
      <p class="mt-2 text-muted">A hand ends before the flop on a fold, on an all-in and a call (the cards decide that, so there is nothing to play), or when no pack on this computer covers the line.</p>
      <h3 class="mt-3 font-bold">Lines of this game and their packs</h3>
      <ul class="mt-1 space-y-0.5" data-deal-lines>
        <li v-for="l in lines" :key="l.path" class="flex gap-2"><span class="flex-1 leading-snug">{{ l.path.replace(/ > /g, ", ") }}</span><span class="tabular-nums text-muted">{{ Math.round(l.freq * 100) }}%</span><span class="w-16 text-right" :class="l.pack ? 'font-bold' : 'text-muted'">{{ l.pack ? `${l.pack.flops.length} flops` : "no pack" }}</span></li>
      </ul>
      <button v-if="!lines.some((l) => l.pack)" class="cd-btn mt-2" @click="store.navView = 'library'">Get a pack in the Library</button>
      <p class="mt-3 text-xs text-muted">Keys: 1 to 9 pick a play, Enter goes on.</p>
    </aside>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import PlayingCard from "./PlayingCard.vue";
import { useStore } from "../../store";
import * as api from "../../guided/api";
import { charts, chartName, type ChartFile } from "../../guided/preflopCharts";
import type { Preflop, PreNode } from "../../guided/api3";
import { actionColors } from "../../guided/coach";
import { SUIT_SYMBOL, showBoard } from "../../guided/data";
import { addTo, grade, newTally, GRADE_WORD, type Graded } from "../../guided/practice";
import { afterPlay, classOf, coverage, dealCards, handClass, packFor, pickFlop, playWords, seatName, seatOf, villainPlay, type HandEnd, type Seat } from "../../guided/dealHand";

const store = useStore();
const pick = ref(Math.max(0, charts.findIndex((c) => c.stack === 20 && !c.ante)));
const seatPick = ref<"both" | Seat>("both");
const chart = ref<Preflop | null>(null);
const packs = ref<api.Pack[]>([]);
const sameStack = (c: ChartFile) => charts.filter((x) => x.stack === c.stack).length > 1;
const noise = computed(() => Math.max(0.02, chart.value?.chart?.own_cost_bb ?? 0));
const cost = (bb: number) => `${bb < 0.995 ? bb.toFixed(2) : bb.toFixed(1)} bb`;

// ---- which lines of the game go on after the flop on this computer
const lines = computed(() => { const c = charts[pick.value]; return chart.value && c ? coverage(chart.value, packs.value, c.stack, c.ante) : []; });
/** per chart: how many lines a pack covers (from the packs' own labels, without loading the chart) */
const covered = computed(() => charts.map((c) => new Set(packs.value.filter((p) => p.found && p.flops.length && Math.abs((p.stack_bb ?? 0) - c.stack) < 1e-6 && Math.abs((p.ante_bb ?? 0) - c.ante) < 1e-6 && p.preflop_line).map((p) => p.preflop_line)).size));
const coverText = computed(() => {
  const got = lines.value.filter((l) => l.pack); const share = got.reduce((t, l) => t + l.freq, 0), all = lines.value.reduce((t, l) => t + l.freq, 0);
  if (!lines.value.length) return "";
  if (!got.length) return "No pack on this computer was made for this game, so every hand ends when the flop comes. The heads-up packs in the Library cover 15, 20 and 25 bb.";
  return `${got.length} of this game's ${lines.value.length} lines to a flop have a pack: ${Math.round((share / Math.max(1e-9, all)) * 100)}% of the hands that see a flop go on after it.`;
});
async function readPacks() { try { packs.value = await api.libraryPacks(); } catch { packs.value = []; } }

// ---- one hand
const seat = ref<Seat>("SB"); const other = computed<Seat>(() => (seat.value === "SB" ? "BB" : "SB"));
const cards = ref(""); const handName = computed(() => (cards.value ? handClass(cards.value) : ""));
const node = ref<PreNode | null>(null); const end = ref<HandEnd | null>(null);
const story = ref<string[]>([]); const rows = ref<{ situation: string; action: string; g: Graded }[]>([]);
const handNo = ref(0); const hands = ref(0); const flopsPlayed = ref(0); const tally = ref(newTally());
/** a play of yours the chart never makes with this hand: the hand is then outside the ranges the flop is solved for */
const offChart = ref(false);
const flop = ref<{ pack: api.Pack; file: string; flop: string } | null>(null); const going = ref(false);
const mine = computed(() => !!node.value && seatOf(node.value.player) === seat.value);
const mid = computed(() => !!node.value && !end.value && rows.value.length + story.value.length > 0);
const colors = computed(() => actionColors(node.value?.actions ?? []));
const stackNow = computed(() => chart.value?.chart?.stack_bb ?? charts[pick.value]?.stack ?? 0);
const flopText = computed(() => (flop.value ? showBoard((flop.value.flop.match(/.{2}/g) ?? []) as string[]).map((c) => c[0] + SUIT_SYMBOL[c[1]]).join(" ") : ""));

function deal() {
  const c = chart.value; if (!c) return;
  handNo.value += 1; hands.value += 1; going.value = false;
  seat.value = seatPick.value === "both" ? (handNo.value % 2 ? "SB" : "BB") : seatPick.value;
  cards.value = dealCards(Math.random); node.value = c.nodes[0]; end.value = null; flop.value = null; offChart.value = false;
  story.value = []; rows.value = [];
  run();
}
/** Lets the other player act until it is your turn or the play before the flop is over. */
function run() {
  const c = chart.value; if (!c) return;
  while (node.value && !end.value && seatOf(node.value.player) !== seat.value) {
    const n = node.value; const a = villainPlay(n, Math.random());
    story.value = [...story.value, `${seatName(seatOf(n.player))} ${playWords(n.actions[a])}.`];
    step(n, a);
  }
}
function step(n: PreNode, a: number) {
  const c = chart.value!; const r = afterPlay(c, n, a);
  if ("next" in r) { node.value = c.nodes[r.next]; return; }
  end.value = r.end;
  if (r.end.kind !== "flop") return;
  const g = charts[pick.value]; const pack = packFor(packs.value, g.stack, g.ante, r.end.path);
  if (!pack || offChart.value) return;
  const f = pickFlop(pack.flops, cards.value, Math.random());
  if (f) flop.value = { pack, file: f.file, flop: f.flop };
}
function choose(i: number) {
  const c = chart.value; const n = node.value; if (!c || !n || end.value || !mine.value || i < 0 || i >= n.actions.length) return;
  const cls = classOf(c, cards.value);
  if (cls >= 0 && n.values) {
    const evs = n.values.map((v) => v[cls]); const freqs = n.strategy.map((v) => v[cls]);
    const g = grade({ evs, freqs, best: evs.indexOf(Math.max(...evs)) }, i, 5, noise.value, cost, false);
    addTo(tally.value, g, n.player);
    rows.value = [...rows.value, { situation: n.situation, action: n.actions[i], g }];
    if (freqs[i] < 0.005) offChart.value = true;
  }
  story.value = [...story.value, `You ${n.actions[i] === "All-in" ? "go all-in" : n.actions[i].replace(/^Raise to/, "raise to").replace(/^Re-raise to/, "re-raise to").toLowerCase()}.`];
  step(n, i);
  run();
}
const endTitle = computed(() => { const e = end.value; return !e ? "" : e.kind === "fold" ? (e.folder === seat.value ? "You fold" : `${seatName(e.folder)} folds`) : e.kind === "allin" ? "All-in and a call" : "To the flop"; });
const endText = computed(() => {
  const e = end.value; if (!e) return "";
  if (e.kind === "fold") return e.folder === seat.value ? "The hand is over." : "You take the pot. The hand is over.";
  if (e.kind === "allin") return "All the chips are in before the flop, so the cards decide it and there is nothing left to play.";
  if (flop.value) return `The flop is dealt. The hand goes on with ${handName.value} on a flop solved for this exact line of play.`;
  if (offChart.value) return "The chart never plays this hand this way, so the flop solves made for this line do not hold it and the hand stops here. The grade above is what the play cost.";
  const g = charts[pick.value];
  return packFor(packs.value, g.stack, g.ante, e.path) ? "None of this pack's flops is free of the cards held, so the hand stops here." : `No pack on this computer covers this line (${e.path.replace(/ > /g, ", ")}), so the hand stops at the flop.`;
});
function toFlop() {
  const f = flop.value; if (!f || going.value) return;
  going.value = true; flopsPlayed.value += 1;
  store.dealHand = { hand: cards.value, seat: seat.value };
  store.askOpenFlop = { pack: f.pack.id, file: f.file, practice: true, deal: true };
}

async function open() { chart.value = null; node.value = null; const c = charts[pick.value]; if (!c) return; chart.value = await c.load(); handNo.value = 0; deal(); hands.value = Math.max(0, hands.value); }
watch(pick, () => { tally.value = newTally(); hands.value = 0; flopsPlayed.value = 0; void open(); });
watch(seatPick, () => { if (!mid.value) { hands.value -= 1; handNo.value -= 1; deal(); } });
// a hand that went on to its flop has been played out: deal the next one
watch(() => store.dealBack, () => { void readPacks(); deal(); });
watch(() => store.navView, (v) => { if (v === "practice") void readPacks(); });
function onKey(ev: KeyboardEvent) {
  const el = ev.target as HTMLElement | null; if (el && /^(INPUT|SELECT|TEXTAREA)$/.test(el.tagName)) return;
  const root = document.querySelector("[data-dealdrill]") as HTMLElement | null; if (!root || root.offsetParent === null) return;
  if (ev.key === "Enter") { if (end.value) { ev.preventDefault(); if (flop.value) toFlop(); else deal(); } return; }
  const n = Number(ev.key); if (n >= 1 && n <= 9 && !end.value && mine.value) choose(n - 1);
}
onMounted(async () => { await readPacks(); await open(); window.addEventListener("keydown", onKey); });
onBeforeUnmount(() => window.removeEventListener("keydown", onKey));
</script>

<style scoped>
.pill { @apply px-3 py-1.5 rounded-full border border-rule bg-surface text-sm font-bold hover:border-felt; }
.pill-on { @apply bg-felt text-onfelt border-felt; }
.cd-input { @apply rounded-md border border-rule bg-surface px-1.5 py-0.5 text-sm font-bold; }
.cd-btn { @apply px-3 py-1 rounded-md border border-rule bg-surface text-sm font-bold hover:border-felt disabled:opacity-60; }
.cd-go { @apply bg-felt text-onfelt border-felt; }
.cd-table { @apply relative w-full max-w-[42rem] flex flex-col items-center; }
.cd-row { @apply relative z-10 flex items-end justify-center gap-2.5; }
.cd-top { margin-bottom: -1.9rem; }
.cd-bottom { margin-top: -2.6rem; }
.cd-plate { @apply rounded-xl border border-rule px-3.5 py-1.5 bg-surface flex flex-col text-sm leading-tight min-w-[9.5rem] text-center; }
.cd-plate-on { @apply border-felt; box-shadow: 0 0 0 2px rgb(var(--felt)); }
.cd-felt { @apply w-full rounded-[999px] px-8 pt-14 pb-16 text-center; border: 10px solid; }
.cd-dock { @apply border-t border-rule px-4 py-3 max-h-[50%] overflow-y-auto; background: rgb(var(--paper) / 0.5); }
.cd-act { @apply relative flex flex-col items-center justify-center min-w-[9.5rem] min-h-[4rem] rounded-xl border-2 bg-surface px-5 py-2 transition-transform; border-color: var(--act); box-shadow: inset 0 -4px 0 var(--act); }
.cd-act:hover { transform: translateY(-2px); }
.cd-act .cd-key { @apply absolute top-1.5 left-1.5; }
.cd-key { @apply inline-block text-[10px] leading-none font-bold text-muted border border-rule rounded px-1 py-0.5; }
.cd-go .cd-key { @apply text-white border-white/60; }
.cd-badge { @apply inline-block rounded px-1.5 py-0.5 text-xs font-bold text-white; }
.b-best { background: rgb(var(--g-best)); } .b-good { background: rgb(var(--g-good)); } .b-slip { background: rgb(var(--g-slip)); } .b-mistake { background: rgb(var(--g-mistake)); } .b-blunder { background: rgb(var(--g-blunder)); }
.b-best, .b-good, .b-slip { color: rgb(var(--g-ink)); } .b-mistake, .b-blunder { color: rgb(var(--g-paper)); }
</style>
