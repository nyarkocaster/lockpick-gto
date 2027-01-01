<template>
  <!-- Two drills on a whole range, asked at decisions found by walking the solve:
       "kind": what does this kind of hand mostly do here; "bluff": which of these weak hands does the solve bet. -->
  <div class="flex-1 min-h-0 grid gap-2" :class="narrow ? 'grid-cols-1 overflow-y-auto content-start' : roomy ? 'grid-cols-[minmax(0,1fr)_21rem]' : 'grid-cols-[minmax(0,1fr)_15rem]'" data-rangedrill>
    <section class="min-h-0 min-w-0 border border-rule bg-surface p-4 overflow-y-auto flex flex-col">
      <div v-if="error" class="text-sm" role="alert"><b class="text-danger">{{ error }}</b> <button class="underline font-bold ml-2" @click="next">Try another decision</button></div>
      <div v-else-if="!q" class="h-full flex items-center justify-center text-sm text-muted" role="status">Finding a decision…</div>
      <div v-else :key="`q${qid}`" class="rd-stage" :class="narrow ? '' : 'rd-wide'">
        <div class="rd-ask rd-in">
        <p class="text-sm text-muted" data-rd-line>{{ q.line }}</p>
        <div class="mt-2 flex items-center gap-4 flex-wrap">
          <div class="flex gap-1.5 rd-deal"><PlayingCard v-for="i in 5" :key="i" look="table" :size="roomy && tall ? 'xl' : tall || mode !== 'bluff' ? 'lg' : 'md'" :card="showBoard(q.node.board)[i - 1] ?? ''" /></div>
          <div class="text-base"><div><b>{{ names[q.node.player] }}</b> to act</div><div class="tabular-nums text-muted" data-rd-pot>Pot {{ fmt(q.potNow) }}{{ q.toCall > 0 ? ` · ${fmt(q.toCall)} to call` : "" }}</div></div>
        </div>

        <!-- what does this kind of hand do -->
        <template v-if="mode === 'kind' && q.kind">
          <h2 class="mt-5 font-display font-extrabold text-2xl leading-snug" data-rd-question>{{ q.kind.name }} here ({{ pc(q.kind.share) }} of the range): what does the solve mostly do with it?</h2>
          <p class="text-sm text-muted">“Mostly” is more than 60% of the time. If no play reaches that, the answer is “Mixed”.</p>
          <div class="mt-3 flex flex-wrap gap-2.5">
            <button v-for="(o, i) in q.kind.options" :key="o.id" class="rd-opt" :class="answered ? (o.id === q.kind.answer ? 'rd-right rd-stamp' : picked === o.id ? 'rd-wrong rd-shake' : 'opacity-60') : ''" :disabled="answered" :data-rd-opt="o.id" @click="answerKind(o.id)">
              <span class="key">{{ i + 1 }}</span><span class="font-bold">{{ o.name }}</span>
            </button>
          </div>
          <div v-if="answered" class="mt-4 border-t border-rule pt-3 rd-rise" data-rd-answer>
            <p class="text-base font-bold"><span class="badge badge-lg" :class="right ? 'b-best' : 'b-mistake'">{{ right ? "Right" : "Not this time" }}</span> <span class="ml-2">{{ q.kind.says }}</span></p>
            <div class="mt-2 max-w-xl">
              <div v-for="(a, i) in q.node.actions" :key="i" class="flex items-center gap-2 text-sm py-0.5"><span class="w-32 shrink-0 truncate">{{ actName(i) }}</span><div class="flex-1 h-2.5 bg-rule overflow-hidden"><div class="h-full rd-grow" :style="{ width: `${q.kind.mix[i] * 100}%`, background: colors[i], animationDelay: `${120 + i * 60}ms` }"></div></div><span class="w-10 text-right tabular-nums">{{ pc(q.kind.mix[i]) }}</span></div>
            </div>
            <p class="mt-2 text-sm">For example: <span v-for="(h, i) in q.kind.examples" :key="h.hand"><b class="font-mono">{{ h.hand }}</b> {{ h.does }}{{ i < q.kind.examples.length - 1 ? "; " : "." }}</span></p>
            <p v-if="q.kind.whole" class="mt-1 text-sm text-muted">{{ q.kind.whole }}</p>
          </div>
        </template>

        <!-- pick the bluffs -->
        <template v-if="mode === 'bluff' && q.bluff">
          <h2 class="mt-5 font-display font-extrabold text-2xl leading-snug" data-rd-question>{{ q.bluff.pairs ? "Each of these hands is weak here: no pair, or a small pair." : "None of these hands has a pair." }} Which does the solve {{ q.bluff.verb }} here as a bluff, more often than not?</h2>
          <p class="text-sm text-muted">Tick every hand you think it {{ q.bluff.verb }}s at least half the time, then check. The whole range {{ q.bluff.verb }}s {{ pc(q.bluff.rangeAgg) }} of the time here.</p>
          <div class="mt-3 flex flex-wrap rd-deal" :class="tall ? 'gap-3' : 'gap-2'">
            <button v-for="(h, i) in q.bluff.hands" :key="h.hand" class="rd-hand" :class="[ticked.has(h.hand) ? 'rd-ticked' : '', answered ? (ticked.has(h.hand) === h.bets ? 'rd-right rd-stamp' : 'rd-wrong rd-shake') : '']" :style="{ animationDelay: answered ? `${i * 70}ms` : '' }" :disabled="answered" :aria-pressed="ticked.has(h.hand)" :data-rd-hand="h.hand" @click="tick(h.hand)">
              <span class="flex gap-1"><PlayingCard look="table" :size="roomy && tall ? 'lg' : 'md'" :card="h.hand.slice(0, 2)" /><PlayingCard look="table" :size="roomy && tall ? 'lg' : 'md'" :card="h.hand.slice(2)" /></span>
              <span class="mt-1 text-xs"><span class="key">{{ i + 1 }}</span> {{ ticked.has(h.hand) ? (q.bluff.verb === "bet" ? "Bets" : "Raises") : "Does not" }}</span>
              <span v-if="answered" class="mt-0.5 text-xs tabular-nums" :data-rd-freq="h.hand"><b>{{ pc(h.agg) }}</b> · {{ h.what }}</span>
            </button>
          </div>
          <button v-if="!answered" class="p-go mt-3" data-rd-check @click="answerBluff">Check <span class="key">Enter</span></button>
          <div v-else class="mt-4 border-t border-rule pt-3 rd-rise" data-rd-answer>
            <p class="text-base font-bold"><span class="badge badge-lg" :class="right ? 'b-best' : 'b-mistake'">{{ score }} of {{ q.bluff.hands.length }} right</span> <span class="ml-2">The solve {{ q.bluff.verb }}s {{ q.bluff.hands.filter((h) => h.bets).map((h) => pretty(h.hand)).join(", ") || "none of these" }}.</span></p>
            <p class="mt-1 text-sm">{{ q.bluff.says }}</p>
          </div>
        </template>

        <!-- prices: what the call has to win, then how much of the range has to continue, then what the solve does -->
        <template v-if="mode === 'price' && q.price">
          <h2 class="mt-5 font-display font-extrabold text-2xl leading-snug" data-rd-question>{{ q.price.asks[stage > 1 ? 1 : stage] }}</h2>
          <p class="text-sm text-muted">{{ q.price.told }}</p>
          <div class="mt-3 flex flex-wrap gap-2.5">
            <button v-for="(o, i) in q.price.parts[Math.min(stage, q.price.parts.length - 1)].options" :key="`${stage}-${o}`" class="rd-opt" :class="partDone ? (o === q.price.parts[Math.min(stage, q.price.parts.length - 1)].answer ? 'rd-right rd-stamp' : pickedN === o ? 'rd-wrong rd-shake' : 'opacity-60') : ''" :disabled="partDone" :data-rd-opt="o" @click="answerPrice(o)">
              <span class="key">{{ i + 1 }}</span><span class="font-bold tabular-nums">{{ o }}%</span>
            </button>
          </div>
          <div v-if="partDone" :key="stage" class="mt-4 border-t border-rule pt-3 rd-rise" data-rd-answer>
            <p class="text-base font-bold"><span class="badge badge-lg" :class="right ? 'b-best' : 'b-mistake'">{{ right ? "Right" : "Not this time" }}</span> <span class="ml-2">{{ q.price.parts[Math.min(stage, q.price.parts.length - 1)].why }}</span></p>
            <ul v-if="answered" class="mt-2 space-y-0.5 text-sm" data-rd-solve><li v-for="t in q.price.says" :key="t">{{ t }}</li></ul>
            <button v-if="!answered" class="p-go mt-3" data-rd-part @click="nextPart">And the range? <span class="key">Enter</span></button>
          </div>
        </template>

        <div v-if="answered" class="mt-4 flex items-center gap-3 rd-rise">
          <button class="p-go" data-rd-next @click="next">Next question <span class="key">Enter</span></button>
          <button v-if="canShow" class="underline text-sm" @click="$emit('show', q.history)">Open this decision in the result</button>
        </div>
        </div>
        <!-- the range at this decision: first only which hands are in it, then, with the answer, what each one does -->
        <div v-if="chart && (!narrow || answered)" class="rd-chart rd-in" data-rd-chart>
          <div class="flex items-baseline justify-between gap-2 text-sm"><b>{{ names[q.node.player].replace(/^You \((.*)\)$/, "$1") }}: the range here</b><span class="text-muted whitespace-nowrap" data-rd-chart-says>{{ answered ? "What each hand does" : "Which hands are in it" }}</span></div>
          <div :key="answered ? 'open' : 'shut'" class="mt-1.5" :class="answered ? 'rd-resolve' : ''"><HandGrid :grid="chart.cells" :colors="chart.colors" :selected="null" :lit="chart.lit" :picked="chart.ringed" :actions="answered ? q.node.actions.map((_a, i) => actName(i)) : undefined" :values="false" /></div>
          <div class="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs min-h-[1.25rem]">
            <template v-if="answered"><span v-if="chart.ringed" class="text-muted w-full">Ringed: the squares of the five hands.</span><span v-for="(a, i) in q.node.actions" :key="i" class="inline-flex items-center gap-1 rd-rise" :style="{ animationDelay: `${i * 50}ms` }"><i class="inline-block w-2.5 h-2.5" :style="{ background: colors[i] }"></i>{{ actName(i) }} <b class="tabular-nums">{{ pc(q.node.action_freqs[i]) }}</b></span></template>
            <span v-else class="text-muted">{{ chart.litWhat }} What each hand does shows with the answer.</span>
          </div>
        </div>
      </div>
    </section>
    <aside class="border border-rule bg-surface p-3 text-sm" data-rd-session>
      <b class="font-display text-base">This session</b>
      <div class="mt-2 grid grid-cols-3 gap-1.5 text-center">
        <div class="rd-tile"><b class="tabular-nums" data-rd-asked>{{ asked }}</b><span>question{{ asked === 1 ? "" : "s" }}</span></div>
        <div class="rd-tile"><b class="tabular-nums" data-rd-pct>{{ asked ? Math.round((got / asked) * 100) + "%" : "–" }}</b><span>right</span></div>
        <div class="rd-tile" :class="streak >= 3 ? 'rd-tile-hot' : ''"><b :key="streak" class="tabular-nums rd-pop" data-rd-streak>{{ streak }}</b><span>in a row</span></div>
      </div>
      <div class="mt-2 flex items-center gap-1 min-h-[0.875rem]" aria-hidden="true" data-rd-dots><i v-for="(r, i) in recent" :key="asked - recent.length + i" class="rd-dot rd-pop" :class="r ? 'rd-dot-right' : 'rd-dot-wrong'"></i><i v-for="i in Math.max(0, 14 - recent.length)" :key="`e${i}`" class="rd-dot"></i></div>
      <p class="mt-1 text-xs text-muted tabular-nums">{{ asked ? `Best run this session: ${bestRun} in a row.` : "The last answers show here, newest on the right." }}</p>
      <table v-if="asked" class="mt-3 w-full text-xs tabular-nums" data-rd-streets>
        <thead><tr class="text-muted text-left"><th class="font-normal">Street</th><th class="font-normal text-right">Asked</th><th class="font-normal text-right">Right</th></tr></thead>
        <tbody><tr v-for="s in STREET" v-show="byStreet[s]" :key="s"><td class="capitalize">{{ s }}</td><td class="text-right">{{ byStreet[s]?.[0] }}</td><td class="text-right">{{ byStreet[s] ? Math.round((byStreet[s][1] / byStreet[s][0]) * 100) : 0 }}%</td></tr></tbody>
      </table>
      <p class="explain mt-3 text-xs text-muted">{{ mode === "price" ? "Each question is a bet or a raise this solve really makes. First the price for one hand: how often a call has to win. Then the rule of thumb for the whole range: how much of it has to continue so that a bet with nothing does not profit by itself. Then what the solve does, which is often not what the rule says." : mode === "kind"
        ? "Each question is a decision from this solve, reached by playing the solve's own lines, and one kind of hand from the range there. The aim is rules you can carry to the table: what top pair does here, what a draw does."
        : "Each question is a decision where the solve bets or raises with part of its range, and five hands with no pair. A solve picks its bluffs by what the hand can become and what it blocks, so look for draws and for cards that take away the other player's strong hands." }}</p>
      <p class="mt-2 text-xs text-muted">Decisions are found for the seat chosen under “Play as”. Results count on the Progress page of Practice.</p>
    </aside>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import PlayingCard from "./PlayingCard.vue";
