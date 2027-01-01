<template>
  <!-- Practice, as a page of its own: the preflop charts, and the ways into practice on a solved spot. -->
  <div class="h-full overflow-hidden bg-paper text-ink font-body">
    <div class="h-full mx-auto px-6 pt-4 pb-3 flex flex-col max-w-[1560px]">
      <div class="shrink-0 flex items-center justify-between gap-4 flex-wrap">
        <h1 class="font-display font-extrabold text-2xl leading-tight tracking-tight">{{ mode === "charts" ? "Practice the preflop charts" : mode === "paint" ? "Paint a preflop chart from memory" : mode === "deal" ? "Play a hand from the deal, heads-up" : mode === "boards" ? "Read the board" : mode === "progress" ? "Your progress in practice" : "Practice a solved spot" }}</h1>
        <div class="flex gap-1.5" role="tablist">
          <button class="pill" :class="mode === 'charts' ? 'pill-on' : ''" role="tab" :aria-selected="mode === 'charts'" @click="mode = 'charts'">Preflop charts</button>
          <button class="pill" :class="mode === 'paint' ? 'pill-on' : ''" role="tab" :aria-selected="mode === 'paint'" data-paint-tab @click="mode = 'paint'">Paint a chart</button>
          <button class="pill" :class="mode === 'deal' ? 'pill-on' : ''" role="tab" :aria-selected="mode === 'deal'" data-deal-tab @click="mode = 'deal'">A hand from the deal</button>
          <button class="pill" :class="mode === 'spots' ? 'pill-on' : ''" role="tab" :aria-selected="mode === 'spots'" @click="mode = 'spots'">Solved spots</button>
          <button class="pill" :class="mode === 'boards' ? 'pill-on' : ''" role="tab" :aria-selected="mode === 'boards'" data-boards-tab @click="mode = 'boards'">Read the board</button>
          <button class="pill" :class="mode === 'progress' ? 'pill-on' : ''" role="tab" :aria-selected="mode === 'progress'" data-progress-tab @click="mode = 'progress'">Progress</button>
        </div>
      </div>
      <div class="flex-1 min-h-0 mt-2">
        <ChartDrill v-if="mode === 'charts'" />
        <ChartPaint v-else-if="mode === 'paint'" />
        <DealDrill v-else-if="mode === 'deal'" />
        <ProgressPanel v-else-if="mode === 'progress'" />
        <BoardDrill v-else-if="mode === 'boards'" :active="store.navView === 'practice'" />
        <div v-else class="h-full overflow-y-auto" data-practicehub>
          <p class="explain text-sm text-muted max-w-[80ch]">Practice deals hands through a solve. You play one seat, the other player plays as the solve does, and every play is graded and priced. It runs on any result: one you have just solved, one from the library, or a hand of your own.</p>
          <section class="panel mt-3" data-spotday>
            <div class="flex flex-wrap items-center gap-x-4 gap-y-2">
              <div class="min-w-0 flex-1">
                <h2 class="font-display font-extrabold text-lg">Spot of the day</h2>
                <p v-if="today" class="mt-0.5 text-sm" data-spotday-name><b>{{ today.pack.title || today.pack.name }}</b> on <span class="tabular-nums font-bold">{{ flopText(today.flop.flop) }}</span><span class="text-muted"> · one of the {{ today.of.toLocaleString() }} solved flops in the packs on this computer</span></p>
                <p v-else-if="packsRead" class="mt-0.5 text-sm" data-spotday-none>No pack is installed yet. Add one in the Library and a solved spot is picked from it each day.</p>
                <p class="hint">Picked by today's date from the packs already on this computer, so nothing is fetched and the spot is the same all day. It opens at once, because a pack's flops are already solved.</p>
              </div>
              <span v-if="today" class="text-sm text-muted" data-spotday-streak>{{ doneToday ? "Opened today" : "Not opened yet today" }}<template v-if="run > 1"> · {{ run }} days in a row</template></span>
              <button v-if="today" class="btn-go" data-spotday-go @click="playToday">Practise it</button>
              <button v-if="today" class="btn-plain" title="A different flop from the packs, for when today's is done" data-spotday-more @click="extra++">Another one</button>
              <button v-if="!today && packsRead" class="btn-plain" @click="store.navView = 'library'">Open the library</button>
            </div>
          </section>
          <div class="mt-3 grid gap-3 grid-cols-3">
            <section class="panel">
              <h2 class="font-display font-extrabold text-lg">A result that is open</h2>
              <p class="hint">Each open result has a Practice button at its top left. Practice has three drills: hands played through the solve, what a kind of hand does, and picking the bluffs. A result solved with a lock or a habit also has Adjust: questions on which way to move your whole range against that player. These are open now:</p>
              <ul class="mt-2 space-y-1.5" data-open>
                <li v-for="t in open" :key="t.id" class="flex items-center gap-2 rounded-lg border border-rule px-2.5 py-1.5">
                  <span class="flex-1 min-w-0 truncate text-sm font-bold" :title="t.full || t.title">{{ t.title }}</span>
                  <span class="text-xs text-muted shrink-0">{{ t.kind === "two" ? "two players" : "three players" }}</span>
                  <button class="btn-go shrink-0" @click="store.askPractice = t.id">Practice</button>
                </li>
                <li v-if="!open.length" class="text-sm text-muted">No result is open. Solve a spot, or open one from the library.</li>
              </ul>
              <button class="btn-plain mt-3" @click="store.navView = 'builder'">Set up and solve a spot</button>
            </section>
            <section class="panel">
              <h2 class="font-display font-extrabold text-lg">Through the library</h2>
              <p class="mt-1 text-sm">Open any saved spot and press Practice. With the small library files, set “Spots” to “all, in turn” and each new hand is dealt on another spot.</p>
              <button class="btn-plain mt-3" @click="store.navView = 'library'">Open the library</button>
            </section>
            <section class="panel">
              <h2 class="font-display font-extrabold text-lg">From your own hands</h2>
              <p class="mt-1 text-sm">In Study a spot, paste a hand or open a session file. A reviewed hand has a Practice link on each decision; the leak finder has one on each of the costliest decisions. Either opens Practice at that decision, with your cards.</p>
              <button class="btn-plain mt-3" @click="store.navView = 'builder'">Go to Study a spot</button>
            </section>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import * as api from "../../guided/api";
