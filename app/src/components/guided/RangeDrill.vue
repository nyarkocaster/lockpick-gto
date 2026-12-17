<template>
  <!-- Two drills on a whole range, asked at decisions found by walking the solve:
       "kind": what does this kind of hand mostly do here; "bluff": which of these weak hands does the solve bet. -->
  <div class="flex-1 min-h-0 grid gap-2" :class="narrow ? 'grid-cols-1 overflow-y-auto content-start' : 'grid-cols-[minmax(0,1fr)_21rem]'" data-rangedrill>
    <section class="min-h-0 min-w-0 border border-rule bg-surface p-4 overflow-y-auto">
      <div v-if="error" class="text-sm" role="alert"><b class="text-danger">{{ error }}</b> <button class="underline font-bold ml-2" @click="next">Try another decision</button></div>
      <div v-else-if="!q" class="h-full flex items-center justify-center text-sm text-muted" role="status">Finding a decision…</div>
      <template v-else>
        <p class="text-xs text-muted" data-rd-line>{{ q.line }}</p>
        <div class="mt-2 flex items-center gap-4 flex-wrap">
          <div class="flex gap-1.5"><PlayingCard v-for="i in 5" :key="i" look="table" size="lg" :card="showBoard(q.node.board)[i - 1] ?? ''" /></div>
          <div class="text-sm"><div><b>{{ names[q.node.player] }}</b> to act</div><div class="tabular-nums text-muted">Pot {{ fmt(q.node.pot) }}{{ q.toCall > 0 ? ` · ${fmt(q.toCall)} to call` : "" }}</div></div>
        </div>

        <!-- what does this kind of hand do -->
        <template v-if="mode === 'kind' && q.kind">
          <h2 class="mt-4 font-display font-extrabold text-xl leading-snug" data-rd-question>{{ q.kind.name }} here ({{ pc(q.kind.share) }} of the range): what does the solve mostly do with it?</h2>
          <p class="text-xs text-muted">“Mostly” is more than 60% of the time. If no play reaches that, the answer is “Mixed”.</p>
          <div class="mt-3 flex flex-wrap gap-2.5">
            <button v-for="(o, i) in q.kind.options" :key="o.id" class="rd-opt" :class="answered ? (o.id === q.kind.answer ? 'rd-right' : picked === o.id ? 'rd-wrong' : 'opacity-60') : ''" :disabled="answered" :data-rd-opt="o.id" @click="answerKind(o.id)">
              <span class="key">{{ i + 1 }}</span><span class="font-bold">{{ o.name }}</span>
            </button>
          </div>
          <div v-if="answered" class="mt-4 border-t border-rule pt-3" data-rd-answer>
            <p class="text-base font-bold"><span class="badge badge-lg" :class="right ? 'b-best' : 'b-mistake'">{{ right ? "Right" : "Not this time" }}</span> <span class="ml-2">{{ q.kind.says }}</span></p>
            <div class="mt-2 max-w-xl">
              <div v-for="(a, i) in q.node.actions" :key="i" class="flex items-center gap-2 text-sm py-0.5"><span class="w-32 shrink-0 truncate">{{ actName(i) }}</span><div class="flex-1 h-2.5 bg-rule overflow-hidden"><div class="h-full" :style="{ width: `${q.kind.mix[i] * 100}%`, background: colors[i] }"></div></div><span class="w-10 text-right tabular-nums">{{ pc(q.kind.mix[i]) }}</span></div>
            </div>
            <p class="mt-2 text-sm">For example: <span v-for="(h, i) in q.kind.examples" :key="h.hand"><b class="font-mono">{{ h.hand }}</b> {{ h.does }}{{ i < q.kind.examples.length - 1 ? "; " : "." }}</span></p>
            <p v-if="q.kind.whole" class="mt-1 text-sm text-muted">{{ q.kind.whole }}</p>
          </div>
        </template>

        <!-- pick the bluffs -->
        <template v-if="mode === 'bluff' && q.bluff">
          <h2 class="mt-4 font-display font-extrabold text-xl leading-snug" data-rd-question>None of these hands has a pair. Which does the solve {{ q.bluff.verb }} here as a bluff, more often than not?</h2>
          <p class="text-xs text-muted">Tick every hand you think it {{ q.bluff.verb }}s at least half the time, then check. The whole range {{ q.bluff.verb }}s {{ pc(q.bluff.rangeAgg) }} of the time here.</p>
          <div class="mt-3 flex flex-wrap gap-3">
            <button v-for="(h, i) in q.bluff.hands" :key="h.hand" class="rd-hand" :class="[ticked.has(h.hand) ? 'rd-ticked' : '', answered ? (ticked.has(h.hand) === h.bets ? 'rd-right' : 'rd-wrong') : '']" :disabled="answered" :aria-pressed="ticked.has(h.hand)" :data-rd-hand="h.hand" @click="tick(h.hand)">
              <span class="flex gap-1"><PlayingCard look="table" size="lg" :card="h.hand.slice(0, 2)" /><PlayingCard look="table" size="lg" :card="h.hand.slice(2)" /></span>
              <span class="mt-1 text-xs"><span class="key">{{ i + 1 }}</span> {{ ticked.has(h.hand) ? (q.bluff.verb === "bet" ? "Bets" : "Raises") : "Does not" }}</span>
              <span v-if="answered" class="mt-0.5 text-xs tabular-nums" :data-rd-freq="h.hand"><b>{{ pc(h.agg) }}</b> · {{ h.what }}</span>
            </button>
          </div>
          <button v-if="!answered" class="p-go mt-3" data-rd-check @click="answerBluff">Check <span class="key">Enter</span></button>
          <div v-else class="mt-4 border-t border-rule pt-3" data-rd-answer>
            <p class="text-base font-bold"><span class="badge badge-lg" :class="right ? 'b-best' : 'b-mistake'">{{ score }} of {{ q.bluff.hands.length }} right</span> <span class="ml-2">The solve {{ q.bluff.verb }}s {{ q.bluff.hands.filter((h) => h.bets).map((h) => pretty(h.hand)).join(", ") || "none of these" }}.</span></p>
            <p class="mt-1 text-sm">{{ q.bluff.says }}</p>
          </div>
        </template>

        <div v-if="answered" class="mt-4 flex items-center gap-3">
          <button class="p-go" data-rd-next @click="next">Next question <span class="key">Enter</span></button>
          <button v-if="canShow" class="underline text-sm" @click="$emit('show', q.history)">Open this decision in the result</button>
        </div>
      </template>
    </section>
    <aside class="border border-rule bg-surface p-3 text-sm" data-rd-session>
      <b>This session</b>
      <div class="mt-1 tabular-nums">{{ asked }} question{{ asked === 1 ? "" : "s" }}<template v-if="asked"> · <b>{{ Math.round((got / asked) * 100) }}% right</b></template></div>
      <p class="explain mt-3 text-xs text-muted">{{ mode === "kind"
        ? "Each question is a decision from this solve, reached by playing the solve's own lines, and one kind of hand from the range there. The aim is rules you can carry to the table: what top pair does here, what a draw does."
        : "Each question is a decision where the solve bets or raises with part of its range, and five hands with no pair. A solve picks its bluffs by what the hand can become and what it blocks, so look for draws and for cards that take away the other player's strong hands." }}</p>
      <p class="mt-2 text-xs text-muted">Decisions are found for the seat chosen under “Play as”. Results count on the Progress page of Practice.</p>
    </aside>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import PlayingCard from "./PlayingCard.vue";
