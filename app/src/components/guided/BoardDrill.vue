<template>
  <!-- Read the board: questions on the flops of the library packs. How often the flop is bet, with which size, and
       whose range it favours. Nothing is solved here: the answers are the numbers each pack already holds. -->
  <div class="h-full flex flex-col" data-boarddrill>
    <p v-if="loaded && !usable.length" class="text-sm max-w-[80ch]" data-bd-none>This drill asks about the flops of the library packs, and no pack is on this computer yet. <button class="underline font-bold" @click="store.navView = 'library'">Open the library</button>, choose Packs, and download one: it takes a few seconds.</p>
    <template v-else-if="loaded">
      <div class="shrink-0 flex items-center gap-3 flex-wrap text-sm">
        <label class="flex items-center gap-1.5">Spot
          <select v-model="packId" class="border border-rule bg-surface px-2 py-1 font-bold max-w-[34rem]" aria-label="Which pack's flops to ask about" data-bd-pack>
            <option value="">all {{ usable.length }} spots, mixed</option>
            <option v-for="p in usable" :key="p.id" :value="p.id">{{ p.title }}</option>
          </select>
        </label>
        <span class="text-muted">{{ pool.length }} flops</span>
      </div>
      <div class="mt-2 flex-1 min-h-0 grid gap-2" :class="roomy ? 'grid-cols-[minmax(0,1fr)_21rem]' : 'grid-cols-[minmax(0,1fr)_15rem]'">
        <section class="min-h-0 min-w-0 border border-rule bg-surface p-4 overflow-y-auto flex flex-col">
          <div v-if="q" :key="`q${qid}`" class="bd-stage">
            <div class="bd-ask bd-in">
              <p class="text-sm text-muted" data-bd-spot>{{ q.pack.title }}</p>
              <div class="mt-2 flex items-center gap-4 flex-wrap">
                <div class="flex gap-1.5 bd-deal"><PlayingCard v-for="c in q.cards" :key="c" look="table" :size="roomy ? 'xl' : 'lg'" :card="c" /></div>
                <div v-if="answered" class="text-sm text-muted bd-rise" data-bd-kind>{{ q.texture }}</div>
              </div>
              <h2 class="mt-5 font-display font-extrabold text-2xl leading-snug" data-bd-question>{{ q.asks }}</h2>
              <p v-if="q.note" class="text-sm text-muted">{{ q.note }}</p>
              <div class="mt-3 flex flex-wrap gap-2.5">
                <button v-for="(o, i) in q.options" :key="o.id" class="bd-opt" :class="answered ? (o.id === q.answer ? 'bd-right bd-stamp' : picked === o.id ? 'bd-wrong bd-shake' : 'opacity-60') : ''" :disabled="answered" :data-bd-opt="o.id" @click="answer(o.id)">
                  <span class="key">{{ i + 1 }}</span><span class="font-bold">{{ o.name }}</span>
                </button>
              </div>
              <div v-if="answered" class="mt-4 border-t border-rule pt-3 bd-rise" data-bd-answer>
                <p class="text-base font-bold"><span class="badge" :class="right ? 'b-best' : 'b-mistake'">{{ right ? "Right" : "Not this time" }}</span> <span class="ml-2">{{ q.says }}</span></p>
                <div v-if="q.plays.length" class="mt-2 max-w-xl">
                  <div v-for="(p, i) in q.plays" :key="p[0]" class="flex items-center gap-2 text-sm py-0.5"><span class="w-36 shrink-0 truncate">{{ playName(p[0]) }}</span><div class="flex-1 h-2.5 bg-rule overflow-hidden"><div class="h-full bd-grow" :style="{ width: `${p[1] * 100}%`, background: /^check/.test(p[0]) ? 'rgb(147 166 127)' : i === q.plays.length - 1 ? 'rgb(176 74 50)' : 'rgb(214 150 110)', animationDelay: `${120 + i * 60}ms` }"></div></div><span class="w-10 text-right tabular-nums">{{ pc(p[1]) }}</span></div>
                </div>
                <p class="mt-2 text-sm" data-bd-compare>{{ q.compare }}</p>
                <div class="mt-3 flex items-center gap-3">
                  <button class="p-go" data-bd-next @click="next">Next flop <span class="key">Enter</span></button>
                  <button class="underline text-sm" data-bd-open @click="store.askOpenFlop = { pack: q.pack.id, file: q.flop.file }">Open this flop as a result</button>
                </div>
              </div>
            </div>
            <!-- every flop of the spot on the measure asked about, lowest to highest; the one on the table is marked with the answer -->
            <div class="bd-chart bd-in" data-bd-chart>
              <div class="flex items-baseline justify-between gap-2 text-sm"><b>{{ q.measure }}</b><span class="text-muted whitespace-nowrap">{{ q.spread.length }} flops of this spot</span></div>
              <div class="mt-2 flex items-end gap-px h-44" role="img" :aria-label="`${q.measure}, each flop of this spot, lowest to highest`">
                <div v-for="(s, i) in q.spread" :key="i" class="flex-1 min-w-0" :class="answered && s.me ? 'bd-me' : 'bd-bar'" :style="{ height: `${barH(s.v)}%` }" :title="answered ? `${s.flop}: ${pc(s.v)}` : ''"></div>
              </div>
              <div class="mt-1 flex justify-between text-xs text-muted tabular-nums"><span>{{ pc(q.spread[0]?.v ?? 0) }}</span><span>{{ answered ? `this flop: ${pc(q.value)} · the middle flop: ${pc(q.median)}` : "this flop is marked with the answer" }}</span><span>{{ pc(q.spread[q.spread.length - 1]?.v ?? 0) }}</span></div>
            </div>
          </div>
        </section>
        <aside class="border border-rule bg-surface p-3 text-sm" data-bd-session>
          <b class="font-display text-base">This session</b>
          <div class="mt-2 grid grid-cols-3 gap-1.5 text-center">
            <div class="bd-tile"><b class="tabular-nums" data-bd-asked>{{ asked }}</b><span>question{{ asked === 1 ? "" : "s" }}</span></div>
            <div class="bd-tile"><b class="tabular-nums">{{ asked ? Math.round((got / asked) * 100) + "%" : "–" }}</b><span>right</span></div>
            <div class="bd-tile" :class="streak >= 3 ? 'bd-tile-hot' : ''"><b :key="streak" class="tabular-nums bd-pop">{{ streak }}</b><span>in a row</span></div>
          </div>
          <div class="mt-2 flex items-center gap-1 min-h-[0.875rem]" aria-hidden="true"><i v-for="(r, i) in recent" :key="asked - recent.length + i" class="bd-dot bd-pop" :class="r ? 'bd-dot-right' : 'bd-dot-wrong'"></i><i v-for="i in Math.max(0, 14 - recent.length)" :key="`e${i}`" class="bd-dot"></i></div>
          <p class="explain mt-3 text-xs text-muted">Each question is one flop from a library pack: how often it is bet, with which size, or whose range it favours. The answer puts the flop among all the flops of its spot and among the flops like it, which is where the rule is: ace-high boards against low ones, paired against unpaired, two of a suit against three.</p>
          <p class="mt-2 text-xs text-muted">The numbers are the ones the pack was solved to. Results count on the Progress page.</p>
        </aside>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import PlayingCard from "./PlayingCard.vue";