import HandGrid from "./HandGrid.vue";
import type * as Api from "../../guided/api";
import { facingBet, facingWords, type PEngine } from "../../guided/practice";
import { classify, MADE } from "../../guided/handClass";
import { actionColors } from "../../guided/coach";
import { asYou, showBoard, SUIT_SYMBOL } from "../../guided/data";
import { logDecision } from "../../guided/progress";

const props = defineProps<{
  mode: "kind" | "bluff" | "price"; engine: PEngine; which: "base" | "locked"; hero: number; names: string[];
  fmt: (chips: number) => string; narrow?: boolean; canShow?: boolean; active?: boolean;
}>();
defineEmits<{ (e: "show", history: number[]): void }>();

type Node = Api.NodeView;
interface Kind { /** every hand of this kind, for the chart */ hands: string[]; name: string; share: number; mix: number[]; options: { id: string; name: string }[]; answer: string; says: string; examples: { hand: string; does: string }[]; whole: string }
interface Bluff { /** small pairs are among the five (a river, where they are bluffs too) */ pairs: boolean; verb: "bet" | "raise"; rangeAgg: number; hands: { hand: string; agg: number; bets: boolean; what: string }[]; says: string }
interface PricePart { options: number[]; answer: number; why: string }
interface Price { asks: string[]; told: string; parts: PricePart[]; says: string[] }
interface Question { history: number[]; node: Node; line: string; toCall: number; /** everything in the middle, a bet being faced included */ potNow: number; kind?: Kind; bluff?: Bluff; price?: Price }

