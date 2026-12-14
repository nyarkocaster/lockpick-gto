<template>
  <!-- Blockers with three players: which of the bettor's cards make the bet get through both other players -->
  <div data-blockers3>
    <div v-if="!bets.length" class="text-sm text-muted">No bet or raise to study here.</div>
    <template v-else>
      <div class="flex flex-wrap items-center gap-2 text-sm">
        <span>When {{ actor }} chooses</span>
        <select v-model.number="pick" class="border border-rule px-2 py-1 text-sm font-bold bg-surface">
          <option v-for="b in bets" :key="b.index" :value="b.index">{{ b.label }}</option>
        </select>
        <button class="btn-quiet" :disabled="busy" @click="run">{{ busy ? "Working…" : "Show blockers" }}</button>
      </div>
      <p v-if="error" class="mt-2 text-sm font-bold text-danger">{{ error }}</p>
      <template v-if="result">
        <p v-if="result.second" class="text-sm mt-3" data-b3-base>
          Everyone folds <b>{{ pc(result.base.all) }}</b> of the time: {{ result.first }} folds {{ pc(result.base.one) }}, and {{ result.second }} then folds {{ pc(result.base.thenTwo) }} of those times.
          Over all of {{ result.first }}'s answers, {{ result.second }} folds {{ pc(result.base.two) }}. Holding one of these cards changes that:
        </p>
        <p v-else class="text-sm mt-3" data-b3-base>{{ result.first }} folds <b>{{ pc(result.base.all) }}</b> of the time overall. Holding one of these cards changes that:</p>
        <div class="grid grid-cols-2 gap-x-6 mt-2 text-sm">
          <div v-for="side in [{ title: 'Good cards to bluff with (more folds)', rows: result.up }, { title: 'Bad cards to bluff with (fewer folds)', rows: result.down }]" :key="side.title">
            <div class="text-xs text-muted pb-1">{{ side.title }}</div>
            <div v-for="c in side.rows" :key="c.card" class="row" data-b3-card>
              <span class="font-bold" :class="SUIT_COLOR[c.card[1]]">{{ c.card[0] }}{{ SUIT_SYMBOL[c.card[1]] }}</span>
              <span class="text-right">
                <span class="tabular-nums">{{ pc(c.all) }} <span class="text-muted text-xs">({{ diff(c.all - result.base.all) }})</span></span>
                <span v-if="result.second" class="block text-[11px] text-muted tabular-nums leading-tight">{{ short(result.first) }} {{ diff(c.one - result.base.one) }} · {{ short(result.second) }} {{ diff(c.two - result.base.two) }}</span>
              </span>
            </div>
          </div>
        </div>
        <p v-if="result.hands.length" class="text-sm mt-3">In {{ actor }}'s own range, the hands that get {{ result.second ? "both players to fold" : "the most folds" }} most often: <b>{{ result.hands.map((h) => `${show(h.hand)} (${pc(h.all)})`).join(", ") }}</b>.</p>
        <p class="hint mt-1.5">
          A blocker is a card in your hand that the other players then cannot hold. Holding a card from the hands they would call with means they fold more often.
          <template v-if="result.second">The large figure is the chance that both fold and the bet takes the pot; the small figures are the change in each player's own folding, in points. Each player's hands are counted without your cards; the small effect your cards have on one player through the other's hands is left out.</template>
        </p>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { RANK_CHARS, SUIT_CHARS, SUIT_SYMBOL, SUIT_COLOR } from "../../guided/data";

interface Combo { hand: string; weight: number; freqs: number[] }
/** a point of the tree after the chosen action: who decides there, with which hands */
interface After { kind: string; player: number; actions: string[]; combos: Combo[] }
const props = defineProps<{ actor: string; names: string[]; board: string[]; actions: string[]; labels: string[]; freqs: number[]; combos: Combo[]; resetKey: string;
  /** the player making the bet */
  hero: number;
  /** the point reached by the chosen action and then the plays in `after` (action numbers) */
  load: (action: number, after: number[]) => Promise<After> }>();
