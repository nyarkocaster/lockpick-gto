<template>
  <div class="h-full flex flex-col min-h-0" data-rulemap>
    <div class="shrink-0 flex items-end justify-between gap-4 flex-wrap">
      <div>
        <h1 class="font-display font-extrabold text-2xl leading-tight tracking-tight">Pick a spot in the hand, then open its rule</h1>
        <p class="text-sm text-muted mt-0.5 explain">Heads-up after the flop. Spots are in the order the hand is played; every one is open from the start.</p>
      </div>
      <div class="flex items-center gap-5 flex-wrap">
        <div class="flex items-center gap-2"><span class="lbl">Players</span>
          <div class="flex"><button class="seg seg-on" aria-pressed="true">Heads-up</button><button class="seg seg-off" disabled title="Rules for three players are not built yet">Three</button></div>
        </div>
        <div class="flex items-center gap-2"><span class="lbl">Pot</span>
          <div class="flex" role="group" aria-label="Kind of pot"><button v-for="p in POTS" :key="p.id" class="seg" :class="pot === p.id ? 'seg-on' : ''" :aria-pressed="pot === p.id" :data-pot="p.id" @click="setPot(p.id)">{{ p.label }}</button></div>
        </div>
      </div>
    </div>

    <div class="flex-1 min-h-0 mt-3 flex gap-5">
      <div v-for="(col, ci) in cols" :key="col.street" class="flex-1 min-w-0 flex flex-col min-h-0" :data-col="col.street">
        <div class="flex items-baseline justify-between border-b-2 border-ink pb-1">
          <h2 class="font-display font-extrabold text-xl">{{ col.label }}</h2>
          <span class="text-xs text-muted truncate ml-2">{{ col.sub }}</span>
        </div>
        <div v-if="!col.before" class="mt-3 text-sm text-muted" :data-closed="col.street">Choose how the {{ ci === 1 ? "flop" : "turn" }} ended to see the {{ col.label.toLowerCase() }} spots.</div>
        <div v-else class="flex-1 min-h-0 overflow-y-auto pr-0.5">
          <div class="cap mt-2">The decision</div>
          <button v-for="d in DECISIONS" :key="d.id" class="row" :class="isPicked(col.street, d.id) ? 'row-on' : ''" :data-spot="`${col.street}:${d.id}`" :data-has="has(col, d.id) ? '1' : '0'" @click="pick(col, d.id)">
            <i class="dot" :class="isPicked(col.street, d.id) ? 'dot-on' : has(col, d.id) ? 'dot-rule' : ''" :title="has(col, d.id) ? 'A rule exists for this spot' : 'No rule yet'"></i><span class="flex-1 text-left">{{ d.label }}</span>
          </button>
          <template v-if="ci < 2">
            <div class="cap mt-3">How the {{ col.label.toLowerCase() }} ended, to go on</div>
            <button v-for="e in ENDS" :key="e.id" class="row row-end" :class="ended(ci) === e.id ? 'end-on' : ''" :data-end="`${col.street}:${e.id}`" :aria-pressed="ended(ci) === e.id" @click="setEnd(ci, e.id)">
              <span class="flex-1 text-left">{{ e.label }}</span><i v-if="beyond(col, e.id)" class="dot dot-rule" title="A rule lies this way"></i><span class="arrow" aria-hidden="true">&rarr;</span>
            </button>
          </template>
        </div>
      </div>

      <aside class="w-[24rem] shrink-0 flex flex-col gap-3 min-h-0 overflow-y-auto" data-rulemap-side>
        <div v-if="picked" class="card card-picked" data-picked>
          <div class="text-xs text-muted">{{ spotWords(picked) }}</div>
          <template v-if="here.length">
            <div v-for="r in here" :key="r.id" class="mt-2">
              <div class="font-display font-extrabold text-lg leading-snug" data-picked-title>{{ r.title }}</div>
              <p class="text-sm mt-1">{{ r.chain[0]?.says }}</p>
              <div class="text-xs text-muted mt-1.5"><b class="text-ink">{{ questions(r) }}</b> {{ questions(r) === 1 ? "question" : "questions" }} it leaves open · <b class="text-ink">{{ r.sample.flops }}</b> flops behind it</div>
              <button class="go mt-2 w-full" data-open-rule @click="emit('open', r.id)">Open the rule</button>
            </div>
          </template>
          <p v-else class="text-sm mt-2" data-picked-none>No rule has been written for this spot yet.</p>
        </div>
        <div v-else class="card text-sm text-muted" data-picked-empty>Pick a decision on the left. A filled dot marks a spot that has a rule.</div>

        <div class="card">
          <div class="cap">The rules so far, in the order of the hand</div>
          <p v-if="!sofar.length" class="text-sm text-muted mt-1" data-sofar-none>None for this kind of pot yet.</p>
          <button v-for="r in sofar" :key="r.id" class="link" :data-sofar="r.id" @click="jump(r)"><span class="text-xs text-muted block">{{ spotWords(r.at!) }}</span>{{ r.title }}</button>
        </div>

        <div class="card">
          <div class="cap">This map</div>
          <div class="font-display font-extrabold text-xl" data-spotcount>{{ count.all }} spots</div>
          <p class="text-xs text-muted">{{ count.flop }} on the flop, {{ count.turn }} on the turn, {{ count.river }} on the river, for each kind of pot. Rules exist for {{ sofar.length }} so far.</p>
        </div>
      </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { RULES } from "../../guided/rules/library";