import * as api from "../../guided/api";
import { logDecision } from "../../guided/progress";
import { useStore } from "../../store";

const props = defineProps<{ active?: boolean }>();
const store = useStore();
interface Option { id: string; name: string }
interface Question { pack: api.Pack; flop: api.PackFlop; cards: string[]; texture: string; asks: string; note: string; options: Option[]; answer: string; says: string; compare: string; plays: [string, number][]; measure: string; value: number; median: number; spread: { v: number; me: boolean; flop: string }[] }

const packs = ref<api.Pack[]>([]); const loaded = ref(false); const packId = ref("");
const hasPlays = (f: api.PackFlop) => (f.second_plays?.length ?? 0) > 1;
const usable = computed(() => packs.value.filter((p) => p.found && p.flops.filter(hasPlays).length >= 8));
const pool = computed(() => usable.value.filter((p) => !packId.value || p.id === packId.value).flatMap((p) => p.flops.filter(hasPlays).map((f) => ({ p, f }))));
const q = ref<Question | null>(null); const qid = ref(0);
const answered = ref(false); const right = ref(false); const picked = ref("");
const asked = ref(0); const got = ref(0); const recent = ref<boolean[]>([]); const streak = ref(0);
const roomy = ref(typeof window === "undefined" || window.innerWidth >= 1360);
const pc = (x: number) => `${Math.round(x * 100)}%`;
/** bars run from the lowest flop of the spot to the highest, so a narrow spread still shows its shape */
const barH = (v: number) => { const sp = q.value?.spread ?? []; const lo = sp[0]?.v ?? 0, hi = sp[sp.length - 1]?.v ?? 1; return hi - lo < 1e-6 ? 50 : 8 + 92 * ((v - lo) / (hi - lo)); };
const cardsOf = (flop: string) => flop.match(/.{2}/g) ?? [];
/** "bet0.33" as the sweep wrote it: a bet of a third of the pot */
const playName = (a: string) => { const m = /^bet([\d.]+)/.exec(a); return m ? `Bet ${Math.round(Number(m[1]) * 100)}% of the pot` : /^check/.test(a) ? "Check" : /^all/i.test(a) ? "All-in" : a; };
const BANDS: [string, string, number, number][] = [["b0", "Under 25%", 0, 0.25], ["b1", "25 to 50%", 0.25, 0.5], ["b2", "50 to 75%", 0.5, 0.75], ["b3", "Over 75%", 0.75, 1.01]];
/** a spot where the second size is a real choice: across its flops the less used size takes at least 15% of the bets */
const twoSizes = (flops: api.PackFlop[]) => { let small = 0, all = 0; for (const o of flops) { const b = (o.second_plays ?? []).filter((x) => /^bet|^all/i.test(x[0])).map((x) => x[1]).sort((x, y) => y - x); all += b.reduce((t, x) => t + x, 0); small += b.slice(1).reduce((t, x) => t + x, 0); } return all > 0 && small / all >= 0.15; };
const mean = (xs: number[]) => (xs.length ? xs.reduce((t, x) => t + x, 0) / xs.length : 0);
const last: string[] = [];