const q = ref<Question | null>(null); const error = ref("");
const answered = ref(false); const right = ref(false); const picked = ref(""); const ticked = ref(new Set<string>()); const score = ref(0);
const asked = ref(0); const got = ref(0);
/** room for the large cards and the wide session panel */
const roomy = ref(typeof window === "undefined" || window.innerWidth >= 1360);
/** height for the large cards: on a short screen the five hands and their answer have to fit without scrolling */
const tall = ref(typeof window === "undefined" || window.innerHeight >= 860);
/** this session: the last answers, the run of right ones, and the count by street */
const recent = ref<boolean[]>([]); const streak = ref(0); const bestRun = ref(0); const byStreet = ref<Record<string, [number, number]>>({}); const qid = ref(0);
function count(ok: boolean) {
  asked.value += 1; if (ok) got.value += 1; recent.value = [...recent.value, ok].slice(-14); streak.value = ok ? streak.value + 1 : 0; bestRun.value = Math.max(bestRun.value, streak.value);
  const st = STREET[Math.max(0, (q.value?.node.board.length ?? 3) - 3)]; const was = byStreet.value[st] ?? [0, 0]; byStreet.value = { ...byStreet.value, [st]: [was[0] + 1, was[1] + (ok ? 1 : 0)] };
}
/** the price drill asks twice at one decision: 0, the price of the call; 1, the range; and whether the part on screen is answered */
const stage = ref(0); const partDone = ref(false); const pickedN = ref(-1);
const pc = (x: number) => `${Math.round(x * 100)}%`;
const card = (c: string) => (c[0] === "T" ? "10" : c[0]) + (SUIT_SYMBOL[c[1]] ?? c[1]);
const groupOf = (a: string) => (/^Fold/.test(a) ? "fold" : /^(Check|Call)/.test(a) ? "passive" : "aggressive");
const colors = computed(() => actionColors(q.value?.node.actions ?? []));
const actName = (i: number) => { const v = q.value!.node; const w = v.actions[i].replace(/\s*-?\d+(\.\d+)?$/, ""); return v.action_amounts[i] > 0 && !/^(Call|Check|Fold)/.test(w) ? `${w} ${props.fmt(v.action_amounts[i])}` : w; };
const STREET = ["flop", "turn", "river"];
const RANKS = "AKQJT98765432";
/** the square of the 13 by 13 chart a hand sits in: pairs on the diagonal, suited above it, offsuit below */
const cellOf = (hand: string) => { const a = RANKS.indexOf(hand[0]), b = RANKS.indexOf(hand[2]); const hi = Math.min(a, b), lo = Math.max(a, b); return a === b ? a * 13 + a : hand[1] === hand[3] ? hi * 13 + lo : lo * 13 + hi; };
/** The chart beside the question. Before the answer every square is one plain tone, so it shows only which hands are in
    the range and how much of each; with the answer the squares take the colours of the plays. */
