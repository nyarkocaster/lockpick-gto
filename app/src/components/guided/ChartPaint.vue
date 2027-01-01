<template>
  <!-- Paint a chart from memory: one decision of a solved preflop chart, painted square by square, then set against the chart. -->
  <div class="h-full min-h-0 grid gap-3 grid-cols-[minmax(0,1fr)_22rem]" data-chartpaint>
    <div class="min-h-0 rounded-xl border border-rule bg-surface flex flex-col overflow-hidden">
      <div class="shrink-0 px-4 pt-3 pb-2 border-b border-rule">
        <div class="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
          <div class="flex flex-wrap gap-1.5" role="group" aria-label="Which chart to paint">
            <button v-for="(c, k) in charts" :key="k" class="pill !px-2.5" :class="k === pick ? 'pill-on' : ''" :title="chartName(c)" @click="pick = k">{{ c.stack }} bb{{ sameStack(c) ? `, ${chartName(c)}` : "" }}</button>
          </div>
          <label class="flex items-center gap-1">Decision
            <select v-model.number="nodeId" class="cd-input max-w-[30rem]" aria-label="Which decision to paint" data-paint-node>
              <option v-for="n in nodes" :key="n.id" :value="n.id">{{ n.situation }}{{ n.path ? "" : "" }} · comes up {{ Math.round(n.reach * 100) }}% of hands</option>
            </select>
          </label>
        </div>
        <p class="mt-1.5 text-xs text-muted">Pick a play, then click or drag over the squares that make it. Paint each hand with the play it makes most; where the chart mixes, either play it makes at least 5% of the time counts. Squares in grey are hands the player no longer holds at this decision.</p>
      </div>
      <div v-if="!chart" class="flex-1 flex items-center justify-center text-sm text-muted" role="status">Loading the chart…</div>
      <div v-else class="flex-1 min-h-0 overflow-y-auto px-4 py-3">
        <div class="flex flex-wrap items-center gap-2" role="group" aria-label="The play to paint with">
          <span class="text-sm font-bold">{{ node?.player === "Small blind" ? "Button (small blind)" : "Big blind" }}: {{ node?.situation }}</span>
          <span class="flex-1"></span>
          <button v-for="(a, i) in node?.actions ?? []" :key="i" class="brush" :class="brush === i ? 'brush-on' : ''" :style="{ '--act': colors[i] }" :aria-pressed="brush === i" :data-brush="i" :disabled="!!score" @click="brush = i"><span class="key">{{ i + 1 }}</span>{{ a }}</button>
          <button class="brush" :class="brush === -1 ? 'brush-on' : ''" :aria-pressed="brush === -1" :disabled="!!score" title="Rub out" data-brush="-1" @click="brush = -1">Rub out</button>
        </div>
        <div class="paint-grid mt-2" :class="score ? 'paint-done' : ''" role="grid" aria-label="The chart to paint" data-paint-grid @pointerleave="down = false">
          <button v-for="(c, i) in cells" :key="c.name" class="sq" :class="[can(i) ? '' : 'sq-out', score ? `sq-${score.marks[i]}` : '']" :disabled="!can(i) || !!score" role="gridcell"
            :style="squareStyle(i)" :data-sq="c.name" :title="squareTitle(i)"
            @pointerdown.prevent="down = true; put(i)" @pointerenter="down && put(i)" @pointerup="down = false">{{ c.name }}</button>
        </div>
        <div class="mt-2 flex flex-wrap items-center gap-2 text-sm">
          <template v-if="!score">
            <span class="tabular-nums" data-paint-count>{{ paintedCount }} of {{ toPaint }} squares painted</span>
            <button class="cd-btn" :disabled="brush < 0" :title="brush < 0 ? 'Pick a play first' : 'Every square still blank gets the play picked'" data-paint-rest @click="fillRest">Fill the rest with {{ brush >= 0 ? node?.actions[brush] : "the play picked" }}</button>
            <button class="cd-btn" :disabled="!paintedCount" @click="clear">Start again</button>
            <button class="cd-btn cd-go ml-auto" :disabled="!paintedCount" data-paint-check @click="check">Check it</button>
          </template>
          <template v-else>
            <label class="flex items-center gap-1.5"><input v-model="showChart" type="checkbox" class="accent-felt" data-paint-show /> Show the chart's own picture</label>
            <button class="cd-btn ml-auto" data-paint-fix @click="score = null">Fix my painting</button>
            <button class="cd-btn" @click="clear">Paint it again from blank</button>
            <button class="cd-btn cd-go" data-paint-next @click="nextNode">Another decision</button>
          </template>
        </div>
      </div>
    </div>

    <aside class="min-h-0 overflow-y-auto rounded-xl border border-rule bg-surface p-3 text-sm" data-paint-side>
      <template v-if="score">
        <h3 class="font-bold">How it compares</h3>
        <div class="mt-1 font-display font-extrabold text-3xl tabular-nums" data-paint-score>{{ Math.round((score.handsRight / Math.max(1e-9, score.hands)) * 100) }}%</div>
        <div class="text-xs text-muted">of the hands dealt at this decision are painted right</div>
        <div class="mt-2 grid grid-cols-2 gap-x-3 gap-y-0.5 tabular-nums">
          <span>Squares right</span><span class="text-right font-bold">{{ score.right }} of {{ score.squares }}</span>
          <span title="Painted with the very play the chart makes most with that hand. Stricter than “right”, which also takes any play the chart makes at least 5% of the time">Main play matched</span><span class="text-right font-bold" data-paint-main>{{ score.main }} of {{ score.squares }}</span>
          <span>Left blank</span><span class="text-right font-bold">{{ score.squares - score.painted }}</span>
          <span title="What the wrong squares give up against the chart's best play, for every hundred hands that reach this decision">Given up per 100 hands</span><span class="text-right font-bold" data-paint-cost>{{ score.per100 < 9.95 ? score.per100.toFixed(1) : Math.round(score.per100) }} bb</span>
        </div>
        <p class="mt-2 text-xs text-muted">On the chart: a moss edge is right, a rust edge is wrong, a dashed edge was left blank. Hover a square for what the chart does with it.</p>
        <template v-if="score.misses.length">
          <h3 class="mt-3 font-bold">The squares that cost most</h3>
          <ul class="mt-1 space-y-1" data-paint-misses>
            <li v-for="m in score.misses.slice(0, 8)" :key="m.name" class="leading-snug"><b>{{ m.name }}</b>: painted {{ node?.actions[m.painted] }}, the chart mostly plays {{ node?.actions[m.should] }}. Gives up {{ m.loss.toFixed(2) }} bb a hand.</li>
          </ul>
        </template>
        <p v-else-if="score.painted === score.squares" class="mt-3 font-bold">Every square is right.</p>
      </template>
      <template v-else>
        <h3 class="font-bold">Paint it from memory</h3>
        <p class="mt-1">Painting a whole decision shows what hand-by-hand practice cannot: whether the shape of the range is known, where the line between raising and limping runs, which corner is being guessed.</p>
        <p class="mt-2 text-muted">Start with the first decision of each seat. When it is checked, the wrong squares are marked and the costliest are listed, so the next try can go straight to them.</p>
        <p class="mt-2 text-xs text-muted">Keys: 1 to 9 pick a play.</p>
      </template>
      <template v-if="history.length">
        <h3 class="mt-3 font-bold">Earlier tries on this chart</h3>
        <table class="mt-1 w-full tabular-nums" data-paint-history>
          <tbody><tr v-for="(h, i) in history.slice(0, 8)" :key="i"><td class="leading-tight pr-1">{{ h.what }}</td><td class="text-right font-bold">{{ h.pct }}%</td></tr></tbody>
        </table>
      </template>
    </aside>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { charts, chartName, type ChartFile } from "../../guided/preflopCharts";