import type * as Api from "../../guided/api";
import type { PEngine } from "../../guided/practice";
import { classify, MADE } from "../../guided/handClass";
import { actionColors } from "../../guided/coach";
import { asYou, showBoard, SUIT_SYMBOL } from "../../guided/data";
import { logDecision } from "../../guided/progress";

const props = defineProps<{
  mode: "kind" | "bluff"; engine: PEngine; which: "base" | "locked"; hero: number; names: string[];
  fmt: (chips: number) => string; narrow?: boolean; canShow?: boolean; active?: boolean;
}>();
defineEmits<{ (e: "show", history: number[]): void }>();

type Node = Api.NodeView;
interface Kind { name: string; share: number; mix: number[]; options: { id: string; name: string }[]; answer: string; says: string; examples: { hand: string; does: string }[]; whole: string }
interface Bluff { verb: "bet" | "raise"; rangeAgg: number; hands: { hand: string; agg: number; bets: boolean; what: string }[]; says: string }
interface Question { history: number[]; node: Node; line: string; toCall: number; kind?: Kind; bluff?: Bluff }

const q = ref<Question | null>(null); const error = ref("");
const answered = ref(false); const right = ref(false); const picked = ref(""); const ticked = ref(new Set<string>()); const score = ref(0);
const asked = ref(0); const got = ref(0);
const pc = (x: number) => `${Math.round(x * 100)}%`;
const card = (c: string) => (c[0] === "T" ? "10" : c[0]) + (SUIT_SYMBOL[c[1]] ?? c[1]);
const groupOf = (a: string) => (/^Fold/.test(a) ? "fold" : /^(Check|Call)/.test(a) ? "passive" : "aggressive");
const colors = computed(() => actionColors(q.value?.node.actions ?? []));
const actName = (i: number) => { const v = q.value!.node; const w = v.actions[i].replace(/\s*-?\d+(\.\d+)?$/, ""); return v.action_amounts[i] > 0 && !/^(Call|Check|Fold)/.test(w) ? `${w} ${props.fmt(v.action_amounts[i])}` : w; };
const STREET = ["flop", "turn", "river"];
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
  return v.combos.filter((c) => c.weight > 1e-6).map((c) => { const k = classify(c.hand, v.board); return { hand: c.hand, w: c.weight, freqs: c.freqs, made: k.made, draws: k.draws, name: MADE.indexOf(k.made) >= MADE.indexOf("Ace high") && k.draws.length ? k.draws[0] : k.made }; });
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
  return { name: k.name, share: k.share, mix, options, answer, says, examples, whole };
}
const actNameOf = (v: Node, i: number) => { const w = v.actions[i].replace(/\s*-?\d+(\.\d+)?$/, ""); return v.action_amounts[i] > 0 && !/^(Call|Check|Fold)/.test(w) ? `${w} ${props.fmt(v.action_amounts[i])}` : w; };

