<template>
  <!-- Writes a hand in the typed notation by choosing seats, actions and cards. What it writes is plain text the
       reader takes like any typed hand, so a hand can as well be typed straight into the box. -->
  <div class="rounded-md border border-rule p-3 text-sm" data-writer>
    <div class="flex flex-wrap items-end gap-x-3 gap-y-2">
      <label class="field"><span>Blinds</span><span class="flex items-center gap-1"><input v-model.number="d.sb" type="number" min="0" step="any" class="input !w-16" aria-label="Small blind" />/<input v-model.number="d.bb" type="number" min="0" step="any" class="input !w-16" aria-label="Big blind" /></span></label>
      <label class="field"><span>Players</span><select v-model.number="d.size" class="input !w-auto" data-w-size><option v-for="n in [2, 3, 6, 8, 9]" :key="n" :value="n">{{ n }}</option></select></label>
      <label class="field"><span>Stacks (effective)</span><input v-model.number="d.stack" type="number" min="0" step="any" class="input !w-24" data-w-stack /></label>
      <label class="field"><span>Game</span><select v-model="game" class="input !w-auto"><option value="cash">cash</option><option value="tournament">tournament</option></select></label>
      <label class="field" title="Each player's ante, or one ante paid by the big blind for the table. Leave empty for none."><span>Ante</span><span class="flex items-center gap-1"><input v-model.number="anteAmt" type="number" min="0" step="any" class="input !w-20" placeholder="none" aria-label="Ante" data-w-ante /><select v-model="anteKind" class="input !w-auto" aria-label="Who pays the ante" data-w-antekind><option value="each">each player</option><option value="bb">big blind pays</option></select></span></label>
      <label v-if="d.size >= 3" class="field" title="A blind bet posted before the cards by a third player: usually the seat after the big blind, sometimes the button. Leave empty for none."><span>Straddle</span><span class="flex items-center gap-1"><input v-model.number="straddleAmt" type="number" min="0" step="any" class="input !w-20" placeholder="none" aria-label="Straddle" data-w-straddle /><select v-model="straddleSeat" class="input !w-auto" aria-label="Which seat straddles" data-w-straddleseat><option value="">the seat after the big blind</option><option value="BTN">the button</option></select></span></label>
      <label class="field"><span>Your seat</span><select v-model="d.hero" class="input !w-auto" data-w-hero><option v-for="s in order" :key="s" :value="s">{{ s }}</option></select></label>
      <label class="field"><span>Your cards</span><span class="flex items-center gap-1"><input v-model="d.heroCards" class="input !w-24 font-mono" placeholder="AhQh" data-w-cards @focus="picking = 'hero'" /><button class="w-pick" :class="picking === 'hero' ? 'w-pick-on' : ''" title="Pick the cards" @click="pick('hero')">pick</button></span></label>
    </div>
    <div v-for="st in STREETS" :key="st.key" v-show="shownStreet(st.key)" class="mt-3 border-t border-rule pt-2" :data-w-street="st.key">
      <div class="flex flex-wrap items-center gap-2">
        <b class="w-28 shrink-0">{{ st.name }}</b>
        <template v-if="st.cards">
          <input v-model="d[st.key as 'flop']" class="input !w-28 font-mono" :placeholder="st.cards === 3 ? 'Kh7h2c' : '4s'" :aria-label="`${st.name} cards`" :data-w-board="st.key" @focus="picking = st.key as 'flop'" />
          <button class="w-pick" :class="picking === st.key ? 'w-pick-on' : ''" title="Pick the cards" @click="pick(st.key as 'flop')">pick</button>
        </template>
        <span v-for="(a, i) in acts(st.key)" :key="i" class="w-act">{{ a.seat }} {{ a.what === "bet" ? a.amount : a.what === "allin" ? "all-in" : a.what }}<button class="ml-1 text-muted hover:text-danger" :aria-label="`Remove ${a.seat} ${a.what}`" @click="acts(st.key).splice(i, 1)">×</button></span>
      </div>
      <div class="mt-1.5 flex flex-wrap items-center gap-1.5 pl-[7.5rem]">
        <select v-model="next[st.key].seat" class="input !w-auto !py-1" :aria-label="`Seat acting, ${st.name}`" :data-w-seat="st.key"><option v-for="s in st.key === 'pre' ? order : after" :key="s" :value="s">{{ s }}</option></select>
        <button v-for="w in WHATS" :key="w.id" class="w-what" :data-w-do="`${st.key}-${w.id}`" @click="add(st.key, w.id)">{{ w.id === "bet" ? (st.key === "pre" || facing(st.key) ? "raise to" : "bet") : w.name }}</button>
        <input v-model.number="next[st.key].amount" type="number" min="0" step="any" class="input !w-28 !py-1" placeholder="amount" :aria-label="`Amount, ${st.name}`" :data-w-amount="st.key" @keydown.enter="add(st.key, 'bet')" />
      </div>
    </div>
    <div v-if="picking" class="mt-3 border-t border-rule pt-2" data-w-picker>
      <div class="flex items-center gap-2 text-xs text-muted"><span>Picking {{ picking === "hero" ? "your cards" : `the ${picking}` }}. Click {{ picking === "flop" ? "three cards" : picking === "hero" ? "two cards" : "a card" }}.</span><button class="underline" @click="picking = ''">done</button></div>
      <div v-for="s in 'shdc'" :key="s" class="mt-1 flex gap-0.5">
        <button v-for="r in 'AKQJT98765432'" :key="r" class="w-card" :class="[s === 'h' || s === 'd' ? 'text-danger' : '', taken(r + s) ? 'opacity-25' : '']" :disabled="taken(r + s)" :data-w-card="r + s" @click="take(r + s)">{{ r }}{{ SUIT_SYMBOL[s] }}</button>
      </div>
    </div>
    <div class="mt-3 border-t border-rule pt-2">
      <pre class="font-mono text-xs whitespace-pre-wrap" data-w-text>{{ text }}</pre>
      <p v-if="problem" class="mt-1 text-xs font-bold text-danger" role="alert" data-w-problem>{{ problem }}</p>
      <div class="mt-2 flex flex-wrap items-center gap-2">
        <button class="btn-quiet" :disabled="!!problem || !ready" data-w-add @click="emit('add', text); reset(true)">Add this hand to the box</button>
        <button class="text-xs underline text-muted" @click="reset(false)">Start over</button>
        <span class="hint">{{ ready ? "The hand is added as text. Write the next one, or load what is in the box." : "Choose your cards and add the action. Seats you leave out fold." }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref, watch } from "vue";