import type { Preflop } from "../../guided/api3";
import { actionColors } from "../../guided/coach";
import { paintCells, paintNodes, paintable, scorePaint, type PaintScore } from "../../guided/chartPaint";

const pick = ref(Math.max(0, charts.findIndex((c) => c.stack === 20)));
const chart = ref<Preflop | null>(null);
const sameStack = (c: ChartFile) => charts.filter((x) => x.stack === c.stack).length > 1;
const nodes = computed(() => (chart.value ? paintNodes(chart.value) : []));
const nodeId = ref(0);
const node = computed(() => nodes.value.find((n) => n.id === nodeId.value) ?? nodes.value[0] ?? null);
const cells = computed(() => (chart.value && node.value ? paintCells(chart.value, node.value) : []));
const colors = computed(() => actionColors(node.value?.actions ?? []));
const noise = computed(() => Math.max(0.02, chart.value?.chart?.own_cost_bb ?? 0));

const painted = ref<number[]>(new Array(169).fill(-1));
const brush = ref(0); const down = ref(false);
const score = ref<PaintScore | null>(null); const showChart = ref(false);
const can = (i: number) => !!cells.value[i] && paintable(cells.value[i]);
const toPaint = computed(() => cells.value.filter(paintable).length);
const paintedCount = computed(() => cells.value.reduce((t, c, i) => t + (paintable(c) && painted.value[i] >= 0 ? 1 : 0), 0));
function put(i: number) { if (score.value || !can(i)) return; const next = [...painted.value]; next[i] = brush.value; painted.value = next; }
function fillRest() { if (brush.value < 0) return; painted.value = painted.value.map((p, i) => (can(i) && p < 0 ? brush.value : p)); }
function clear() { painted.value = new Array(169).fill(-1); score.value = null; showChart.value = false; }

