<template>
  <!-- the look of a card on a table: a light face with the rank and suit in the corner, or a patterned back -->
  <div v-if="look === 'table'" class="tcard select-none font-display" :class="[tableSize, back ? 'tcard-back' : empty ? 'tcard-slot' : 'tcard-face', empty || back ? '' : `tc-${card[1]}`]" :aria-label="back ? 'a card face down' : empty ? 'empty card slot' : name">
    <template v-if="!empty && !back">
      <!-- one rank and one suit, both centred; the suits are drawn, so all four are the same size on every computer -->
      <b class="tcard-rank">{{ rankLabel }}</b>
      <svg class="tcard-suit" viewBox="6 6 88 88" aria-hidden="true">
        <!-- the four suits on one grid: the same height, mirrored left to right, spade and club on the same tail -->
        <g v-if="card[1] === 'h'"><path d="M50 90C22 65 12 49 12 33C12 19 22 10 32 10C41 10 47 16 50 24C53 16 59 10 68 10C78 10 88 19 88 33C88 49 78 65 50 90Z"/></g>
        <g v-else-if="card[1] === 'd'"><path d="M50 10L80 50L50 90L20 50Z"/></g>
        <g v-else-if="card[1] === 's'"><path d="M50 10C78 35 88 47 88 58C88 68 80 74 71 74C62 74 54 68 50 60C46 68 38 74 29 74C20 74 12 68 12 58C12 47 22 35 50 10Z"/><path d="M46 50C46 70 43 82 36 90L64 90C57 82 54 70 54 50Z"/></g>
        <g v-else><circle cx="50" cy="27" r="17"/><circle cx="31" cy="55" r="17"/><circle cx="69" cy="55" r="17"/><path d="M50 27L31 55L69 55Z"/><path d="M46 50C46 70 43 82 36 90L64 90C57 82 54 70 54 50Z"/></g>
      </svg>
    </template>
  </div>
  <div
    v-else
    class="relative inline-flex flex-col justify-between bg-surface border border-rule rounded-[10%/7%] select-none font-display"
    :class="[sizeClass, colorClass, empty ? '!bg-paper border-dashed shadow-none' : '']"
    :aria-label="empty ? 'empty card slot' : name"
  >
    <template v-if="!empty">
      <span class="leading-none font-extrabold pl-[12%] pt-[8%]">{{ rankLabel }}</span>
      <span class="self-center leading-none -mt-[8%] mb-[14%]" :class="suitSize">{{ suitSym }}</span>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";

const props = withDefaults(defineProps<{ card?: string; size?: "sm" | "md" | "lg" | "xl"; /** "table": a light card face, as on a card table */ look?: "flat" | "table"; /** face down (table look) */ back?: boolean }>(), { card: "", size: "md", look: "flat", back: false });
const empty = computed(() => props.card.length !== 2);
const rankLabel = computed(() => (props.card[0] === "T" ? "10" : props.card[0]));
const SYM: Record<string, string> = { s: "♠", h: "♥", d: "♦", c: "♣" };
const NAME: Record<string, string> = { s: "spades", h: "hearts", d: "diamonds", c: "clubs" };
const suitSym = computed(() => SYM[props.card[1]] ?? "");
const name = computed(() => `${rankLabel.value} of ${NAME[props.card[1]] ?? ""}`);
// four-colour deck: easier to read suits at a glance
const colorClass = computed(() => ({ s: "text-ink", h: "suit-h", d: "suit-d", c: "suit-c" } as Record<string, string>)[props.card[1]] ?? "");
const sizeClass = computed(() => ({ sm: "w-8 h-11 text-sm", md: "w-12 h-[4.25rem] text-xl", lg: "w-16 h-[5.75rem] text-2xl", xl: "w-20 h-28 text-3xl" })[props.size]);
const suitSize = computed(() => ({ sm: "text-base", md: "text-3xl", lg: "text-4xl", xl: "text-5xl" })[props.size]);
const tableSize = computed(() => `tcard-${props.size}`);
</script>

<style scoped>
.tcard { box-sizing: border-box; position: relative; display: inline-block; flex: none; border-radius: 0.5em; font-size: var(--tc, 1rem); width: 3.5em; height: 4.9em; }
.tcard-sm { --tc: 0.6rem; } .tcard-md { --tc: 0.86rem; } .tcard-lg { --tc: 1.12rem; } .tcard-xl { --tc: 1.4rem; }
.tcard-face { background: #f4f2ec; border: 1px solid rgba(0, 0, 0, 0.45); }
.tcard-face { display: inline-flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.12em; }
.tcard-rank { font-size: 2em; line-height: 1; font-weight: 800; letter-spacing: -0.04em; }
.tcard-suit { width: 1.75em; height: 1.75em; fill: currentColor; display: block; }
/* four colours, chosen to read on a light face */
.tc-s { color: #14161b; } .tc-h { color: #cf2a27; } .tc-d { color: #1f67d2; } .tc-c { color: #177a3c; }
html.cb .tc-h { color: #c25400; } html.cb .tc-d { color: #0072b2; } html.cb .tc-c { color: #008762; }
.tcard-back { border: 0.22em solid #f4f2ec;
  background: repeating-linear-gradient(45deg, rgb(166 124 31 / 0.55) 0 0.08em, transparent 0.08em 0.5em), repeating-linear-gradient(-45deg, rgb(166 124 31 / 0.55) 0 0.08em, transparent 0.08em 0.5em), rgb(34 33 30); background-blend-mode: multiply; }
.tcard-slot { border: 0.1em dashed rgba(255, 255, 255, 0.28); background: rgba(0, 0, 0, 0.12); }
</style>
