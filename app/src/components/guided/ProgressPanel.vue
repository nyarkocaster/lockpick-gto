<template>
  <!-- Progress in practice, from the record kept on this computer: how much is given up for every hundred decisions,
       day by day, and where it goes. -->
  <div class="h-full overflow-y-auto" data-progress>
    <p class="explain text-sm text-muted max-w-[80ch]">Every practice decision is noted on this computer: the street, how it was graded, and what it gave up. Nothing leaves the computer. The number to watch is big blinds given up for every hundred decisions: it falls as play gets closer to the solve.</p>
    <p v-if="!hands.length && !drills.length" class="mt-4 text-sm" data-progress-empty>No practice has been recorded yet. Open Practice on any result and play a few hands, then come back.</p>
    <template v-else>
      <div class="mt-3 grid gap-3 grid-cols-4">
        <div v-for="t in tiles" :key="t.name" class="panel"><div class="text-xs text-muted">{{ t.name }}</div><div class="mt-0.5 font-display font-extrabold text-2xl tabular-nums" :data-tile="t.id">{{ t.value }}</div><div class="text-xs text-muted">{{ t.note }}</div></div>
      </div>
      <!-- the habits that cost most, each with a way to practise exactly that -->
      <section class="panel mt-3" data-weak>
        <h2 class="font-display font-extrabold text-lg">Your three weak spots</h2>
        <p class="hint">The habits that gave up most in hands played through a solve over the last 30 days. A habit is listed once it has happened three times. “Practise this” opens Practice dealing only hands that reach that kind of decision; the rest of each hand is played as the solve plays it.</p>
        <p v-if="!weak.length" class="mt-2 text-sm" data-weak-none>{{ counted < 30 ? `Not enough yet: ${counted} decision${counted === 1 ? "" : "s"} recorded with the detail this needs. It fills in after about thirty.` : "No habit has cost three times in the last 30 days. Nothing stands out." }}</p>
        <ol v-else class="mt-2 grid gap-2 grid-cols-3">
          <li v-for="(w, i) in weak" :key="w.key" class="border border-rule px-3 py-2 flex flex-col" :data-weak-item="w.key">
            <div class="flex items-baseline gap-2"><span class="font-display font-extrabold text-2xl leading-none text-muted">{{ i + 1 }}</span><b class="leading-snug">{{ w.says }}</b></div>
            <div class="mt-1 text-sm tabular-nums text-muted">{{ w.times }} times in {{ w.of }} such decisions · <b class="text-ink">{{ w.bb.toFixed(1) }} bb</b> given up</div>
            <div class="mt-auto pt-2"><button class="weak-go p-go" data-weak-go @click="practise(w)">Practise this</button></div>
          </li>
        </ol>
        <p v-if="told" class="mt-2 text-sm font-bold" role="status" data-weak-told>{{ told }}</p>
      </section>
      <div class="mt-3 grid gap-3 grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
        <section class="panel">
          <h2 class="font-display font-extrabold text-lg">Day by day, the last {{ DAYS }} days</h2>
          <p class="hint">Bars: big blinds given up for every hundred decisions on hands played through a solve. Lower is better. The number under a bar is how many decisions that day.</p>
          <div class="mt-3 flex items-end gap-1.5 h-40" role="img" :aria-label="`Big blinds given up per hundred decisions, by day, last ${DAYS} days`">
            <div v-for="d in days" :key="d.day" class="flex-1 min-w-0 h-full flex flex-col justify-end items-center" :title="d.sum.n ? `${d.label}: ${d.sum.per100.toFixed(1)} bb per 100 over ${d.sum.n} decisions, ${Math.round((d.sum.right / d.sum.n) * 100)}% right` : `${d.label}: no practice`">
              <span v-if="d.sum.n" class="text-[10px] tabular-nums leading-none mb-0.5">{{ d.sum.per100 < 9.95 ? d.sum.per100.toFixed(1) : Math.round(d.sum.per100) }}</span>
              <div class="w-full" :class="d.sum.n ? 'bg-accent' : 'bg-rule'" :style="{ height: d.sum.n ? `${Math.max(3, (d.sum.per100 / top) * 100)}%` : '2px' }"></div>
            </div>
          </div>
          <div class="mt-1 flex gap-1.5 text-[10px] text-muted tabular-nums"><span v-for="d in days" :key="d.day" class="flex-1 min-w-0 text-center leading-tight">{{ d.label }}<br />{{ d.sum.n || "" }}</span></div>
        </section>
        <section class="panel">
          <h2 class="font-display font-extrabold text-lg">Where it goes</h2>
          <table class="mt-2 w-full text-sm tabular-nums" data-progress-streets>
            <thead><tr class="text-xs text-muted text-left"><th class="font-normal">Street</th><th class="font-normal text-right">Decisions</th><th class="font-normal text-right">Right</th><th class="font-normal text-right">bb per 100</th></tr></thead>
            <tbody><tr v-for="s in streets" :key="s.name" class="border-t border-rule"><td class="capitalize py-0.5">{{ s.name }}</td><td class="text-right">{{ s.sum.n }}</td><td class="text-right">{{ Math.round((s.sum.right / s.sum.n) * 100) }}%</td><td class="text-right font-bold">{{ s.sum.per100.toFixed(1) }}</td></tr></tbody>
          </table>
          <table class="mt-3 w-full text-sm tabular-nums">
            <thead><tr class="text-xs text-muted text-left"><th class="font-normal">Kind of miss</th><th class="font-normal text-right">Times</th><th class="font-normal text-right">Given up</th></tr></thead>
            <tbody><tr v-for="g in misses" :key="g.name" class="border-t border-rule"><td class="py-0.5">{{ g.name }}</td><td class="text-right">{{ g.n }}</td><td class="text-right">{{ g.bb.toFixed(1) }} bb</td></tr></tbody>
          </table>
          <template v-if="drills.length">
            <h3 class="mt-3 text-sm font-bold">Range drills</h3>
            <table class="mt-1 w-full text-sm tabular-nums" data-progress-drills>
              <tbody>
                <tr v-for="k in drillRows" :key="k.name" class="border-t border-rule"><td class="py-0.5">{{ k.name }}</td><td class="text-right">{{ k.n }} question{{ k.n === 1 ? "" : "s" }}</td><td class="text-right font-bold">{{ Math.round((k.right / k.n) * 100) }}% right</td></tr>
              </tbody>
            </table>
          </template>
        </section>
      </div>
      <div class="mt-3 text-xs text-muted">
        <button v-if="!sure" class="underline" @click="sure = true">Clear this record</button>
        <span v-else>Clear every recorded decision? This cannot be undone. <button class="underline font-bold text-danger" data-progress-clear @click="clearLog(); all = []; sure = false">Clear it</button> <button class="underline ml-2" @click="sure = false">Keep it</button></span>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { byDay, clearLog, focusName, isRight, readLog, sum, weakSpots, type Weak } from "../../guided/progress";
