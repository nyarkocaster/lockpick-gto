<template>
  <div class="h-full flex flex-col min-h-0" data-ruleview :data-rule="rule.id">
    <div class="shrink-0">
      <nav class="text-xs font-semibold uppercase tracking-wider text-muted flex flex-wrap items-center gap-x-1.5" aria-label="Where this rule sits">
        <button class="crumb" data-crumb-map @click="emit('map')">Spot map</button>
        <template v-if="rule.at"><span aria-hidden="true">&rsaquo;</span><span>{{ spotWords(rule.at) }}</span></template>
        <template v-for="a in above" :key="a.id"><span aria-hidden="true">&rsaquo;</span><button class="crumb" :data-crumb="a.id" @click="emit('open', a.id)">{{ a.asks ?? "The rule" }}</button></template>
        <template v-if="rule.parent"><span aria-hidden="true">&rsaquo;</span><span class="text-ink">{{ rule.asks }}</span></template>
      </nav>
      <div class="flex items-end justify-between gap-4 flex-wrap mt-1">
        <h1 class="font-display font-extrabold text-2xl leading-tight tracking-tight max-w-[60ch]" data-rule-title>{{ rule.title }}</h1>
        <div class="text-xs text-muted text-right" data-rule-sample>From {{ rule.sample.flops }} flops, {{ rule.sample.decisions.toLocaleString() }} decisions · <span :title="GRADE_TIP[rule.grade]" class="font-semibold text-ink">{{ GRADE[rule.grade] }}</span></div>
      </div>
    </div>

    <div class="flex-1 min-h-0 mt-3 flex gap-6">
      <section class="flex-1 min-w-0 flex flex-col min-h-0">
        <div class="flex items-baseline justify-between">
          <div class="cap">{{ rule.parent ? "The chart of the rule above, with what this rule adds" : "The rule as a chart" }}</div>
          <button v-if="parent" class="crumb text-sm" data-rule-up @click="emit('open', parent.id)">Back to the rule above</button>
        </div>
        <div class="flex-1 min-h-0 overflow-y-auto border border-rule bg-surface px-4 py-3" data-chain>
          <template v-for="(row, i) in chain" :key="row.slot + i">
            <div v-if="i" class="stem" aria-hidden="true"></div>
            <div v-if="row.state === 'same'" class="same" :data-bubble="row.slot" data-state="same">
              <span class="num num-same">{{ i + 1 }}</span><span class="flex-1">{{ row.bubble.title }}</span><span class="text-xs whitespace-nowrap">same as the rule above</span>
            </div>
            <div v-else class="bub" :class="rule.parent ? 'bub-added' : ''" :data-bubble="row.slot" data-state="own">
              <span class="num" :class="`num-${row.bubble.kind}`">{{ i + 1 }}</span>
              <div class="min-w-0 flex-1">
                <div class="kind" :class="rule.parent ? 'kind-added' : ''">{{ KIND[row.bubble.kind] }}<template v-if="rule.parent"> · added here</template></div>
                <div v-if="row.was" class="text-xs text-muted">The rule above: {{ row.was.title }}</div>
                <div class="font-semibold leading-snug">{{ row.bubble.title }}</div>
                <p class="text-sm mt-0.5">{{ row.bubble.says }}</p>
                <p v-if="row.bubble.source.note" class="text-xs text-muted mt-0.5">{{ row.bubble.source.note }}</p>
                <table v-if="row.bubble.figures.length" class="figs">
                  <tr v-for="f in row.bubble.figures" :key="f.label"><td>{{ f.label }}</td><td class="val">{{ value(f) }}</td><td class="more">{{ more(f) }}</td></tr>
                </table>
              </div>
            </div>
          </template>
        </div>
      </section>

      <aside class="w-[34rem] max-w-[42%] shrink-0 flex flex-col gap-2.5 min-h-0 overflow-y-auto" data-open-questions>
        <div class="flex items-baseline justify-between"><div class="cap">{{ rule.parent ? "Goes deeper from here" : "What this rule leaves open" }}</div><span class="text-xs text-muted">Each opens a narrower rule built on this one</span></div>
        <div v-for="g in kids" :key="g.ask" class="q" :data-ask="g.ask">
          <div class="font-bold">{{ g.ask }}</div>
          <button v-for="c in g.rules" :key="c.id" class="kid" :data-child="c.id" @click="emit('open', c.id)">
            <span class="flex-1 text-left"><span class="block font-semibold leading-snug">{{ c.title }}</span><span class="block text-xs text-muted">{{ headline(c) }} · {{ c.sample.flops }} flops · {{ GRADE[c.grade] }}</span></span><span class="open">Open</span>
          </button>
        </div>
        <div v-for="o in rule.open ?? []" :key="o.ask" class="q q-open" :data-open-ask="o.ask">
          <div class="flex items-baseline justify-between gap-3"><span class="font-bold">{{ o.ask }}</span><span class="text-xs text-muted whitespace-nowrap">{{ o.state === "thin" ? "Too few flops to say" : "Not solved yet" }}</span></div>
          <p class="text-sm mt-0.5">{{ o.note }}</p>
        </div>
        <p v-if="!kids.length && !(rule.open ?? []).length" class="text-sm text-muted" data-no-questions>Nothing narrower has been worked out under this rule yet.</p>
        <div v-if="rule.tried?.length" class="note" data-tried>
          <div class="cap">Tried, and changed too little to earn a rule</div>
          <ul class="list-disc pl-5 text-sm"><li v-for="t in rule.tried" :key="t">{{ t }}</li></ul>
        </div>
        <details class="note" data-rests-on>
          <summary class="cap cursor-pointer">What this rule rests on</summary>
          <p class="text-sm mt-1">{{ rule.sample.spot }}.</p>
          <p class="text-xs text-muted mt-1">{{ rule.sample.flops }} flops, {{ rule.sample.decisions.toLocaleString() }} decisions, solved to {{ rule.sample.accuracy }}% of the pot. Made {{ rule.sample.made }} with {{ rule.sample.engine }}.</p>
          <ul class="list-disc pl-5 text-xs text-muted mt-1"><li v-for="l in rule.sample.limits" :key="l">{{ l }}</li></ul>
        </details>
        <p class="text-xs text-muted">A narrower rule is only made where the solves answer differently from the rule above. Every one is open from the start.</p>
      </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { RULES } from "../../guided/rules/library";