function makeBluff(v: Node): Bluff | null {
  const rangeAgg = aggOf(v, v.action_freqs); if (rangeAgg < 0.1) return null;
  const weak = handsOf(v).filter((h) => MADE.indexOf(h.made) >= MADE.indexOf("Ace high")).map((h) => ({ ...h, agg: aggOf(v, h.freqs) }));
  const yes = weak.filter((h) => h.agg >= 0.6), no = weak.filter((h) => h.agg <= 0.2);
  if (!yes.length || !no.length || yes.length + no.length < 5) return null;
  const shuffle = <T,>(a: T[]) => a.map((x) => [Math.random(), x] as const).sort((x, y) => x[0] - y[0]).map((x) => x[1]);
  const nYes = Math.max(1, Math.min(yes.length, 4, 5 - Math.min(no.length, 4), 1 + Math.floor(Math.random() * 4))); const nNo = Math.min(no.length, 5 - nYes);
  const pickY = shuffle(yes).slice(0, Math.max(nYes, 5 - nNo)).slice(0, 5 - nNo), pickN = shuffle(no).slice(0, 5 - pickY.length);
  const hands = shuffle([...pickY, ...pickN]).map((h) => ({ hand: h.hand, agg: h.agg, bets: h.agg >= 0.5, what: [h.made === "Ace high" ? "ace high" : "no pair", ...h.draws.map((d) => d.toLowerCase())].join(", ") }));
  if (hands.length < 4) return null;
  const draws = (hs: typeof pickY) => hs.filter((h) => h.draws.length).length;
  const verb = v.actions.some((a) => /^Fold/.test(a)) ? "raise" : "bet";
  const dy = draws(pickY), dn = draws(pickN);
  const ace = (hs: typeof pickY) => hs.filter((h) => h.made === "Ace high").length;
  const says = pickN.length && ace(pickN) / pickN.length >= 0.75 && ace(pickY) / pickY.length <= 0.34 ? `The ones it does not ${verb} are mostly ace high. An ace can still win at showdown when the hand is checked down, so it has less to gain from a bluff. The hands with nothing at all gain the most from making the other player fold.`
    : dy / pickY.length - dn / Math.max(1, pickN.length) >= 0.34 ? `${dy} of the ${pickY.length} it ${verb}s ${dy === 1 ? "has" : "have"} a draw, against ${dn} of the ${pickN.length} it does not: here the bluffs are mostly the hands that can still become something.`
    : dy === 0 && dn === 0 ? "None of these has a draw, so the choice is in the cards themselves: a bluff that holds cards the other player's strong hands need works more often, and one that holds cards from the hands that would fold works less."
    : `Draws do not sort these (${dy} of ${pickY.length} against ${dn} of ${pickN.length}), so look at the cards themselves: which hands hold cards the other player's strong hands need, and which hold cards from the hands that would fold.`;
  return { verb, rangeAgg, hands, says };
}