const chart = computed(() => {
  const v = q.value?.node as (Node & { grid?: Api.Cell[] }) | undefined; if (!v?.grid || v.grid.length !== 169) return null;
  const open = answered.value;
  const cells = open ? v.grid : v.grid.map((c) => ({ ...c, freqs: [1], ev: 0, equity: 0 }));
  let lit: boolean[] | undefined; let litWhat = ""; let ringed: Set<number> | undefined;
  const mark = (hands: string[]) => { const on = new Set(hands.map(cellOf)); return v.grid!.map((_c, i) => on.has(i)); };
  if (props.mode === "kind" && q.value?.kind) { lit = mark(q.value.kind.hands); litWhat = `Lit: the squares that hold ${q.value.kind.name.toLowerCase()}.`; }
  else if (props.mode === "bluff" && q.value?.bluff && open) ringed = new Set(q.value.bluff.hands.map((h) => cellOf(h.hand)));
  return { cells, colors: open ? colors.value : ["rgb(128 124 114)"], lit, litWhat, ringed };
});
const pretty = (hand: string) => card(hand.slice(0, 2)) + card(hand.slice(2));
/** three hands of a kind that show its range of play: the one that bets most, the one that bets least, and a heavy one between */
function spread<T extends { hand: string; w: number; freqs: number[] }>(list: T[]): T[] {
  const byTop = [...list].sort((x, y) => y.w - x.w); const out: T[] = [];
  const key = (h: T) => h.freqs.indexOf(Math.max(...h.freqs));
  for (const h of byTop) { if (!out.some((o) => key(o) === key(h))) out.push(h); if (out.length === 3) break; }
  for (const h of byTop) { if (out.length === 3) break; if (!out.includes(h) && !out.some((o) => o.hand.replace(/[shdc]/g, "") === h.hand.replace(/[shdc]/g, ""))) out.push(h); }
  return out;
}
const lastAsked: string[] = [];

/** every hand of the range at a decision, with how it is classed and what it does */
function handsOf(v: Node) {
  return v.combos.filter((c) => c.weight > 1e-6).map((c) => { const k = classify(c.hand, v.board); return { hand: c.hand, w: c.weight, freqs: c.freqs, eq: typeof (c as { equity?: number }).equity === "number" ? (c as { equity: number }).equity : null, made: k.made, draws: k.draws, name: MADE.indexOf(k.made) >= MADE.indexOf("Ace high") && k.draws.length ? k.draws[0] : k.made }; });
}
const aggOf = (v: Node, freqs: number[]) => v.actions.reduce((t, a, i) => t + (groupOf(a) === "aggressive" ? freqs[i] ?? 0 : 0), 0);

function makeKind(v: Node): Kind | null {
  const hs = handsOf(v); const total = hs.reduce((t, h) => t + h.w, 0); if (total <= 0) return null;
  const by = new Map<string, typeof hs>(); for (const h of hs) by.set(h.name, [...(by.get(h.name) ?? []), h]);
  const kinds = [...by].map(([name, list]) => ({ name, list, share: list.reduce((t, h) => t + h.w, 0) / total })).filter((k) => k.share >= 0.03 && k.list.length >= 2);
  if (kinds.length < 2) return null;
  // one that was not asked a moment ago, the bigger kinds more often
  const fresh = kinds.filter((k) => !lastAsked.includes(k.name)); const pool = fresh.length ? fresh : kinds;
  let r = Math.random() * pool.reduce((t, k) => t + Math.sqrt(k.share), 0); const k = pool.find((x) => (r -= Math.sqrt(x.share)) <= 0) ?? pool[0];
  lastAsked.push(k.name); if (lastAsked.length > 3) lastAsked.shift();
  const w = k.list.reduce((t, h) => t + h.w, 0); const mix = v.actions.map((_a, i) => k.list.reduce((t, h) => t + h.w * (h.freqs[i] ?? 0), 0) / w);
  const facing = v.actions.some((a) => /^Fold/.test(a)); const g = { fold: 0, passive: 0, aggressive: 0 }; v.actions.forEach((a, i) => (g[groupOf(a)] += mix[i]));
  const words = { fold: "Fold", passive: facing ? "Call" : "Check", aggressive: facing ? "Raise" : "Bet" };
  const options = (["fold", "passive", "aggressive"] as const).filter((id) => v.actions.some((a) => groupOf(a) === id)).map((id) => ({ id: id as string, name: words[id] }));
  options.push({ id: "mixed", name: "Mixed" });
  const top = (Object.entries(g) as [keyof typeof g, number][]).sort((x, y) => y[1] - x[1])[0];
  const answer = top[1] > 0.6 ? top[0] : "mixed";
  const sizes = v.actions.map((a, i) => ({ a, i })).filter((x) => groupOf(x.a) === "aggressive" && mix[x.i] >= 0.05);
  const says = `${k.name} ${answer === "mixed" ? `is mixed here: ${(Object.entries(g) as [keyof typeof g, number][]).filter((x) => x[1] >= 0.05).sort((x, y) => y[1] - x[1]).map(([id, f]) => `${words[id].toLowerCase()} ${pc(f)}`).join(", ")}` : `${words[top[0]].toLowerCase()}s ${pc(top[1])} of the time`}${answer === "aggressive" && sizes.length > 1 ? `, split over ${sizes.length} sizes` : ""}.`;
  const third = (i: number) => { const w = v.actions[i]; return /^Check/.test(w) ? "checks" : /^Call/.test(w) ? "calls" : /^Fold/.test(w) ? "folds" : /^All-in/.test(w) ? "goes all-in" : /^Raise/.test(w) ? `raises to ${props.fmt(v.action_amounts[i])}` : `bets ${props.fmt(v.action_amounts[i])}`; };
  const does = (h: (typeof hs)[number]) => { const i = h.freqs.indexOf(Math.max(...h.freqs)); return `${h.freqs[i] > 0.95 ? "always" : "mostly"} ${third(i)}${h.freqs[i] > 0.95 ? "" : ` (${pc(h.freqs[i])})`}`; };
  const examples = spread(k.list).map((h) => ({ hand: pretty(h.hand), does: does(h) }));
  const wholeAgg = aggOf(v, v.action_freqs); const mine = g.aggressive;
  const whole = v.actions.some((a) => groupOf(a) === "aggressive") ? `The whole range ${facing ? "raises" : "bets"} ${pc(wholeAgg)} of the time here, so this kind of hand does it ${Math.abs(mine - wholeAgg) < 0.08 ? "about as often as the range" : mine > wholeAgg ? "more than the range" : "less than the range"}.` : "";
  return { hands: k.list.map((h) => h.hand), name: k.name, share: k.share, mix, options, answer, says, examples, whole };
}
const actNameOf = (v: Node, i: number) => { const w = v.actions[i].replace(/\s*-?\d+(\.\d+)?$/, ""); return v.action_amounts[i] > 0 && !/^(Call|Check|Fold)/.test(w) ? `${w} ${props.fmt(v.action_amounts[i])}` : w; };