import type { Rule, Figure, BubbleKind } from "../../guided/rules/rule";
import { spotWords, childrenOf, trail, viewChain } from "../../guided/rules/map";

const props = defineProps<{ rule: Rule; pot: string }>();
const emit = defineEmits<{ (e: "open", id: string): void; (e: "map"): void }>();
const KIND: Record<BubbleKind, string> = { balanced: "Balanced play", reason: "Why", tendency: "What the pool does", exploit: "Exploit", risk: "Worth and risk" };
const GRADE = { firm: "Firm", fair: "Fair", thin: "Thin" } as const;
const GRADE_TIP = { firm: "A large sample, and it holds in nine spots of ten", fair: "A fair sample; the figures may move a little with more flops", thin: "Few flops behind it: read it as a first look" } as const;
const above = computed(() => trail(RULES, props.rule));
const parent = computed(() => above.value[above.value.length - 1]);
const chain = computed(() => viewChain(RULES, props.rule));
const kids = computed(() => childrenOf(RULES, props.rule.id));
const num = (v: number, unit: Figure["unit"]) => unit === "pct" ? `${Math.round(v)}%` : unit === "bb" ? `${v.toFixed(2)} bb` : unit === "bb100" ? `${v.toFixed(1)} bb per 100` : unit === "pot" ? `${Math.round(v)}% of the pot` : `${v}`;
const value = (f: Figure) => num(f.value, f.unit);
function more(f: Figure): string {
  const parts: string[] = [];
  if (f.balanced !== undefined) parts.push(`was ${num(f.balanced, f.unit)}`);
  if (f.low !== undefined && f.high !== undefined) parts.push(`from ${num(f.low, f.unit)} to ${num(f.high, f.unit)} across spots`);
  if (f.holds !== undefined) parts.push(`same way in ${Math.round(f.holds * 100)}% of spots`);
  return parts.join(" · ");
}
// one line under a narrower rule's name: its first figure
const headline = (r: Rule) => { const f = r.chain[0]?.figures[0]; return f ? `${f.label}: ${value(f)}` : ""; };
</script>

<style scoped>
.cap { @apply text-[11px] font-bold uppercase tracking-wider text-muted mb-1; }
.crumb { @apply underline hover:text-ink uppercase tracking-wider font-semibold; }
.stem { @apply w-0.5 h-3 ml-[0.8rem] bg-rule; }
.bub { @apply flex items-start gap-3 py-1; }
.bub-added { @apply -mx-2 px-2 py-2 border-l-4 border-gold; background: rgb(var(--gold) / 0.1); }
.same { @apply flex items-center gap-3 py-1 text-sm text-muted; }
.num { @apply w-7 h-7 shrink-0 rounded-full flex items-center justify-center text-xs font-bold bg-felt text-onfelt; }
.num-same { @apply bg-transparent text-muted border border-rule; }
.num-tendency { @apply bg-transparent text-ink border border-gold; background: rgb(var(--gold) / 0.25); }
.num-exploit { background: rgb(var(--gold-hi)); color: rgb(var(--on-gold)); }
.num-risk { @apply bg-transparent text-ink border-2 border-ink; }
.kind { @apply text-[11px] font-bold uppercase tracking-wider text-muted; }
.kind-added { @apply text-ink; }
.figs { @apply mt-1 text-xs w-full; }
.figs td { @apply py-0.5 align-baseline; }
.figs .val { @apply font-bold tabular-nums text-right pl-3 whitespace-nowrap; }
.figs .more { @apply text-muted pl-3; }
.q { @apply border border-rule bg-surface px-3 py-2.5; }
.q-open { @apply border-dashed bg-transparent; }
.kid { @apply w-full mt-1.5 flex items-center gap-3 text-sm border-t border-rule pt-1.5; }
.kid .open { @apply h-9 px-3 flex items-center font-semibold border border-ink shrink-0; }
.kid:hover .open { @apply bg-felt text-onfelt border-felt; }
.note { @apply border border-rule px-3 py-2; }
</style>