function make(p: api.Pack, f: api.PackFlop): Question {
  const flops = p.flops.filter(hasPlays); const first = f.first_player || "the first player", second = f.second_player || "the second player";
  const texture = [f.height, f.pairing, f.suits, f.connected].filter(Boolean).join(", ");
  const like = flops.filter((o) => o !== f && o.height === f.height); const likeWord = f.height ? `${f.height} flops` : "flops like it";
  const bets = (f.second_plays ?? []).filter((x) => /^bet|^all/i.test(x[0])).sort((x, y) => y[1] - x[1]);
  // which questions this flop can carry: the size only where there is a real choice of size, the first player's bet only where this spot has one
  const kinds = ["freq", "edge"]; if (f.second_bets >= 0.4 && bets.length >= 2 && twoSizes(flops)) kinds.push("size"); if (mean(flops.map((o) => o.first_bets)) >= 0.1) kinds.push("lead");
  const fresh = kinds.filter((k) => k !== last[last.length - 1]); const kind = fresh[Math.floor(Math.random() * fresh.length)]; last.push(kind); if (last.length > 2) last.shift();
  const spreadOf = (get: (o: api.PackFlop) => number) => flops.map((o) => ({ v: get(o), me: o === f, flop: o.flop })).sort((x, y) => x.v - y.v);
  const med = (s: { v: number }[]) => s[Math.floor(s.length / 2)]?.v ?? 0;
  if (kind === "freq" || kind === "lead") {
    const lead = kind === "lead"; const v = lead ? f.first_bets : f.second_bets; const get = (o: api.PackFlop) => (lead ? o.first_bets : o.second_bets);
    const spread = spreadOf(get); const band = BANDS.find((b) => v >= b[2] && v < b[3]) ?? BANDS[3];
    return { pack: p, flop: f, cards: cardsOf(f.flop), texture, asks: lead ? `How often does ${first} bet first on this flop?` : `${first} checks. How often does ${second} bet this flop?`, note: "", options: BANDS.map((b) => ({ id: b[0], name: b[1] })), answer: band[0],
      says: `${lead ? first : second} bets ${pc(v)} of the time here.`, plays: (lead ? f.first_plays : f.second_plays) ?? [], measure: lead ? `How often ${first} bets first` : `How often ${second} bets after a check`, value: v, median: med(spread), spread,
      compare: `Across this spot's ${flops.length} flops the average is ${pc(mean(flops.map(get)))}${like.length >= 3 ? `, and on its other ${likeWord} ${pc(mean(like.map(get)))}` : ""}.` };
  }
  if (kind === "size") {
    const total = bets.reduce((t, x) => t + x[1], 0); const top = bets[0]; const even = top[1] / total < 0.6;
    const opts = bets.map((x) => ({ id: x[0], name: playName(x[0]).replace(/^Bet /, "") })).sort((x, y) => x.id.localeCompare(y.id, undefined, { numeric: true })); opts.push({ id: "even", name: "No one size (none over 60% of the bets)" });
    const get = (o: api.PackFlop) => { const b = (o.second_plays ?? []).filter((x) => /^bet|^all/i.test(x[0])); const t = b.reduce((s, x) => s + x[1], 0); const big = [...b].sort((x, y) => y[0].localeCompare(x[0], undefined, { numeric: true }))[0]; return t > 0 && big ? big[1] / t : 0; };
    const spread = spreadOf(get);
    return { pack: p, flop: f, cards: cardsOf(f.flop), texture, asks: `${first} checks and ${second} bets ${pc(f.second_bets)} of the time. With which size, mostly?`, note: "“Mostly” is more than 60% of the bets.", options: opts, answer: even ? "even" : top[0],
      says: even ? `No one size: ${bets.map((x) => `${playName(x[0]).replace(/^Bet /, "")} for ${pc(x[1] / total)} of the bets`).join(", ")}.` : `${playName(top[0]).replace(/^Bet /, "")}, for ${pc(top[1] / total)} of the bets.`, plays: f.second_plays ?? [], measure: "Share of bets at the biggest size", value: get(f), median: med(spread), spread,
      compare: `Across this spot's ${flops.length} flops the biggest size takes ${pc(mean(flops.map(get)))} of the bets on average${like.length >= 3 ? `, and ${pc(mean(like.map(get)))} on its other ${likeWord}` : ""}.` };
  }
  const a = p.players[0] ?? first, b = p.players[1] ?? second; const ea = f.equity[0], eb = f.equity[1]; const close = Math.abs(ea - eb) <= 0.03;
  const get = (o: api.PackFlop) => o.equity[0]; const spread = spreadOf(get);
  return { pack: p, flop: f, cards: cardsOf(f.flop), texture, asks: "Whose range wins more often on this flop?", note: "“About even” is within 3 points of each other.", options: [{ id: "a", name: a }, { id: "b", name: b }, { id: "even", name: "About even" }], answer: close ? "even" : ea > eb ? "a" : "b",
    says: `${a} wins ${pc(ea)} of the time and ${b} ${pc(eb)}.`, plays: [], measure: `${a}'s chance to win`, value: ea, median: med(spread), spread,
    compare: `Across this spot's ${flops.length} flops ${a} wins ${pc(mean(flops.map(get)))} on average${like.length >= 3 ? `, and ${pc(mean(like.map(get)))} on its other ${likeWord}` : ""}.` };
}
let lastFlop = "";
function next() {
  const all = pool.value; if (!all.length) { q.value = null; return; }
  let pick = all[Math.floor(Math.random() * all.length)]; for (let k = 0; k < 5 && pick.f.flop === lastFlop; k++) pick = all[Math.floor(Math.random() * all.length)];
  lastFlop = pick.f.flop; answered.value = false; picked.value = ""; q.value = make(pick.p, pick.f); qid.value += 1;
}
function answer(id: string) {
  if (answered.value || !q.value) return;
  picked.value = id; answered.value = true; const ok = id === q.value.answer; right.value = ok;
  asked.value += 1; if (ok) got.value += 1; recent.value = [...recent.value, ok].slice(-14); streak.value = ok ? streak.value + 1 : 0;
  logDecision({ street: "flop", grade: ok ? "best" : "mistake", bb: 0, kind: "board" });
}
function onKey(ev: KeyboardEvent) {
  if (props.active === false || !q.value || (ev.target as HTMLElement | null)?.closest?.("input, select, textarea")) return;
  if (ev.key === "Enter" && answered.value) { ev.preventDefault(); next(); return; }
  const n = Number(ev.key); if (n >= 1 && n <= 9 && !answered.value && q.value.options[n - 1]) answer(q.value.options[n - 1].id);
}
const onSize = () => { roomy.value = window.innerWidth >= 1360; };
async function load() { try { packs.value = await api.libraryPacks(); } catch { packs.value = []; } loaded.value = true; if (!q.value) next(); }
onMounted(() => { window.addEventListener("keydown", onKey); window.addEventListener("resize", onSize); void load(); });
onBeforeUnmount(() => { window.removeEventListener("keydown", onKey); window.removeEventListener("resize", onSize); });
watch(packId, () => { asked.value = 0; got.value = 0; recent.value = []; streak.value = 0; next(); });
// a pack downloaded while this page was hidden shows when it is come back to
watch(() => props.active, (on) => { if (on) void load(); });
</script>

