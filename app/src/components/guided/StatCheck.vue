<template>
  <div v-if="check.hero" class="mt-4" data-statcheck>
    <div class="flex flex-wrap items-end gap-3">
      <h4 class="text-sm font-bold">Your figures against a reference</h4>
      <label v-if="check.kind === 'hu' && depths.length" class="field ml-auto text-xs"><span>Stack depth</span>
        <select v-model="depth" class="input py-1 text-xs" data-statcheck-depth>
          <option :value="0">All depths, {{ depths[0] }} to {{ depths[depths.length - 1] }} bb</option>
          <option v-for="d in depths" :key="d" :value="d">{{ d }} bb</option>
        </select>
      </label>
    </div>
    <p class="hint mt-1 text-xs" data-statcheck-source>
      Checked on the {{ check.hands }} {{ KIND_LABEL[check.kind] }} hand{{ check.hands === 1 ? "" : "s" }} dealt to {{ check.hero }}<template v-if="check.allHands !== check.hands"> (the table size most of the {{ check.allHands }} hands were played at; the rest are left out so that one reference fits)</template>.
      <template v-if="check.kind === 'hu'"><b>Reference: balanced play in Lockpick's own solved heads-up charts</b>, the two seats averaged{{ depth ? `, at ${depth} bb` : "" }}. The charts cover the play before the flop and stacks of {{ depths[0] }} to {{ depths[depths.length - 1] }} bb; deeper than that, read the reference as rough.</template>
      <template v-else-if="check.kind === 'short'">There is no reference for tables of this size yet.</template>
      <template v-else><b>Reference: a rule of thumb, not a solve.</b> These are ranges widely quoted for players who win at raked cash games of this size. Table, stakes and rake all move them, so a figure outside one is a reason to look, not proof of a mistake.</template>
      A figure is called above or below only when the whole range the sample allows is outside the reference.
    </p>
    <ul class="mt-2 text-xs divide-y divide-rule border-y border-rule" data-statcheck-rows>
      <li v-for="r in check.rows" :key="r.key" class="flex flex-wrap gap-x-3 gap-y-0.5 py-1.5" :data-statcheck-row="r.key" :data-verdict="r.verdict">
        <span class="w-44 shrink-0 font-bold">{{ r.name }}<span v-if="r.short" class="font-normal text-muted"> · {{ r.short }}</span></span>
        <span class="w-24 shrink-0 tabular-nums" :title="r.chances ? `Likely between ${pc(r.low)} and ${pc(r.high)}` : ''"><template v-if="r.chances"><b :class="clear(r.verdict) ? 'text-accent' : ''">{{ pc(r.share) }}</b> <span class="text-muted">{{ r.made }}/{{ r.chances }}</span></template><template v-else>–</template></span>
        <span class="w-24 shrink-0 tabular-nums text-muted">{{ r.band ? bandText(r.band) : "no reference" }}</span>
        <span class="flex-1 min-w-[16rem]" :class="clear(r.verdict) ? '' : 'text-muted'"><b v-if="clear(r.verdict)">{{ r.verdict === "above" ? "Above." : "Below." }}</b>{{ clear(r.verdict) ? " " : "" }}{{ r.text }}</span>
      </li>
    </ul>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import type { Preflop } from "../../guided/api3";
import { charts } from "../../guided/preflopCharts";
import { bandText, huBands, statCheck, KIND_LABEL, type CheckVerdict } from "../../guided/statCheck";

const props = defineProps<{ text: string }>();
/** the shipped heads-up charts, loaded once the check is on screen */
const loaded = ref<{ stack: number; chart: Preflop }[]>([]);
onMounted(async () => { try { loaded.value = await Promise.all(charts.map(async (c) => ({ stack: c.stack, chart: await c.load() }))); } catch { loaded.value = []; } });
const depths = computed(() => [...new Set(loaded.value.map((c) => c.stack))].sort((a, b) => a - b));
const depth = ref(0);
const bands = computed(() => (loaded.value.length ? huBands(loaded.value.filter((c) => !depth.value || c.stack === depth.value).map((c) => c.chart)) : undefined));
const check = computed(() => statCheck(props.text, bands.value));
const pc = (x: number) => Math.round(x * 100) + "%";
const clear = (v: CheckVerdict) => v === "above" || v === "below";
</script>