function makeBluff(v: Node): Bluff | null {
  const rangeAgg = aggOf(v, v.action_freqs); if (rangeAgg < 0.1) return null;
  // Before the river a bluff is a hand with no pair. On the river there are no draws left and far fewer such hands, so
  // the small pairs count too, but only one that wins under a third of the time against the other range: a bet with
  // it cannot be for value. (88 on K 9 6 4 2 after a checked turn wins most of the time, and its bet is for value.)
  // Where the solve gives no such number (three players), pairs stay out.
  const river = v.board.length >= 5; const at = (m: string) => MADE.indexOf(m as (typeof MADE)[number]);
  const isWeak = (h: ReturnType<typeof handsOf>[number]) => at(h.made) >= at("Ace high") || (river && (h.made === "Low pair" || h.made === "Middle pair") && h.eq !== null && h.eq < 0.33);
  const weak = handsOf(v).filter(isWeak).map((h) => ({ ...h, agg: aggOf(v, h.freqs) }));
  const yes = weak.filter((h) => h.agg >= (river ? 0.5 : 0.6)), no = weak.filter((h) => h.agg <= 0.2);
  if (!yes.length || !no.length || yes.length + no.length < 5) return null;
  const shuffle = <T,>(a: T[]) => a.map((x) => [Math.random(), x] as const).sort((x, y) => x[0] - y[0]).map((x) => x[1]);
  // Five hands that differ from each other. A hand's sort is its made hand, its draw and its top card; its ranks are
  // its two cards without suits. No two of the five share their ranks, and each side takes one hand of a sort before
  // it takes a second. Hands that are hardly in the range are left out when there are enough without them.
  type W = (typeof weak)[number];
  const ranks = (h: W) => h.hand[0] + h.hand[2]; const sort = (h: W) => `${h.made}|${h.draws[0] ?? ""}|${h.hand[0]}`; const loose = (h: W) => `${h.made}|${h.draws[0] ?? ""}`;
  const heavy = Math.max(...weak.map((h) => h.w)) * 0.2; const solid = (list: W[]) => { const k = list.filter((h) => h.w >= heavy); return k.length >= 3 ? k : list; };
  const usedRanks = new Set<string>();
  const take = (list: W[], n: number, first: string[] = []): W[] => {
    const out: W[] = []; const pool = shuffle(solid(list));
    const count = (key: (h: W) => string, h: W) => out.filter((o) => key(o) === key(h)).length;
    while (out.length < n) {
      const free = pool.filter((h) => !out.includes(h) && !usedRanks.has(ranks(h))); if (!free.length) break;
      // a sort the other side has too comes first, once: the same kind of hand played two ways is the telling pair
      const want = first.find((k) => !out.some((o) => loose(o) === k) && free.some((h) => loose(h) === k));
      const pick = (want ? free.filter((h) => loose(h) === want) : free).sort((x, y) => count(loose, x) - count(loose, y) || count(sort, x) - count(sort, y))[0];
      out.push(pick); usedRanks.add(ranks(pick));
    }
    return out;
  };
  // two or three on each side when the range allows, so that "all of them" and "one of them" are rare answers
  const nYes = Math.max(1, Math.min(yes.length, Math.random() < 0.5 ? 2 : 3)); const nNo = Math.max(1, Math.min(no.length, 5 - nYes));
  const pickY = take(yes, Math.min(yes.length, 5 - nNo)); const pickN = take(no, 5 - pickY.length, [...new Set(pickY.map(loose))]);
  if (pickY.length + pickN.length < 5) pickY.push(...take(yes.filter((h) => !pickY.includes(h)), 5 - pickY.length - pickN.length));
  const what = (h: W) => [h.made === "Ace high" ? "ace high" : h.made === "No pair" ? "no pair" : h.made.toLowerCase(), ...h.draws.map((d) => d.toLowerCase())].join(", ");
  const hands = shuffle([...pickY, ...pickN]).map((h) => ({ hand: h.hand, agg: h.agg, bets: h.agg >= 0.5, what: what(h) }));
  if (hands.length < 4) return null;
  const draws = (hs: typeof pickY) => hs.filter((h) => h.draws.length).length;
  const verb = v.actions.some((a) => /^Fold/.test(a)) ? "raise" : "bet";
  const dy = draws(pickY), dn = draws(pickN);
  const ace = (hs: typeof pickY) => hs.filter((h) => h.made === "Ace high").length;
  // on a river, where the solve gives each hand's chance to win: the hands left unbet are the ones that can still win a checked pot
  const mean = (hs: W[]) => (hs.length && hs.every((h) => h.eq !== null) ? hs.reduce((t, h) => t + (h.eq as number), 0) / hs.length : null);
  const ey = mean(pickY), en = mean(pickN);
  const says = river && ey !== null && en !== null && en - ey >= 0.08 ? `Checked down, the hands it does not ${verb} win about ${pc(en)} of the time here, and the ones it ${verb}s about ${pc(ey)}. A hand that can still win at showdown has less to gain from a bluff; the solve bluffs with the hands that cannot win any other way.`
    : pickN.length && ace(pickN) / pickN.length >= 0.75 && ace(pickY) / pickY.length <= 0.34 ? `The ones it does not ${verb} are mostly ace high. An ace can still win at showdown when the hand is checked down, so it has less to gain from a bluff. The hands with nothing at all gain the most from making the other player fold.`
    : dy / pickY.length - dn / Math.max(1, pickN.length) >= 0.34 ? `${dy} of the ${pickY.length} it ${verb}s ${dy === 1 ? "has" : "have"} a draw, against ${dn} of the ${pickN.length} it does not: here the bluffs are mostly the hands that can still become something.`
    : dy === 0 && dn === 0 ? "None of these has a draw, so the choice is in the cards themselves: a bluff that holds cards the other player's strong hands need works more often, and one that holds cards from the hands that would fold works less."
    : `Draws do not sort these (${dy} of ${pickY.length} against ${dn} of ${pickN.length}), so look at the cards themselves: which hands hold cards the other player's strong hands need, and which hold cards from the hands that would fold.`;
  const pair = pickY.map((y) => [y, pickN.find((n) => loose(n) === loose(y))] as const).find((x) => x[1]);
  const telling = pair ? ` Look at ${pretty(pair[0].hand)} and ${pretty(pair[1]!.hand)}: the same kind of hand (${what(pair[0])}), and the solve ${verb}s the first ${pc(pair[0].agg)} of the time and the second ${pc(pair[1]!.agg)}.` : "";
  return { pairs: [...pickY, ...pickN].some((h) => at(h.made) < at("Ace high")), verb, rangeAgg, hands, says: says + telling };
}