/** The square's fill: the play painted; or, with the chart's own picture asked for, the chart's mix as bands. */
function squareStyle(i: number) {
  const c = cells.value[i]; if (!c || !can(i)) return {};
  if (score.value && showChart.value) {
    let at = 0; const stops: string[] = [];
    c.freqs.forEach((f, k) => { if (f > 0.001) { stops.push(`${colors.value[k]} ${at * 100}% ${(at + f) * 100}%`); at += f; } });
    return { background: `linear-gradient(to right, ${stops.join(", ")})` };
  }
  const p = painted.value[i];
  return p >= 0 ? { background: colors.value[p] } : {};
}
function squareTitle(i: number) {
  const c = cells.value[i]; if (!c) return "";
  if (!can(i)) return `${c.name}: not held at this decision`;
  if (!score.value) return c.name;
  return `${c.name}: the chart plays ${c.freqs.map((f, k) => (f >= 0.005 ? `${node.value?.actions[k]} ${Math.round(f * 100)}%` : "")).filter(Boolean).join(", ")}`;
}

// ---- earlier tries, kept on this computer by chart
interface Try { what: string; pct: number }
const history = ref<Try[]>([]);
const key = () => { const c = charts[pick.value]; return c ? `lockpick.chartpaint.${c.stack}.${c.ante}.${c.rake ? 1 : 0}` : ""; };
const loadTries = () => { try { const v = JSON.parse(localStorage.getItem(key()) || "[]"); history.value = Array.isArray(v) ? v : []; } catch { history.value = []; } };
function check() {
  const s = scorePaint(cells.value, painted.value, noise.value); score.value = s; showChart.value = false;
  const pct = Math.round((s.handsRight / Math.max(1e-9, s.hands)) * 100);
  history.value = [{ what: node.value?.situation ?? "", pct }, ...history.value].slice(0, 40);
  try { localStorage.setItem(key(), JSON.stringify(history.value)); } catch { /* not kept */ }
}
function nextNode() { const at = nodes.value.findIndex((n) => n.id === node.value?.id); const n = nodes.value[(at + 1) % Math.max(1, nodes.value.length)]; if (n) nodeId.value = n.id; }

async function open() { chart.value = null; const c = charts[pick.value]; if (!c) return; chart.value = await c.load(); nodeId.value = nodes.value[0]?.id ?? 0; loadTries(); clear(); brush.value = 0; }
watch(pick, () => void open());
watch(nodeId, () => { clear(); brush.value = 0; });
function onKey(ev: KeyboardEvent) {
  const el = ev.target as HTMLElement | null; if (el && /^(INPUT|SELECT|TEXTAREA)$/.test(el.tagName)) return;
  const root = document.querySelector("[data-chartpaint]") as HTMLElement | null; if (!root || root.offsetParent === null || score.value) return;
  const n = Number(ev.key); if (n >= 1 && n <= (node.value?.actions.length ?? 0)) brush.value = n - 1;
}
onMounted(() => { void open(); window.addEventListener("keydown", onKey); window.addEventListener("pointerup", stop); });
onBeforeUnmount(() => { window.removeEventListener("keydown", onKey); window.removeEventListener("pointerup", stop); });
const stop = () => { down.value = false; };
</script>

<style scoped>
.pill { @apply px-3 py-1.5 rounded-full border border-rule bg-surface text-sm font-bold hover:border-felt; }
.pill-on { @apply bg-felt text-onfelt border-felt; }
.cd-input { @apply rounded-md border border-rule bg-paper px-1.5 py-1 text-sm font-bold; }
.cd-btn { @apply px-3 py-1.5 rounded-md border border-rule bg-surface text-sm font-bold hover:border-felt disabled:opacity-50; }
.cd-go { @apply bg-felt text-onfelt border-felt; }
.key { @apply inline-block mr-1.5 px-1 rounded border border-rule text-[10px] font-normal text-muted align-middle; }
.brush { @apply px-2.5 py-1 rounded-md border-2 border-rule bg-surface text-sm font-bold disabled:opacity-60; border-left: 0.6rem solid var(--act, theme("colors.rule")); }
.brush-on { @apply border-ink; border-left-color: var(--act, theme("colors.ink")); }
.paint-grid { display: grid; grid-template-columns: repeat(13, minmax(0, 1fr)); gap: 2px; max-width: 46rem; user-select: none; touch-action: none; }
/* every square to paint reads the same: dark letters, on a pale square until a play is painted over it */
.sq { @apply aspect-[5/4] rounded-sm border border-rule text-[11px] font-bold leading-none flex items-center justify-center; background: rgb(232 229 220); color: rgb(var(--g-ink)); }
.sq:not(:disabled):hover { @apply border-ink; }
.sq-out { @apply opacity-40 font-normal text-muted; background: transparent; }
.paint-done .sq { cursor: default; }
.sq-right { box-shadow: inset 0 0 0 2px rgb(var(--g-best)); }
.sq-wrong { box-shadow: inset 0 0 0 3px rgb(var(--g-mistake)); }
.sq-blank { @apply border-dashed border-ink; }
</style>