import type { Rule, SpotAt } from "../../guided/rules/rule";
import { STREETS, DECISIONS, ENDS, POTS, spotCount, spotWords, rulesAt, ruleBeyond, rulesInOrder, childrenOf, type Street } from "../../guided/rules/map";

const props = defineProps<{ pot: string; flopEnd: string; turnEnd: string; picked: SpotAt | null }>();
const emit = defineEmits<{ (e: "update:pot", v: string): void; (e: "update:flopEnd", v: string): void; (e: "update:turnEnd", v: string): void; (e: "update:picked", v: SpotAt | null): void; (e: "open", id: string): void }>();
const count = spotCount();
const endWords = (id: string) => ENDS.find((e) => e.id === id)?.short ?? "";
interface Col { street: Street; label: string; sub: string; before: string[] | null }
const cols = computed<Col[]>(() => [
  { street: "flop", label: STREETS[0].label, sub: `${count.flop} spots`, before: [] },
  { street: "turn", label: STREETS[1].label, sub: props.flopEnd ? `after: ${endWords(props.flopEnd)}` : "", before: props.flopEnd ? [props.flopEnd] : null },
  { street: "river", label: STREETS[2].label, sub: props.flopEnd && props.turnEnd ? `after a turn that went: ${endWords(props.turnEnd)}` : "", before: props.flopEnd && props.turnEnd ? [props.flopEnd, props.turnEnd] : null },
]);
const has = (c: Col, d: string) => !!c.before && rulesAt(RULES, { street: c.street, before: c.before, decision: d }, props.pot).length > 0;
const beyond = (c: Col, end: string) => !!c.before && ruleBeyond(RULES, [...c.before, end], props.pot);
const ended = (ci: number) => (ci === 0 ? props.flopEnd : props.turnEnd);
const isPicked = (s: Street, d: string) => !!props.picked && props.picked.street === s && props.picked.decision === d;
function pick(c: Col, d: string) { if (c.before) emit("update:picked", { street: c.street, before: [...c.before], decision: d }); }
// choosing how a street ended opens the next street; a spot picked further on no longer stands
function setEnd(ci: number, id: string) {
  if (ci === 0) { if (props.flopEnd !== id) { emit("update:flopEnd", id); emit("update:turnEnd", ""); if (props.picked && props.picked.street !== "flop") emit("update:picked", null); } }
  else if (props.turnEnd !== id) { emit("update:turnEnd", id); if (props.picked?.street === "river") emit("update:picked", null); }
}
function setPot(id: string) { emit("update:pot", id); }
const here = computed(() => (props.picked ? rulesAt(RULES, props.picked, props.pot) : []));
const sofar = computed(() => rulesInOrder(RULES, props.pot));
const questions = (r: Rule) => childrenOf(RULES, r.id).length + (r.open?.length ?? 0);
function jump(r: Rule) { const at = r.at!; emit("update:flopEnd", at.before[0] ?? props.flopEnd); emit("update:turnEnd", at.before[1] ?? (at.before.length ? "" : props.turnEnd)); emit("update:picked", { street: at.street, before: [...at.before], decision: at.decision }); }
</script>

<style scoped>
.lbl { @apply text-xs font-semibold text-muted; }
.cap { @apply text-[11px] font-bold uppercase tracking-wider text-muted mb-1; }
.seg { @apply h-9 px-3 text-sm font-semibold border border-rule bg-surface -ml-px first:ml-0 hover:border-ink; }
.seg-on { @apply bg-felt text-onfelt border-felt; }
.seg-off { @apply text-muted border-dashed bg-transparent cursor-not-allowed hover:border-rule; }
.row { @apply w-full min-h-[2.5rem] mb-1.5 px-3 py-1.5 flex items-center gap-2.5 text-sm leading-snug border border-rule bg-surface hover:border-ink; }
.row-on { @apply bg-felt text-onfelt border-felt font-semibold; }
.row-end { @apply bg-transparent; }
.end-on { @apply font-semibold border-gold; background: rgb(var(--gold) / 0.18); }
.dot { @apply inline-block w-2.5 h-2.5 rounded-full border border-rule shrink-0; }
.dot-rule { @apply bg-ink border-ink; }
.dot-on { @apply bg-gold border-gold; }
.arrow { @apply text-muted; }
.end-on .arrow { @apply text-ink; }
.card { @apply border border-rule bg-surface px-4 py-3; }
.card-picked { @apply border-2 border-gold; }
.go { @apply h-10 font-bold text-sm border; background: rgb(var(--gold-hi)); color: rgb(var(--on-gold)); border-color: rgb(var(--gold)); }
.go:hover { background: rgb(var(--gold)); }
.link { @apply block w-full text-left text-sm font-semibold py-1.5 border-t border-rule first:border-t-0 hover:underline; }
</style>