import { SUIT_SYMBOL } from "../../guided/data";
import { TYPED_SEATS, readTyped, writeTyped, type TypedAction, type TypedDraft } from "../../guided/handNotes";

const emit = defineEmits<{ add: [text: string] }>();
type StreetKey = "pre" | "flop" | "turn" | "river";
const STREETS: { key: StreetKey; name: string; cards: number }[] = [{ key: "pre", name: "Before the flop", cards: 0 }, { key: "flop", name: "Flop", cards: 3 }, { key: "turn", name: "Turn", cards: 1 }, { key: "river", name: "River", cards: 1 }];
const WHATS: { id: TypedAction["what"]; name: string }[] = [{ id: "fold", name: "fold" }, { id: "check", name: "check" }, { id: "call", name: "call" }, { id: "bet", name: "bet" }, { id: "allin", name: "all-in" }];
const fresh = (): TypedDraft => ({ sb: 1, bb: 2, size: 6, stack: 200, hero: "BTN", heroCards: "", pre: [], flop: "", flopActs: [], turn: "", turnActs: [], river: "", riverActs: [] });
const d = reactive<TypedDraft>(fresh());
const game = ref<"cash" | "tournament">("cash");
watch(game, (g) => (d.tourney = g === "tournament"));
// the ante and the straddle: empty boxes mean none
const anteAmt = ref<number | "">(""); const anteKind = ref<"each" | "bb">("each"); const straddleAmt = ref<number | "">(""); const straddleSeat = ref("");
watch([anteAmt, anteKind, straddleAmt, straddleSeat, () => d.size], () => {
  const a = Number(anteAmt.value) > 0 ? Number(anteAmt.value) : undefined; d.ante = anteKind.value === "each" ? a : undefined; d.bbAnte = anteKind.value === "bb" ? a : undefined;
  d.straddle = d.size >= 3 && Number(straddleAmt.value) > 0 ? Number(straddleAmt.value) : undefined; d.straddleSeat = d.straddle && straddleSeat.value ? straddleSeat.value : undefined;
}, { immediate: true });
const order = computed(() => TYPED_SEATS[d.size]);
/** who acts first after the flop: the blinds, then round to the button */
const after = computed(() => (d.size === 2 ? ["BB", "BTN"] : [...order.value.slice(-2), ...order.value.slice(0, -2)]));
watch(() => d.size, () => { if (!order.value.includes(d.hero)) d.hero = "BTN"; for (const k of ["pre", "flop", "turn", "river"] as StreetKey[]) { const a = acts(k); a.splice(0, a.length, ...a.filter((x) => order.value.includes(x.seat))); next[k].seat = (k === "pre" ? order.value : after.value)[0]; } });
const acts = (k: StreetKey): TypedAction[] => (k === "pre" ? d.pre : k === "flop" ? d.flopActs : k === "turn" ? d.turnActs : d.riverActs);
const next = reactive<Record<StreetKey, { seat: string; amount: number | null }>>({ pre: { seat: "UTG", amount: null }, flop: { seat: "SB", amount: null }, turn: { seat: "SB", amount: null }, river: { seat: "SB", amount: null } });
const cards = (t: string) => [...t.matchAll(/(10|[2-9TJQKA])\s?([shdc])/gi)].map((m) => (m[1] === "10" ? "T" : m[1].toUpperCase()) + m[2].toLowerCase());
const shownStreet = (k: StreetKey) => k === "pre" || k === "flop" || (k === "turn" && cards(d.flop).length === 3) || (k === "river" && cards(d.flop).length === 3 && cards(d.turn).length === 1);
const facing = (k: StreetKey) => acts(k).some((a) => a.what === "bet" || a.what === "allin");
/** everyone who has folded so far, to pass over them when choosing who is next */
const folded = computed(() => new Set([...d.pre, ...d.flopActs, ...d.turnActs, ...d.riverActs].filter((a) => a.what === "fold").map((a) => a.seat)));
function add(k: StreetKey, what: TypedAction["what"]) {
  const n = next[k];
  if (what === "bet" && !(Number(n.amount) > 0)) { (document.querySelector(`[data-w-amount="${k}"]`) as HTMLInputElement | null)?.focus(); return; }
  acts(k).push({ seat: n.seat, what, ...(what === "bet" ? { amount: Number(n.amount) } : {}) }); n.amount = null;
  // the seat after this one that is still in; after the flop, only seats that were written before the flop can be
  const ring = k === "pre" ? order.value : after.value; const inPot = k === "pre" ? null : new Set(d.pre.filter((a) => a.what !== "fold").map((a) => a.seat));
  for (let i = 1; i <= ring.length; i++) { const s = ring[(ring.indexOf(n.seat) + i) % ring.length]; if (!folded.value.has(s) && (!inPot || inPot.has(s))) { n.seat = s; break; } }
}
// each street starts with its first seat still in the pot
watch(() => [cards(d.flop).length, cards(d.turn).length, cards(d.river).length, d.pre.length].join(), () => {
  const inPot = new Set(d.pre.filter((a) => a.what !== "fold").map((a) => a.seat));
  for (const k of ["flop", "turn", "river"] as const) if (!acts(k).length) next[k].seat = after.value.find((s) => inPot.has(s) && !folded.value.has(s)) ?? after.value[0];
});