/** Four choices in whole per cent around the right one, the usual wrong sums among them. */
function choices(answer: number, traps: number[]): number[] {
  const a = Math.round(answer * 100); const out = [a];
  for (const t of [...traps.map((x) => Math.round(x * 100)), a + 12, a - 12, a + 21, a - 21, a + 7]) { if (out.length === 4) break; if (t > 0 && t < 100 && out.every((o) => Math.abs(o - t) >= 4)) out.push(t); }
  return out.sort((x, y) => x - y);
}
function makePrice(v: Node, toCall: number, ownBet: boolean, last: string): Price | null {
  if (!v.actions.some((a) => /^Fold/.test(a)) || !(toCall > 0)) return null;
  // with three players: who has matched the bet already, and who still has to answer it
  const w = v as Node & { invested?: number[]; folded?: boolean[] }; const top = w.invested ? Math.max(...w.invested) : 0;
  const called = w.invested ? w.invested.filter((x, p) => !w.folded?.[p] && p !== v.player && Math.abs(x - top) < 1e-9).length - 1 : 0;
  const toAnswer = w.invested ? w.invested.filter((x, p) => !w.folded?.[p] && x < top - 1e-9).length : 1;
  const many = toAnswer > 1;
  // the bettor's stake is what there is to call, when the player facing it has put nothing in on this street. Once
  // another player has called, the rule of thumb has been met or not already, and only the price is asked
  // a two-player decision's pot counts matched chips only; a three-player one counts everything put in
  const pot = w.invested ? v.pot : v.pot + toCall;
  const f = facingBet(pot, toCall, ownBet || called > 0 ? undefined : toCall); if (!f) return null;
  const before = pot - toCall; const continues = 1 - v.actions.reduce((t, a, i) => t + (/^Fold/.test(a) ? v.action_freqs[i] : 0), 0);
  const parts: PricePart[] = [{ options: choices(f.need, [toCall / Math.max(1e-9, before), f.mdf ?? 1 - f.need, toCall / v.pot]), answer: Math.round(f.need * 100),
    why: `${props.fmt(toCall)} to call, to win the ${props.fmt(pot)} already there: ${props.fmt(toCall)} out of ${props.fmt(pot + toCall)} is ${pc(f.need)}.` }];
  const asks = [`${last}. How often does a call have to win to break even?`];
  if (f.mdf !== null && !many) {
    parts.push({ options: choices(f.mdf, [f.need, 1 - f.mdf, before / (before + 2 * toCall)]), answer: Math.round(f.mdf * 100),
      why: `The bet stakes ${props.fmt(toCall)} to win the ${props.fmt(before)} that was there. With nothing, it profits if folds come more than ${pc(1 - f.mdf)} of the time, so ${pc(f.mdf)} has to continue.` });
    asks.push("By the rule of thumb (minimum defence), how much of the range has to continue?");
  }
  const says = facingWords(f, { continues, river: v.board.length >= 5, callers: toAnswer, cost: props.fmt }).slice(1);
  if (called > 0) says.push(`Another player has called already, so the rule of thumb for the range does not apply to this decision: the bet has been answered once. This solve continues with ${pc(continues)} here.`);
  return { asks, told: `The pot is ${props.fmt(pot)} with ${called > 0 ? "the bet and the call" : "the bet"} in it, and it is ${props.fmt(toCall)} to call.`, parts, says };
}