<style scoped>
.bd-stage { @apply flex-1 min-h-0 flex flex-row items-start gap-8; }
.bd-ask { @apply min-w-0 flex-1 my-auto; }
.bd-chart { @apply my-auto; flex: none; width: min(40%, 34rem); }
.bd-bar { background: rgb(128 124 114); }
.bd-me { background: rgb(var(--gold)); box-shadow: 0 0 0 2px rgb(var(--gold)); animation: bd-pop 0.3s ease-out both; }
.bd-opt { @apply flex items-center gap-2 border-2 border-rule bg-surface px-4 py-2 text-base hover:border-accent disabled:cursor-default; }
.bd-right { border-color: rgb(var(--g-best)); background: rgb(var(--g-best) / 0.18); }
.bd-wrong { border-color: rgb(var(--g-mistake)); background: rgb(var(--g-mistake) / 0.16); }
.key { @apply inline-flex items-center justify-center min-w-[1.25rem] h-5 px-1 border border-rule text-[11px] font-bold text-muted; }
.p-go { @apply inline-flex items-center gap-2 px-4 py-1.5 bg-felt text-onfelt text-sm font-bold; }
.badge { @apply inline-block px-2 py-0.5 text-sm font-bold; }
.b-best { background: rgb(var(--g-best)); color: rgb(var(--g-ink)); }
.b-mistake { background: rgb(var(--g-mistake)); color: rgb(var(--g-paper)); }
.bd-tile { @apply border border-rule px-1 py-2 flex flex-col; }
.bd-tile b { @apply font-display text-xl leading-tight; }
.bd-tile span { @apply text-[11px] text-muted; }
.bd-tile-hot { border-color: rgb(var(--gold)); }
.bd-tile-hot b { color: rgb(var(--gold)); }
.bd-dot { @apply inline-block w-3 h-3 border border-rule; }
.bd-dot-right { background: rgb(var(--g-best)); border-color: rgb(var(--g-best)); }
.bd-dot-wrong { background: rgb(var(--g-mistake)); border-color: rgb(var(--g-mistake)); }
@keyframes bd-rise { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
@keyframes bd-deal { from { opacity: 0; transform: translateY(-14px) rotate(-4deg); } to { opacity: 1; transform: none; } }
@keyframes bd-stamp { 0% { transform: scale(1); } 40% { transform: scale(1.06); } 100% { transform: scale(1); } }
@keyframes bd-shake { 0%, 100% { transform: none; } 25% { transform: translateX(-4px); } 60% { transform: translateX(3px); } 85% { transform: translateX(-1px); } }
@keyframes bd-grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
@keyframes bd-pop { 0% { transform: scale(0.4); opacity: 0; } 70% { transform: scale(1.15); opacity: 1; } 100% { transform: scale(1); } }
.bd-in > * { animation: bd-rise 0.26s ease-out both; }
.bd-in > *:nth-child(2) { animation-delay: 40ms; } .bd-in > *:nth-child(3) { animation-delay: 170ms; } .bd-in > *:nth-child(n + 4) { animation-delay: 210ms; }
.bd-deal > * { animation: bd-deal 0.24s cubic-bezier(0.2, 0.8, 0.3, 1) both; }
.bd-deal > *:nth-child(2) { animation-delay: 60ms; } .bd-deal > *:nth-child(3) { animation-delay: 120ms; }
.bd-rise { animation: bd-rise 0.24s ease-out both; }
.bd-stamp { animation: bd-stamp 0.28s ease-out both; }
.bd-shake { animation: bd-shake 0.3s ease-out both; }
.bd-grow { transform-origin: left; animation: bd-grow 0.45s cubic-bezier(0.2, 0.8, 0.3, 1) both; }
.bd-pop { display: inline-block; animation: bd-pop 0.28s ease-out both; }
@media (prefers-reduced-motion: reduce) { .bd-in > *, .bd-deal > *, .bd-rise, .bd-stamp, .bd-shake, .bd-grow, .bd-pop, .bd-me { animation: none; } }
</style>