import { SUIT_SYMBOL, showBoard } from "../../guided/data";
import { dayKey, daysDone, markDone, pickOfDay, streak } from "../../guided/spotOfDay";
import { useStore } from "../../store";
import ChartDrill from "./ChartDrill.vue";
import ChartPaint from "./ChartPaint.vue";
import DealDrill from "./DealDrill.vue";
import ProgressPanel from "./ProgressPanel.vue";
import BoardDrill from "./BoardDrill.vue";

const store = useStore();
const mode = ref<"charts" | "paint" | "deal" | "spots" | "boards" | "progress">("charts");
// a hand from the deal coming back from its flop asks for its own page
watch(() => store.practicePage, (p) => { if (p === "deal") { mode.value = "deal"; store.practicePage = ""; } }, { immediate: true });
const open = computed(() => store.tabs.filter((t) => t.ready));
// ---- the spot of the day: one flop of the installed packs, picked by the date
const packs = ref<api.Pack[]>([]); const packsRead = ref(false); const extra = ref(0); const done = ref<string[]>(daysDone());
async function readPacks() { try { packs.value = await api.libraryPacks(); } catch { packs.value = []; } packsRead.value = true; }
onMounted(readPacks);
watch(() => store.navView, (v) => { if (v === "practice") { readPacks(); done.value = daysDone(); } });
const today = computed(() => pickOfDay(packs.value, dayKey(), extra.value));
const doneToday = computed(() => done.value.includes(dayKey()));
const run = computed(() => streak(done.value));
const flopText = (f: string) => showBoard((f.match(/.{2}/g) ?? []) as string[]).map((c) => c[0] + SUIT_SYMBOL[c[1]]).join(" ");
function playToday() {
  const t = today.value; if (!t) return;
  markDone(); done.value = daysDone();
  store.askOpenFlop = { pack: t.pack.id, file: t.flop.file, practice: true };
}
</script>

<style scoped>
.pill { @apply px-3 py-1.5 rounded-full border border-rule bg-surface text-sm font-bold hover:border-felt; }
.pill-on { @apply bg-felt text-onfelt border-felt; }
.panel { @apply bg-surface rounded-xl border border-rule p-4; }
.hint { @apply mt-1 text-xs text-muted; }
.btn-go { @apply px-3 py-1 rounded-md bg-felt text-onfelt text-sm font-bold; }
.btn-plain { @apply px-3 py-1.5 rounded-md border border-rule bg-surface text-sm font-bold hover:border-felt; }
</style>