/** Walks the solve from its start, by its own plays and random cards, to a decision of the chosen seat that can be asked about. */
async function find(): Promise<Question | null> {
  if (!props.engine.node) throw new Error("This result cannot be read for the drill.");
  let fallback: Question | null = null;
  for (let tries = 0; tries < 14; tries++) {
    const history: number[] = []; const said: string[] = []; let start = ""; let ownBet = false; let lastBet = "";
    for (let depth = 0; depth < 9; depth++) {
      const v = await props.engine.node(props.which, history);
      if (!start) start = `${STREET[Math.max(0, v.board.length - 3)][0].toUpperCase() + STREET[Math.max(0, v.board.length - 3)].slice(1)} ${showBoard(v.board).map(card).join(" ")}`;
      if (v.kind === "chance") { if (!v.cards.length) break; const c = v.cards[Math.floor(Math.random() * v.cards.length)]; history.push(c[1]); said.push(`${STREET[Math.min(2, v.board.length - 2)]} ${/^[2-9TJQKA][shdc]$/.test(c[0]) ? card(c[0]) : c[0]}`); ownBet = false; lastBet = ""; continue; }
      if (v.kind !== "player") break;
      if (v.player === props.hero && v.actions.length > 1) {
        const put = (v as Node & { invested?: number[] }).invested ?? v.bets ?? []; const owed = Math.max(0, Math.max(...put) - (put[v.player] ?? 0));
        const made: { kind?: Kind; bluff?: Bluff; price?: Price } = props.mode === "kind" ? { kind: makeKind(v) ?? undefined } : props.mode === "bluff" ? { bluff: makeBluff(v) ?? undefined } : { price: makePrice(v, owed, ownBet, asYou(lastBet ? lastBet[0].toUpperCase() + lastBet.slice(1) : "A bet is made")) ?? undefined };
        if (made.kind || made.bluff || made.price) {
          const cand: Question = { history: [...history], node: v, line: asYou(`${start}${said.length ? " · " + said.join(", ") : ""}`), toCall: owed, potNow: (v as Node & { invested?: number[] }).invested ? v.pot : v.pot + owed, ...made };
          fallback ??= cand;
          // later decisions are worth asking about too: stop here two times in three
          if (Math.random() < 0.67) return cand;
        }
      }
      // carry on down a line the solve really takes
      let r = Math.random(), i = 0; for (; i < v.actions.length - 1; i++) { r -= v.action_freqs[i]; if (r <= 0) break; }
      const w = v.actions[i]; said.push(`${props.names[v.player]} ${/^Check/.test(w) ? "checks" : /^Call/.test(w) ? "calls" : /^Fold/.test(w) ? "folds" : /^All-in/.test(w) ? "goes all-in" : /^Raise/.test(w) ? `raises to ${props.fmt(v.action_amounts[i])}` : `bets ${props.fmt(v.action_amounts[i])}`}`);
      if (/^(Bet|Raise|All-in)/.test(w)) { lastBet = said[said.length - 1]; if (v.player === props.hero) ownBet = true; }
      history.push(i);
    }
    if (fallback && tries >= 5) return fallback;
  }
  return fallback;
}
let run = 0;
async function next() {
  const mine = ++run; q.value = null; error.value = ""; answered.value = false; picked.value = ""; ticked.value = new Set(); score.value = 0; stage.value = 0; partDone.value = false; pickedN.value = -1;
  try {
    const found = await find(); if (mine !== run) return;
    if (!found) error.value = props.mode === "price" ? `No decision was found in this solve where ${props.names[props.hero]} faces a bet. Try the other seat under “Play as”.` : props.mode === "bluff" ? `No decision was found in this solve where ${props.names[props.hero]} bets some weak hands and checks others. Try the other seat under “Play as”, or another result.` : `No decision was found in this solve for ${props.names[props.hero]} with enough kinds of hand to ask about. Try the other seat under “Play as”.`;
    else { q.value = found; qid.value += 1; }
  } catch (e) { if (mine === run) error.value = String((e as Error).message ?? e).replace(/^Error: /, ""); }
}
function done(ok: boolean) { answered.value = true; right.value = ok; count(ok); logDecision({ street: STREET[Math.max(0, (q.value?.node.board.length ?? 3) - 3)], grade: ok ? "best" : "mistake", bb: 0, kind: props.mode }); }
function answerPrice(n: number) {
  const p = q.value?.price; if (!p || partDone.value) return;
  const part = p.parts[stage.value]; pickedN.value = n; partDone.value = true; const ok = n === part.answer;
  if (stage.value >= p.parts.length - 1) done(ok); else { right.value = ok; count(ok); logDecision({ street: STREET[Math.max(0, q.value!.node.board.length - 3)], grade: ok ? "best" : "mistake", bb: 0, kind: "price" }); }
}
function nextPart() { if (!partDone.value || answered.value) return; stage.value += 1; partDone.value = false; pickedN.value = -1; }
function answerKind(id: string) { if (answered.value || !q.value?.kind) return; picked.value = id; done(id === q.value.kind.answer); }
function tick(hand: string) { if (answered.value) return; const s = new Set(ticked.value); if (s.has(hand)) s.delete(hand); else s.add(hand); ticked.value = s; }
function answerBluff() { const b = q.value?.bluff; if (answered.value || !b) return; score.value = b.hands.filter((h) => ticked.value.has(h.hand) === h.bets).length; done(score.value === b.hands.length); }