/** Walks the solve from its start, by its own plays and random cards, to a decision of the chosen seat that can be asked about. */
async function find(): Promise<Question | null> {
  if (!props.engine.node) throw new Error("This result cannot be read for the drill.");
  let fallback: Question | null = null;
  for (let tries = 0; tries < 14; tries++) {
    const history: number[] = []; const said: string[] = []; let start = "";
    for (let depth = 0; depth < 9; depth++) {
      const v = await props.engine.node(props.which, history);
      if (!start) start = `${STREET[Math.max(0, v.board.length - 3)][0].toUpperCase() + STREET[Math.max(0, v.board.length - 3)].slice(1)} ${showBoard(v.board).map(card).join(" ")}`;
      if (v.kind === "chance") { if (!v.cards.length) break; const c = v.cards[Math.floor(Math.random() * v.cards.length)]; history.push(c[1]); said.push(`${STREET[Math.min(2, v.board.length - 2)]} ${/^[2-9TJQKA][shdc]$/.test(c[0]) ? card(c[0]) : c[0]}`); continue; }
      if (v.kind !== "player") break;
      if (v.player === props.hero && v.actions.length > 1) {
        const made = props.mode === "kind" ? { kind: makeKind(v) ?? undefined } : { bluff: makeBluff(v) ?? undefined };
        if (made.kind || made.bluff) {
          const put = (v as Node & { invested?: number[] }).invested ?? v.bets ?? []; const cand: Question = { history: [...history], node: v, line: asYou(`${start}${said.length ? " · " + said.join(", ") : ""}`), toCall: Math.max(0, Math.max(...put) - (put[v.player] ?? 0)), ...made };
          fallback ??= cand;
          // later decisions are worth asking about too: stop here two times in three
          if (Math.random() < 0.67) return cand;
        }
      }
      // carry on down a line the solve really takes
      let r = Math.random(), i = 0; for (; i < v.actions.length - 1; i++) { r -= v.action_freqs[i]; if (r <= 0) break; }
      const w = v.actions[i]; said.push(`${props.names[v.player]} ${/^Check/.test(w) ? "checks" : /^Call/.test(w) ? "calls" : /^Fold/.test(w) ? "folds" : /^All-in/.test(w) ? "goes all-in" : /^Raise/.test(w) ? `raises to ${props.fmt(v.action_amounts[i])}` : `bets ${props.fmt(v.action_amounts[i])}`}`);
      history.push(i);
    }
    if (fallback && tries >= 5) return fallback;
  }
  return fallback;
}
let run = 0;
async function next() {
  const mine = ++run; q.value = null; error.value = ""; answered.value = false; picked.value = ""; ticked.value = new Set(); score.value = 0;
  try {
    const found = await find(); if (mine !== run) return;
    if (!found) error.value = props.mode === "bluff" ? `No decision was found in this solve where ${props.names[props.hero]} bets some weak hands and checks others. Try the other seat under “Play as”, or another result.` : `No decision was found in this solve for ${props.names[props.hero]} with enough kinds of hand to ask about. Try the other seat under “Play as”.`;
    else q.value = found;
  } catch (e) { if (mine === run) error.value = String((e as Error).message ?? e).replace(/^Error: /, ""); }
}
function done(ok: boolean) { answered.value = true; right.value = ok; asked.value += 1; if (ok) got.value += 1; logDecision({ street: STREET[Math.max(0, (q.value?.node.board.length ?? 3) - 3)], grade: ok ? "best" : "mistake", bb: 0, kind: props.mode }); }
function answerKind(id: string) { if (answered.value || !q.value?.kind) return; picked.value = id; done(id === q.value.kind.answer); }
function tick(hand: string) { if (answered.value) return; const s = new Set(ticked.value); if (s.has(hand)) s.delete(hand); else s.add(hand); ticked.value = s; }
function answerBluff() { const b = q.value?.bluff; if (answered.value || !b) return; score.value = b.hands.filter((h) => ticked.value.has(h.hand) === h.bets).length; done(score.value === b.hands.length); }