const bets = computed(() => props.actions.map((a, index) => ({ a, index, label: props.labels[index] })).filter((b) => /^(Bet|Raise|All-in)/.test(b.a)));
const pick = ref(-1); const busy = ref(false); const error = ref("");
/** `one`: the first player to answer folds. `thenTwo`: the second folds after the first has. `two`: the second folds, over all the first player's answers. `all`: everyone folds. */
interface Folds { one: number; thenTwo: number; two: number; all: number }
interface Result { first: string; second: string; base: Folds; up: (Folds & { card: string })[]; down: (Folds & { card: string })[]; hands: { hand: string; all: number }[] }
const result = ref<Result | null>(null);
watch(() => props.resetKey, () => { result.value = null; error.value = ""; pick.value = [...bets.value].sort((a, b) => props.freqs[b.index] - props.freqs[a.index])[0]?.index ?? -1; }, { immediate: true });
watch(pick, () => (result.value = null));
const pc = (v: number) => (v * 100).toFixed(1) + "%";
const diff = (v: number) => (v >= 0 ? "+" : "−") + Math.abs(v * 100).toFixed(1);
const show = (h: string) => h[0] + SUIT_SYMBOL[h[1]] + h[2] + SUIT_SYMBOL[h[3]];
const short = (n: string) => n.replace(/^You \((.+)\)$/, "$1");
const foldAt = (v: After) => v.actions.findIndex((a) => a.startsWith("Fold"));
/** how often each play is made by the hands that do not hold a dead card */
function mix(v: After, dead: string[]): number[] {
  const out = v.actions.map(() => 0); let w = 0;
  for (const c of v.combos) { if (dead.includes(c.hand.slice(0, 2)) || dead.includes(c.hand.slice(2, 4))) continue; w += c.weight; c.freqs.forEach((f, i) => { out[i] += c.weight * f; }); }
  return w > 0 ? out.map((x) => x / w) : out;
}
async function run() {
  busy.value = true; error.value = "";
  try {
    const a = pick.value;
    const v1 = await props.load(a, []);
    if (v1.kind !== "player" || !v1.combos.length) throw new Error("That action is never taken here, so there is nothing to measure. Pick another.");
    const f1 = foldAt(v1);
    if (f1 < 0) throw new Error("The next player has no fold to make after that action.");
    // what the third player does after each of the first player's answers (when there is a third player still to act)
    const next: (After | null)[] = [];
    for (let r = 0; r < v1.actions.length; r++) {
      const v2 = await props.load(a, [r]).catch(() => null);
      next.push(v2 && v2.kind === "player" && v2.player !== props.hero && v2.player !== v1.player && v2.combos.length && foldAt(v2) >= 0 ? v2 : null);
    }
    const second = next[f1] ?? next.find((x) => x) ?? null;
    const folds = (dead: string[]): Folds => {
      const m1 = mix(v1, dead); const one = m1[f1];
      if (!second) return { one, thenTwo: 1, two: 0, all: one };
      const q = next.map((v2) => (v2 ? mix(v2, dead)[foldAt(v2)] : 0));
      // after the first player folds with nobody left to answer, the pot is already won
      const thenTwo = next[f1] ? q[f1] : 1;
      return { one, thenTwo, two: m1.reduce((s, p, r) => s + p * q[r], 0), all: one * thenTwo };
    };
    const base = folds([]);
    const cards: (Folds & { card: string })[] = [];
    for (const r of RANK_CHARS) for (const s of SUIT_CHARS) { const card = r + s; if (!props.board.includes(card)) cards.push({ card, ...folds([card]) }); }
    cards.sort((x, y) => y.all - x.all);
    const hands = props.combos.filter((c) => c.weight > 0.001).map((c) => ({ hand: c.hand, all: folds([c.hand.slice(0, 2), c.hand.slice(2, 4)]).all })).sort((x, y) => y.all - x.all).slice(0, 5);
    result.value = { first: props.names[v1.player], second: second ? props.names[second.player] : "", base, up: cards.slice(0, 5), down: cards.slice(-5).reverse(), hands };
  } catch (e) { error.value = String((e as Error).message ?? e); }
  finally { busy.value = false; }
}
</script>

<style scoped>
.row { @apply flex justify-between items-start border-t border-rule py-1; }
.hint { @apply text-xs text-muted; }
.btn-quiet { @apply px-3 py-1 border border-rule bg-surface text-sm font-bold hover:border-felt disabled:opacity-50; }
</style>