function onKey(ev: KeyboardEvent) {
  if (props.active === false || !q.value || (ev.target as HTMLElement | null)?.closest?.("input, select, textarea")) return;
  if (ev.key === "Enter") { ev.preventDefault(); if (answered.value) void next(); else if (props.mode === "bluff") answerBluff(); else if (props.mode === "price" && partDone.value) nextPart(); return; }
  const n = Number(ev.key); if (!(n >= 1 && n <= 9) || answered.value) return;
  if (props.mode === "kind" && q.value.kind?.options[n - 1]) answerKind(q.value.kind.options[n - 1].id);
  else if (props.mode === "bluff" && q.value.bluff?.hands[n - 1]) tick(q.value.bluff.hands[n - 1].hand);
  else if (props.mode === "price" && q.value.price) { const o = q.value.price.parts[stage.value]?.options[n - 1]; if (o !== undefined) answerPrice(o); }
}
const onSize = () => { roomy.value = window.innerWidth >= 1360; tall.value = window.innerHeight >= 860; };
onMounted(() => { window.addEventListener("keydown", onKey); window.addEventListener("resize", onSize); void next(); });
onBeforeUnmount(() => { window.removeEventListener("keydown", onKey); window.removeEventListener("resize", onSize); });
watch(() => [props.mode, props.hero, props.which], () => { asked.value = 0; got.value = 0; recent.value = []; streak.value = 0; bestRun.value = 0; byStreet.value = {}; void next(); });
</script>

<style scoped>
.rd-opt { @apply flex items-center gap-2 border-2 border-rule bg-surface px-4 py-2 text-base hover:border-accent disabled:cursor-default; }
.rd-hand { @apply flex flex-col items-center border-2 border-rule bg-surface px-2.5 py-2 hover:border-accent disabled:cursor-default; }
.rd-ticked { @apply border-accent; background: rgb(var(--accent) / 0.12); }
.rd-right { border-color: rgb(var(--g-best)); background: rgb(var(--g-best) / 0.18); }
.rd-wrong { border-color: rgb(var(--g-mistake)); background: rgb(var(--g-mistake) / 0.16); }
.key { @apply inline-flex items-center justify-center min-w-[1.25rem] h-5 px-1 border border-rule text-[11px] font-bold text-muted; }
.p-go { @apply inline-flex items-center gap-2 px-4 py-1.5 bg-felt text-onfelt text-sm font-bold; }
.badge { @apply inline-block px-2 py-0.5 text-xs font-bold; }
/* the stage: the question on the left and the range chart on the right, both in the middle of the height they have */
.rd-stage { @apply flex-1 min-h-0 flex flex-col gap-4; }
/* auto margins, not centring: when the content is taller than the room, its top stays reachable */
.rd-wide { @apply flex-row items-start gap-8; }
.rd-ask { @apply min-w-0 flex-1 my-auto; }
.rd-wide .rd-chart { @apply my-auto; }
.rd-wide .rd-chart { flex: none; width: min(40%, 34rem, calc(100vh - 17rem)); }
.rd-chart { @apply w-full max-w-md; }
.rd-tile { @apply border border-rule px-1 py-2 flex flex-col; }
.rd-tile b { @apply font-display text-xl leading-tight; }
.rd-tile span { @apply text-[11px] text-muted; }
.rd-tile-hot { border-color: rgb(var(--gold)); }
.rd-tile-hot b { color: rgb(var(--gold)); }
.rd-dot { @apply inline-block w-3 h-3 border border-rule; }
.rd-dot-right { background: rgb(var(--g-best)); border-color: rgb(var(--g-best)); }
.rd-dot-wrong { background: rgb(var(--g-mistake)); border-color: rgb(var(--g-mistake)); }
/* motion: short, and only where something arrives or is answered. Cards are dealt, the rest settles in after them. */
@keyframes rd-rise { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
@keyframes rd-deal { from { opacity: 0; transform: translateY(-14px) rotate(-4deg); } to { opacity: 1; transform: none; } }
@keyframes rd-stamp { 0% { transform: scale(1); } 40% { transform: scale(1.06); } 100% { transform: scale(1); } }
@keyframes rd-shake { 0%, 100% { transform: none; } 25% { transform: translateX(-4px); } 60% { transform: translateX(3px); } 85% { transform: translateX(-1px); } }
@keyframes rd-grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
@keyframes rd-resolve { 0% { opacity: 0.15; filter: blur(3px) saturate(0); } 100% { opacity: 1; filter: none; } }
@keyframes rd-pop { 0% { transform: scale(0.4); opacity: 0; } 70% { transform: scale(1.15); opacity: 1; } 100% { transform: scale(1); } }
.rd-in > * { animation: rd-rise 0.26s ease-out both; }
.rd-in > *:nth-child(2) { animation-delay: 40ms; } .rd-in > *:nth-child(3) { animation-delay: 150ms; } .rd-in > *:nth-child(4) { animation-delay: 190ms; } .rd-in > *:nth-child(n + 5) { animation-delay: 230ms; }
.rd-deal > * { animation: rd-deal 0.24s cubic-bezier(0.2, 0.8, 0.3, 1) both; }
.rd-deal > *:nth-child(2) { animation-delay: 55ms; } .rd-deal > *:nth-child(3) { animation-delay: 110ms; } .rd-deal > *:nth-child(4) { animation-delay: 165ms; } .rd-deal > *:nth-child(5) { animation-delay: 220ms; }
.rd-rise { animation: rd-rise 0.24s ease-out both; }
.rd-stamp { animation: rd-stamp 0.28s ease-out both; }
.rd-shake { animation: rd-shake 0.3s ease-out both; }
.rd-grow { transform-origin: left; animation: rd-grow 0.45s cubic-bezier(0.2, 0.8, 0.3, 1) both; }
.rd-resolve { animation: rd-resolve 0.5s ease-out both; }
.rd-pop { display: inline-block; animation: rd-pop 0.28s ease-out both; }
@media (prefers-reduced-motion: reduce) { .rd-in > *, .rd-deal > *, .rd-rise, .rd-stamp, .rd-shake, .rd-grow, .rd-resolve, .rd-pop { animation: none; } }
.badge-lg { @apply text-sm; }
.b-best { background: rgb(var(--g-best)); color: rgb(var(--g-ink)); }
.b-mistake { background: rgb(var(--g-mistake)); color: rgb(var(--g-paper)); }
</style>