function onKey(ev: KeyboardEvent) {
  if (props.active === false || !q.value || (ev.target as HTMLElement | null)?.closest?.("input, select, textarea")) return;
  if (ev.key === "Enter") { ev.preventDefault(); if (answered.value) void next(); else if (props.mode === "bluff") answerBluff(); return; }
  const n = Number(ev.key); if (!(n >= 1 && n <= 9) || answered.value) return;
  if (props.mode === "kind" && q.value.kind?.options[n - 1]) answerKind(q.value.kind.options[n - 1].id);
  else if (props.mode === "bluff" && q.value.bluff?.hands[n - 1]) tick(q.value.bluff.hands[n - 1].hand);
}
onMounted(() => { window.addEventListener("keydown", onKey); void next(); });
onBeforeUnmount(() => window.removeEventListener("keydown", onKey));
watch(() => [props.mode, props.hero, props.which], () => { asked.value = 0; got.value = 0; void next(); });
</script>

<style scoped>
.rd-opt { @apply flex items-center gap-2 border-2 border-rule bg-surface px-4 py-2 text-base hover:border-accent disabled:cursor-default; }
.rd-hand { @apply flex flex-col items-center border-2 border-rule bg-surface px-2.5 py-2 hover:border-accent disabled:cursor-default; }
.rd-ticked { @apply border-accent; background: rgb(var(--accent) / 0.12); }
.rd-right { border-color: rgb(147 166 127); background: rgb(147 166 127 / 0.18); }
.rd-wrong { border-color: rgb(176 74 50); background: rgb(176 74 50 / 0.16); }
.key { @apply inline-flex items-center justify-center min-w-[1.25rem] h-5 px-1 border border-rule text-[11px] font-bold text-muted; }
.p-go { @apply inline-flex items-center gap-2 px-4 py-1.5 bg-felt text-onfelt text-sm font-bold; }
.badge { @apply inline-block px-2 py-0.5 text-xs font-bold; }
.badge-lg { @apply text-sm; }
.b-best { background: rgb(147 166 127); color: #1e1d1b; }
.b-mistake { background: rgb(176 74 50); color: #f0eee6; }
</style>
