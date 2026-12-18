<template>
  <!-- three pointers on the sample result: a gold frame round the thing meant, and a small card that never covers it -->
  <template v-if="step">
    <div v-if="box" class="tour-frame" :style="{ left: `${box.x}px`, top: `${box.y}px`, width: `${box.w}px`, height: `${box.h}px` }" aria-hidden="true"></div>
    <div :key="welcome.tour" class="tour-card text-ink" :class="cardLeft ? 'tour-left' : ''" role="dialog" aria-label="A look around" data-tour>
      <div class="text-xs text-muted tabular-nums">{{ welcome.tour }} of {{ STEPS.length }}</div>
      <b class="font-display text-lg leading-snug block" data-tour-title>{{ step.title }}</b>
      <p class="mt-1 text-sm">{{ step.text }}</p>
      <div class="mt-3 flex items-center gap-2">
        <button class="tour-go p-go" data-tour-next @click="next">{{ welcome.tour < STEPS.length ? "Next" : "Done" }}</button>
        <button class="underline text-sm text-muted" data-tour-skip @click="welcome.tour = 0">Skip</button>
      </div>
    </div>
  </template>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { welcome } from "../../guided/welcome";

const props = defineProps<{ /** the result page is the one on screen */ onResult: boolean }>();
const STEPS = [
  { find: () => visible(".res-grid"), title: "This is a solve", text: "Each square is a starting hand, and its colours are how often the solve makes each play with it. The plays are listed beside the chart: click one to follow the hand down that line, street by street. Click a square to see that hand's numbers." },
  { find: () => toolButton("Practice"), title: "Practice against it", text: "Practice deals you hands from this spot and grades each play against the solve. It also has drills on whole ranges: what a kind of hand does, which hands bluff, and what a call has to win." },
  { find: () => toolButton("Difference"), title: "Change something and see why it matters", text: "Solve a second spot (another board, another stack, an opponent who plays differently) and Difference lays the two side by side and says what changed and why. Study a spot, at the top, is where a spot of your own is set up." },
];
const visible = (sel: string) => Array.from(document.querySelectorAll<HTMLElement>(sel)).find((e) => e.offsetParent !== null) ?? null;
const toolButton = (name: string) => Array.from(document.querySelectorAll<HTMLElement>("[data-toolrow] button")).find((e) => e.offsetParent !== null && e.textContent?.trim() === name) ?? null;
const step = computed(() => (props.onResult && welcome.tour > 0 ? STEPS[welcome.tour - 1] ?? null : null));
const box = ref<{ x: number; y: number; w: number; h: number } | null>(null);
/** the card sits bottom right, unless the thing pointed at is there: then bottom left */
const cardLeft = computed(() => !!box.value && box.value.x + box.value.w > window.innerWidth - 400 && box.value.y + box.value.h > window.innerHeight - 260);
function place() {
  const el = step.value?.find(); if (!el) { box.value = null; return; }
  const r = el.getBoundingClientRect(); box.value = { x: r.left - 5, y: r.top - 5, w: r.width + 10, h: r.height + 10 };
}
let timer = 0;
onMounted(() => { timer = window.setInterval(place, 250); window.addEventListener("resize", place); });
onBeforeUnmount(() => { window.clearInterval(timer); window.removeEventListener("resize", place); });
watch(step, () => { box.value = null; window.setTimeout(place, 30); });
const next = () => { welcome.tour = welcome.tour < STEPS.length ? welcome.tour + 1 : 0; };
</script>

<style scoped>
.tour-frame { position: fixed; z-index: 55; pointer-events: none; border: 2px solid rgb(var(--gold)); box-shadow: 0 0 0 4px rgb(var(--gold) / 0.18); transition: left 0.3s ease-out, top 0.3s ease-out, width 0.3s ease-out, height 0.3s ease-out; animation: tour-in 0.3s ease-out both; }
.tour-card { position: fixed; z-index: 56; right: 1.25rem; bottom: 1.25rem; width: 23rem; max-width: calc(100vw - 2.5rem); @apply border border-rule bg-surface px-4 py-3 shadow-lg; border-top: 3px solid rgb(var(--gold)); animation: tour-rise 0.26s ease-out both; }
.tour-left { right: auto; left: 1.25rem; }
.tour-go { @apply inline-flex items-center px-4 py-1.5 bg-felt text-onfelt text-sm font-bold; }
@keyframes tour-in { from { opacity: 0; } to { opacity: 1; } }
@keyframes tour-rise { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) { .tour-frame, .tour-card { animation: none; transition: none; } }
</style>