import { useStore } from "../../store";

const DAYS = 14;
const all = ref(readLog()); const sure = ref(false);
const store = useStore();
const weak = computed(() => weakSpots(all.value).slice(0, 3));
const counted = computed(() => all.value.filter((e) => e.kind === "hand" && e.did).length);
const told = ref("");
/** Opens Practice on the result last looked at, dealing only this kind of decision. With no result open, says where to go. */
function practise(w: Weak) {
  store.practiceFocus = { street: w.street, facing: w.facing };
  const ready = store.tabs.filter((t) => t.ready); const tab = ready.find((t) => t.id === store.activeTab) ?? ready[ready.length - 1];
  if (tab) { told.value = ""; store.askPractice = tab.id; }
  else told.value = `No result is open to practise on. Open one (the sample in About, a library spot, or a solve of your own) and press Practice: its Deal box will be set to “only: ${focusName(store.practiceFocus)}”.`;
}
/** hands played through a solve are priced in big blinds; the range drills are right or wrong */
const hands = computed(() => all.value.filter((e) => e.kind === "hand"));
const drills = computed(() => all.value.filter((e) => e.kind !== "hand"));
const days = computed(() => byDay(hands.value, DAYS));
const top = computed(() => Math.max(1, ...days.value.map((d) => d.sum.per100)));
const week = computed(() => sum(hands.value.filter((e) => e.t >= Date.now() - 7 * 86400e3)));
const before = computed(() => sum(hands.value.filter((e) => e.t < Date.now() - 7 * 86400e3)));
const total = computed(() => sum(hands.value));
const tiles = computed(() => [
  { id: "n", name: "Decisions recorded", value: String(total.value.n), note: `${week.value.n} in the last 7 days` },
  { id: "right", name: "Right", value: total.value.n ? `${Math.round((total.value.right / total.value.n) * 100)}%` : "–", note: "best or good plays, all time" },
  { id: "per100", name: "Given up, last 7 days", value: week.value.n ? `${week.value.per100.toFixed(1)} bb` : "–", note: "for every 100 decisions" },
  { id: "trend", name: "Against before that", value: week.value.n && before.value.n ? `${week.value.per100 <= before.value.per100 ? "−" : "+"}${Math.abs(week.value.per100 - before.value.per100).toFixed(1)} bb` : "–", note: week.value.n && before.value.n ? `it was ${before.value.per100.toFixed(1)} bb for every 100 (${week.value.per100 <= before.value.per100 ? "better now" : "worse now"})` : "needs practice on both sides of a week" },
]);
const streets = computed(() => ["flop", "turn", "river"].map((name) => ({ name, sum: sum(hands.value.filter((e) => e.street === name)) })).filter((s) => s.sum.n));
const misses = computed(() => ([["slip", "Slip (under 2% of the pot)"], ["mistake", "Mistake (2 to 8%)"], ["blunder", "Blunder (over 8%)"]] as const).map(([g, name]) => { const es = hands.value.filter((e) => e.grade === g); return { name, n: es.length, bb: es.reduce((t, e) => t + e.bb, 0) }; }));
const drillRows = computed(() => ([["kind", "What a kind of hand does"], ["bluff", "Pick the bluffs"], ["price", "Prices and minimum defence"], ["board", "Read the board"], ["range", "Paint their range"]] as const).map(([k, name]) => { const es = drills.value.filter((e) => e.kind === k); return { name, n: es.length, right: es.filter((e) => isRight(e.grade)).length }; }).filter((r) => r.n));
</script>

<style scoped>
.panel { @apply bg-surface border border-rule p-4; }
.hint { @apply mt-1 text-xs text-muted; }
.weak-go { @apply inline-flex items-center px-3 py-1 bg-felt text-onfelt text-sm font-bold; }
</style>