// the card picker fills the field it was opened for
const picking = ref<"" | "hero" | "flop" | "turn" | "river">("");
const fieldOf = (k: "hero" | "flop" | "turn" | "river") => (k === "hero" ? d.heroCards : d[k]);
const setField = (k: "hero" | "flop" | "turn" | "river", v: string) => { if (k === "hero") d.heroCards = v; else d[k] = v; };
const roomIn = (k: "hero" | "flop" | "turn" | "river") => (k === "hero" ? 2 : k === "flop" ? 3 : 1);
const allCards = computed(() => [...cards(d.heroCards), ...cards(d.flop), ...cards(d.turn), ...cards(d.river)]);
const taken = (c: string) => allCards.value.includes(c);
function pick(k: "hero" | "flop" | "turn" | "river") { picking.value = picking.value === k ? "" : k; }
function take(c: string) {
  const k = picking.value; if (!k) return;
  const have = cards(fieldOf(k)); const now = have.length >= roomIn(k) ? [c] : [...have, c];
  setField(k, now.join(""));
  if (now.length >= roomIn(k)) picking.value = "";
}

const text = computed(() => writeTyped(d));
const ready = computed(() => cards(d.heroCards).length === 2 && d.pre.length > 0);
const problem = computed(() => { if (!ready.value) return ""; try { readTyped(text.value); return ""; } catch (e) { return String((e as Error).message ?? e).replace(/^Line (\d+) \("[^"]*"\)/, (_m, n) => ["", "The first line", "Before the flop", "The flop", "The turn", "The river"][Number(n)] ?? `Line ${n}`); } });
/** `keep`: the game stays as it is (the next hand of the same session), only the hand is cleared */
function reset(keep: boolean) {
  const f = fresh(); const game0 = { sb: d.sb, bb: d.bb, size: d.size, stack: d.stack, tourney: d.tourney };
  Object.assign(d, f, keep ? game0 : {}); if (!keep) game.value = "cash"; picking.value = "";
  for (const k of ["pre", "flop", "turn", "river"] as StreetKey[]) next[k] = { seat: (k === "pre" ? order.value : after.value)[0], amount: null };
}
</script>

<style scoped>
.w-pick { @apply text-xs underline text-muted; }
.w-pick-on { @apply text-accent font-bold; }
.w-act { @apply inline-flex items-center border border-rule px-1.5 py-0.5 font-mono text-xs; }
.w-what { @apply border border-rule px-2 py-0.5 text-xs hover:border-accent hover:text-accent; }
.w-card { @apply w-8 border border-rule py-0.5 text-center font-mono text-xs hover:border-accent disabled:cursor-not-allowed; }
</style>
